"""Measure actual llama.cpp prefix reuse; never emulate inference or provider billing."""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import math
import statistics
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter_ns
from typing import Any

from cacheopt.common import utc_now, write_json
from cacheopt.regression import evaluate_quality

SOURCE = "https://github.com/ggml-org/llama.cpp/blob/b12774/tools/server/README.md"
_TIMINGS = ("cache_n", "prompt_n", "prompt_ms", "predicted_n", "predicted_ms")
_LIMIT = 2 * 1024 * 1024
_SYSTEM = (
    "Run A. You are a precise catalogue lookup assistant. "
    "Return only the five-digit reference value for the requested record. "
    "Do not explain, add punctuation, or return the record name."
)


class MeasurementError(RuntimeError):
    """An experiment failed; messages deliberately exclude response bodies and URLs."""


@dataclass(frozen=True)
class Completion:
    content: str
    first_content_ms: float | None
    wall_ms: float
    native_timings: dict[str, int | float | None]
    stop_type: str | None
    truncated: bool | None
    warnings: list[str]


def build_fixture() -> dict[str, Any]:
    """Public synthetic lookup fixture; pilot choices must precede the final run."""
    catalogue = "\n".join(
        f"Record R{index:03d} has reference value {10007 + 37 * index}."
        for index in range(64)
    )
    cases = [
        {"case_id": f"lookup-{position:02d}", "record": f"R{index:03d}",
         "expected": str(10007 + 37 * index)}
        for position, index in enumerate((3, 11, 19, 27, 35, 43, 51, 59), 1)
    ]
    return {"catalogue": catalogue, "cases": cases,
            "primer": {"case_id": "primer", "record": "R000", "expected": "10007"}}


def case_messages(fixture: dict[str, Any], case: dict[str, str], *,
                  changed_prefix: bool = False) -> list[dict[str, str]]:
    system = _SYSTEM.replace("Run A.", "Run B.", 1) if changed_prefix else _SYSTEM
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": (
            f"Catalogue:\n{fixture['catalogue']}\n\n"
            f"What is the reference value for record {case['record']}?\nAnswer:"
        )},
    ]


def validate_endpoint(endpoint: str) -> str:
    """Accept only direct HTTP to literal loopback, without credentials or extra routes."""
    message = "Use an http:// literal loopback address and port, without credentials or paths."
    try:
        parsed = urllib.parse.urlsplit(endpoint)
        address = ipaddress.ip_address(parsed.hostname or "")
        valid = (
            parsed.scheme == "http" and address.is_loopback and parsed.port is not None
            and not parsed.username and not parsed.password and parsed.path in ("", "/")
            and not parsed.query and not parsed.fragment
        )
    except ValueError as error:
        raise ValueError(message) from error
    if not valid:
        raise ValueError(message)
    return endpoint.rstrip("/")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str,
                         headers: Any, newurl: str) -> None:
        raise MeasurementError("Local server redirected the request; use its direct loopback port.")


def _request(endpoint: str, path: str, payload: dict[str, Any], timeout: float) -> Any:
    endpoint = validate_endpoint(endpoint)
    request = urllib.request.Request(
        endpoint + path,
        data=json.dumps(payload, allow_nan=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "text/event-stream, application/json"},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    try:
        return opener.open(request, timeout=timeout)
    except urllib.error.HTTPError as error:
        raise MeasurementError(
            f"Local server returned HTTP {error.code}; check the pinned server and endpoint."
        ) from None
    except (OSError, urllib.error.URLError) as error:
        raise MeasurementError(
            "Local server request failed; check that the model is ready on the selected port."
        ) from error


def render_prompt(endpoint: str, messages: list[dict[str, str]], timeout: float = 120) -> str:
    """Use the loaded model's template; template rendering is outside inference timing."""
    with _request(endpoint, "/apply-template", {"messages": messages}, timeout) as response:
        raw = response.read(_LIMIT + 1)
    try:
        result = json.loads(raw) if len(raw) <= _LIMIT else None
    except (ValueError, UnicodeError):
        result = None
    if not isinstance(result, dict) or not isinstance(result.get("prompt"), str):
        raise MeasurementError("Local template response was invalid; check /apply-template support.")
    return str(result["prompt"])


def _native_timings(event: dict[str, Any]) -> tuple[dict[str, int | float | None], list[str]]:
    source = event.get("timings")
    source = source if isinstance(source, dict) else {}
    result: dict[str, int | float | None] = {}
    warnings = []
    for name in _TIMINGS:
        value = source.get(name)
        number: int | float | None = None
        if type(value) is int and 0 <= value <= 2 ** 63 - 1:
            number = value
        elif (name.endswith("_ms") and type(value) is float
              and math.isfinite(value) and 0 <= value <= 2 ** 63 - 1):
            number = value
        result[name] = number
        if name in source and number is None:
            warnings.append("invalid_native_timing:" + name)
    return result, warnings


def parse_completion(lines: Iterable[bytes], *, started_ns: int,
                     clock: Callable[[], int] = perf_counter_ns) -> Completion:
    """Parse native SSE; first content means a nonempty content string, not a ping/role."""
    pending: list[str] = []
    content: list[str] = []
    first_content: float | None = None
    received = 0
    for line in lines:
        received += len(line)
        if received > _LIMIT:
            raise MeasurementError("Local stream exceeded the bounded response limit.")
        try:
            text = line.decode("utf-8").rstrip("\r\n")
        except UnicodeError:
            raise MeasurementError("Local stream contained invalid UTF-8.") from None
        if text.startswith("data:"):
            pending.append(text[5:].removeprefix(" "))
        elif not text and pending:
            data = "\n".join(pending)
            pending.clear()
            if data == "[DONE]":
                continue
            try:
                event = json.loads(data)
            except ValueError:
                raise MeasurementError("Local stream contained malformed JSON.") from None
            if not isinstance(event, dict) or "error" in event:
                raise MeasurementError("Local stream returned an invalid completion event.")
            piece = event.get("content", "")
            if not isinstance(piece, str):
                raise MeasurementError("Local stream contained nontext completion content.")
            if piece:
                if first_content is None:
                    first_content = (clock() - started_ns) / 1_000_000
                content.append(piece)
            if event.get("stop") is True:
                elapsed = (clock() - started_ns) / 1_000_000
                timings, warnings = _native_timings(event)
                stop = event.get("stop_type")
                truncated = event.get("truncated")
                return Completion(
                    "".join(content), first_content, elapsed, timings,
                    stop if stop in ("eos", "word", "limit") else None,
                    truncated if type(truncated) is bool else None, warnings,
                )
    raise MeasurementError("Local stream ended without its final stop event; rerun the experiment.")


def complete(endpoint: str, prompt: str, cache_prompt: bool,
             timeout: float = 120) -> Completion:
    """One genuine native inference request. No retry and no authentication lookup."""
    payload = {"prompt": prompt, "stream": True, "cache_prompt": cache_prompt,
               "id_slot": 0, "temperature": 0, "seed": 4242, "n_predict": 16}
    started = perf_counter_ns()
    try:
        with _request(endpoint, "/completion", payload, timeout) as response:
            if not response.headers.get("Content-Type", "").startswith("text/event-stream"):
                raise MeasurementError("Local server did not stream SSE; check /completion support.")
            return parse_completion(response, started_ns=started)
    except (OSError, urllib.error.URLError):
        raise MeasurementError("Local stream failed; check server health and the request timeout.") from None


def completion_record(result: Completion, expected: str) -> dict[str, Any]:
    """Discard model text, paths and unneeded response fields at the recording boundary."""
    cached, processed = (result.native_timings[name] for name in ("cache_n", "prompt_n"))
    input_tokens = cached + processed if cached is not None and processed is not None else None
    return {
        "status": "success", "content_sha256": hashlib.sha256(result.content.encode()).hexdigest(),
        "answer_correct": result.content.strip() == expected,
        "first_content_ms": result.first_content_ms, "wall_ms": result.wall_ms,
        "native_timings": result.native_timings, "input_tokens": input_tokens,
        "stop_type": result.stop_type, "truncated": result.truncated, "warnings": result.warnings,
    }


def _median(values: list[object]) -> float | None:
    if not values:
        return None
    numbers = []
    for value in values:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return None
        if not 0 <= value <= 2 ** 63 - 1:
            return None
        numbers.append(float(value))
    return float(statistics.median(numbers))


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Primary results exclude warmup, primers and controls; native tokens weight reuse."""
    result: dict[str, Any] = {}
    for condition in ("cold", "warm"):
        rows = [record for record in records if record.get("phase") == "measured"
                and record.get("condition") == condition and record.get("status", "success") == "success"]
        native = [row["native_timings"] for row in rows]
        valid = [timing for timing in native
                 if type(timing.get("cache_n")) is int and type(timing.get("prompt_n")) is int]
        complete_counts = bool(rows) and len(valid) == len(rows)
        cached = sum(item["cache_n"] for item in valid) if complete_counts else None
        processed = sum(item["prompt_n"] for item in valid) if complete_counts else None
        total = cached + processed if cached is not None and processed is not None else None
        result[condition] = {
            "request_count": len(rows), "cache_read_tokens": cached,
            "newly_processed_prompt_tokens": processed, "input_tokens": total,
            "cache_reuse_fraction": cached / total if total and cached is not None else None,
            "native_counter_coverage": len(valid) / len(rows) if rows else 0,
            "wall_ms_median": _median([row.get("wall_ms") for row in rows]),
            "first_content_ms_median": _median([row.get("first_content_ms") for row in rows]),
            "prompt_processing_ms_median": _median([item.get("prompt_ms") for item in native]),
        }
    for name in ("wall", "first_content"):
        cold = result["cold"][name + "_ms_median"]
        warm = result["warm"][name + "_ms_median"]
        result[name + "_median_reduction_fraction"] = 1 - warm / cold if cold and warm is not None else None
    return result


def run_experiment(endpoint: str, *, case_count: int = 8, timeout: float = 120) -> dict[str, Any]:
    endpoint = validate_endpoint(endpoint)
    if type(case_count) is not int or not 1 <= case_count <= 8:
        raise ValueError("case_count must be an integer from 1 through 8.")
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be a positive finite number of seconds.")
    fixture = build_fixture()
    records: list[dict[str, Any]] = []
    quality_cases: list[dict[str, Any]] = [
        {"baseline_output": None, "optimized_output": None, "expected": case["expected"]}
        for case in fixture["cases"][:case_count]
    ]
    error: str | None = None

    def collect(phase: str, condition: str, case: dict[str, str], prompt: str,
                use_cache: bool) -> Completion:
        record: dict[str, Any] = {
            "sequence": len(records) + 1, "phase": phase, "condition": condition,
            "case_id": case["case_id"], "cache_prompt": use_cache,
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "prompt_utf8_bytes": len(prompt.encode()),
        }
        records.append(record)
        try:
            completion = complete(endpoint, prompt, use_cache, timeout)
        except MeasurementError:
            record["status"] = "error"
            raise
        record.update(completion_record(completion, case["expected"]))
        return completion

    try:
        primer = fixture["primer"]
        primer_prompt = render_prompt(endpoint, case_messages(fixture, primer), timeout)
        collect("warmup", "initial", primer, primer_prompt, False)
        for index, case in enumerate(fixture["cases"][:case_count]):
            prompt = render_prompt(endpoint, case_messages(fixture, case), timeout)
            for condition in (("cold", "warm") if index % 2 == 0 else ("warm", "cold")):
                collect("primer", condition, primer, primer_prompt, False)
                completion = collect("measured", condition, case, prompt, condition == "warm")
                field = "baseline_output" if condition == "cold" else "optimized_output"
                quality_cases[index][field] = completion.content.strip()
        changed = render_prompt(endpoint, case_messages(fixture, primer, changed_prefix=True), timeout)
        for condition, prompt in (("repeat_prompt", primer_prompt), ("early_prefix_change", changed)):
            collect("primer", condition, primer, primer_prompt, False)
            collect("control", condition, primer, prompt, True)
    except MeasurementError as failure:
        error = str(failure)
    summary = summarize(records)
    controls = {record["condition"]: record for record in records
                if record["phase"] == "control" and record.get("status") == "success"}
    positive = controls.get("repeat_prompt", {}).get("native_timings", {}).get("cache_n")
    negative = controls.get("early_prefix_change", {}).get("native_timings", {}).get("cache_n")
    control_checks = {
        "repeat_reuses_cache": positive is not None and positive > 0,
        "early_change_reuses_less": positive is not None and negative is not None and negative < positive,
        "cold_has_zero_reuse": summary["cold"]["cache_read_tokens"] == 0,
    }
    valid = (
        error is None and all(control_checks.values())
        and all(summary[arm]["request_count"] == case_count
                and summary[arm]["native_counter_coverage"] == 1 for arm in ("cold", "warm"))
        and all(record.get("truncated") is False and not record.get("warnings") for record in records)
    )
    return {
        "schema_version": 1, "created_at": utc_now(), "origin": "real_local_inference",
        "status": "failed" if error else "completed", "error": error, "experiment_valid": valid,
        "protocol": {"name": "paired-native-kv-lookup-v1", "case_count": case_count,
                     "order": "alternating cold/warm and warm/cold", "id_slot": 0,
                     "temperature": 0, "seed": 4242, "n_predict": 16,
                     "cache_state": "same cache_prompt=false primer independently before every arm",
                     "latency_scope": "client monotonic; first nonempty native content and final stop",
                     "primary_excludes": ["warmup", "primer", "control"],
                     "answer_normalization": "strip surrounding whitespace only"},
        "counts": {"inference_requests": len(records),
                   "successful_requests": sum(record.get("status") == "success" for record in records),
                   "measured_requests": sum(record["phase"] == "measured" for record in records),
                   "primer_requests": sum(record["phase"] == "primer" for record in records),
                   "warmup_requests": sum(record["phase"] == "warmup" for record in records),
                   "control_requests": sum(record["phase"] == "control" for record in records)},
        "summary": summary, "quality": evaluate_quality(quality_cases), "control_checks": control_checks,
        "cost": {"provider_billed_usd": None, "electricity_usd": None,
                 "reason": "Local inference; provider billing and energy were not measured."},
        "fixture": fixture, "records": records,
        "sources": [{"url": SOURCE, "retrieved_at": "2026-11-30",
                     "scope": "native cache_prompt/id_slot/SSE and server timing field contract"}],
        "limits": ["One small local model and synthetic lookup task, not production quality.",
                   "No provider cache, pricing, billing, minimum-length or TTL validation.",
                   "Short-run local latency; no cross-model ranking or statistical equivalence.",
                   "Native cache_n/prompt_n are local server counters, not provider usage."],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--case-count", type=int, default=8, help="Use fewer than eight only for a labelled pilot.")
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = run_experiment(args.endpoint, case_count=args.case_count, timeout=args.timeout)
    except (ValueError, MeasurementError) as error:
        report = {"schema_version": 1, "status": "failed", "error": str(error),
                  "origin": "real_local_inference", "experiment_valid": False}
    write_json(args.output, report)
    print(json.dumps({name: report.get(name) for name in (
        "status", "experiment_valid", "counts", "summary", "quality", "control_checks", "error",
    )}, indent=2, allow_nan=False))
    return 0 if report.get("experiment_valid") and report.get("quality", {}).get("status") == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
