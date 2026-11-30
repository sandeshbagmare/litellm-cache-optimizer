"""Local-harness contracts; HTTP fixtures are not genuine model measurements."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import statistics
import sys
import threading
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "benchmarks" / "local-inference" / "run.py"


@pytest.fixture
def harness() -> ModuleType:
    assert SCRIPT.is_file(), "The real-local inference harness has not been implemented."
    spec = importlib.util.spec_from_file_location("cacheopt_local_measurement", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def sse(*events: object) -> list[bytes]:
    return [line for event in events for line in (
        b"data: " + json.dumps(event).encode() + b"\n", b"\n",
    )]


def test_fixture_preserves_catalogue_and_changes_only_the_final_lookup(harness: ModuleType) -> None:
    fixture = harness.build_fixture()
    assert len(fixture["cases"]) == 8
    assert len(fixture["catalogue"].splitlines()) == 64
    assert fixture["cases"][0]["expected"] == "10118"
    assert fixture["cases"][-1]["expected"] == "12190"
    messages = [harness.case_messages(fixture, case) for case in fixture["cases"]]
    assert len({json.dumps(message[:-1]) for message in messages}) == 1
    assert len({message[-1]["content"] for message in messages}) == 8
    assert all(fixture["catalogue"] in message[1]["content"] for message in messages)


@pytest.mark.parametrize("endpoint", [
    "https://127.0.0.1:8123", "http://example.com:8123", "http://127.0.0.1.example.com",
    "http://user:secret@127.0.0.1:8123", "http://127.0.0.1:8123/v1",
    "http://127.0.0.1:8123?token=secret", "http://localhost:8123",
])
def test_nonliteral_or_credentialed_endpoints_are_rejected(
    harness: ModuleType, endpoint: str,
) -> None:
    with pytest.raises(ValueError, match="literal loopback"):
        harness.validate_endpoint(endpoint)


def test_loopback_ipv4_and_ipv6_are_supported(harness: ModuleType) -> None:
    assert harness.validate_endpoint("http://127.0.0.1:8123/") == "http://127.0.0.1:8123"
    assert harness.validate_endpoint("http://[::1]:8123") == "http://[::1]:8123"


def test_sse_first_content_excludes_empty_role_progress_and_ping_events(harness: ModuleType) -> None:
    events = [b": keepalive\n", b"\n"] + sse(
        {"content": "", "stop": False},
        {"choices": [{"delta": {"role": "assistant"}}]},
        {"prompt_progress": {"processed": 30}},
        {"content": "101", "stop": False},
        {"content": "18", "stop": False},
        {"content": "", "stop": True, "stop_type": "eos", "truncated": False,
         "timings": {"cache_n": 90, "prompt_n": 10, "prompt_ms": 3.25,
                     "predicted_n": 3, "predicted_ms": 9.5}},
    )
    clock = iter([10_000_000, 25_000_000]).__next__
    result = harness.parse_completion(events, started_ns=0, clock=clock)
    assert result.content == "10118"
    assert result.first_content_ms == 10
    assert result.wall_ms == 25
    assert result.native_timings == {
        "cache_n": 90, "prompt_n": 10, "prompt_ms": 3.25,
        "predicted_n": 3, "predicted_ms": 9.5,
    }
    record = harness.completion_record(result, "10118")
    assert record["input_tokens"] == 100
    assert record["answer_correct"] is True
    assert "10118" not in json.dumps(record)
    assert "content" not in record


def test_no_content_and_missing_native_metrics_remain_null(harness: ModuleType) -> None:
    result = harness.parse_completion(
        sse({"content": "", "stop": True}), started_ns=0, clock=lambda: 8_000_000,
    )
    record = harness.completion_record(result, "expected")
    assert record["first_content_ms"] is None
    assert record["input_tokens"] is None
    assert set(record["native_timings"].values()) == {None}
    assert record["answer_correct"] is False


def test_malformed_and_incomplete_sse_fail_without_echoing_payload(harness: ModuleType) -> None:
    for lines in ([b"data: SECRET_NOT_JSON\n", b"\n"], sse({"content": "secret"})):
        with pytest.raises(harness.MeasurementError) as error:
            harness.parse_completion(lines, started_ns=0, clock=lambda: 1)
        assert "SECRET" not in str(error.value)
        assert "secret" not in str(error.value)


def test_invalid_native_counters_are_not_coerced_to_valid_zero(harness: ModuleType) -> None:
    result = harness.parse_completion(sse({
        "content": "ok", "stop": True,
        "timings": {"cache_n": True, "prompt_n": -2, "prompt_ms": "3",
                    "predicted_n": 1.5, "predicted_ms": float("nan")},
    }), started_ns=0, clock=lambda: 1)
    record = harness.completion_record(result, "ok")
    assert record["input_tokens"] is None
    assert set(record["native_timings"].values()) == {None}
    assert len(record["warnings"]) == 5


def test_summary_uses_measured_arms_only_and_token_weighted_reuse(harness: ModuleType) -> None:
    records: list[dict[str, Any]] = [
        {"phase": "measured", "condition": "cold", "case_id": "a", "wall_ms": 100,
         "first_content_ms": 80, "native_timings": {"cache_n": 0, "prompt_n": 100,
                                                    "prompt_ms": 60, "predicted_n": 2}},
        {"phase": "measured", "condition": "warm", "case_id": "a", "wall_ms": 40,
         "first_content_ms": 20, "native_timings": {"cache_n": 80, "prompt_n": 20,
                                                    "prompt_ms": 4, "predicted_n": 2}},
        {"phase": "measured", "condition": "cold", "case_id": "b", "wall_ms": 200,
         "first_content_ms": 160, "native_timings": {"cache_n": 0, "prompt_n": 200,
                                                     "prompt_ms": 120, "predicted_n": 2}},
        {"phase": "measured", "condition": "warm", "case_id": "b", "wall_ms": 80,
         "first_content_ms": 40, "native_timings": {"cache_n": 190, "prompt_n": 10,
                                                    "prompt_ms": 2, "predicted_n": 2}},
        {"phase": "primer", "condition": "warm", "case_id": "b", "wall_ms": 90000,
         "first_content_ms": 90000, "native_timings": {"cache_n": 0, "prompt_n": 5000,
                                                       "prompt_ms": 90000, "predicted_n": 2}},
    ]
    result = harness.summarize(records)
    assert result["cold"]["request_count"] == 2
    assert result["warm"]["cache_reuse_fraction"] == 0.9
    assert result["warm"]["cache_read_tokens"] == 270
    assert result["warm"]["input_tokens"] == 300
    assert result["cold"]["wall_ms_median"] == 150
    assert result["warm"]["wall_ms_median"] == 60
    assert result["wall_median_reduction_fraction"] == pytest.approx(0.6)
    assert result["first_content_median_reduction_fraction"] == pytest.approx(0.75)
    records[1]["native_timings"]["cache_n"] = None
    result = harness.summarize(records)
    assert result["warm"]["cache_reuse_fraction"] is None
    assert result["warm"]["cache_read_tokens"] is None
    assert result["warm"]["native_counter_coverage"] == 0.5


def test_protocol_balances_order_and_keeps_failed_quality_separate(
    harness: ModuleType, monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[tuple[str, bool]] = []

    def render(endpoint: str, messages: list[dict[str, str]], timeout: float) -> str:
        return "\n".join(message["content"] for message in messages)

    def complete(endpoint: str, prompt: str, cache_prompt: bool, timeout: float) -> object:
        requests.append((prompt, cache_prompt))
        return harness.parse_completion(sse({
            "content": "wrong", "stop": True, "truncated": False,
            "timings": {"cache_n": 90 if cache_prompt else 0,
                        "prompt_n": 10 if cache_prompt else 100,
                        "prompt_ms": 1, "predicted_n": 1, "predicted_ms": 1},
        }), started_ns=0, clock=lambda: 5_000_000)

    monkeypatch.setattr(harness, "render_prompt", render)
    monkeypatch.setattr(harness, "complete", complete)
    report = harness.run_experiment("http://127.0.0.1:8123", case_count=2)
    measured = [record for record in report["records"] if record["phase"] == "measured"]
    assert [record["condition"] for record in measured] == ["cold", "warm", "warm", "cold"]
    assert len(requests) == 13
    assert report["counts"]["inference_requests"] == 13
    assert report["counts"]["measured_requests"] == 4
    assert report["counts"]["primer_requests"] == 6
    assert report["quality"]["status"] == "fail"
    assert report["quality"]["evaluated_count"] == 2
    assert report["quality"]["cases"][0]["baseline_score"] == 0
    assert report["status"] == "completed"
    assert report["origin"] == "real_local_inference"
    assert report["cost"]["provider_billed_usd"] is None
    exported = json.dumps(report)
    assert "wrong" not in exported
    for index, (_, uses_cache) in enumerate(requests):
        if uses_cache:
            assert requests[index - 1][1] is False


def test_transformed_prompt_or_server_paths_never_enter_public_records(
    harness: ModuleType,
) -> None:
    result = harness.parse_completion(sse({
        "content": "secret-output", "stop": True, "prompt": "secret-prompt",
        "model": "C:/private/model.gguf", "generation_settings": {"api_key": "secret-key"},
    }), started_ns=0, clock=lambda: 1)
    exported = json.dumps(harness.completion_record(result, "expected"))
    assert all(value not in exported for value in (
        "secret-output", "secret-prompt", "C:/private", "secret-key",
    ))


def test_partial_failed_pair_retains_all_planned_quality_cases(
    harness: ModuleType, monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = 0

    def complete(endpoint: str, prompt: str, cache_prompt: bool, timeout: float) -> object:
        nonlocal calls
        calls += 1
        if calls == 5:
            raise harness.MeasurementError("Local stream ended without its final stop event.")
        return harness.parse_completion(sse({"content": "10118", "stop": True}),
                                        started_ns=0, clock=lambda: 1)

    monkeypatch.setattr(harness, "render_prompt", lambda endpoint, messages, timeout: "public")
    monkeypatch.setattr(harness, "complete", complete)
    report = harness.run_experiment("http://127.0.0.1:8123", case_count=2)
    assert report["status"] == "failed"
    assert report["experiment_valid"] is False
    assert report["quality"]["sample_count"] == 2
    assert report["quality"]["evaluated_count"] == 0
    assert report["quality"]["missing_count"] == 2
    assert report["records"][-1]["status"] == "error"
    assert report["counts"]["inference_requests"] == 5


def test_oversized_native_integer_is_invalid_not_a_parser_crash(harness: ModuleType) -> None:
    completion = harness.parse_completion(sse({
        "content": "ok", "stop": True, "timings": {"cache_n": 10 ** 500},
    }), started_ns=0, clock=lambda: 1)
    assert completion.native_timings["cache_n"] is None
    assert "invalid_native_timing:cache_n" in completion.warnings


@contextmanager
def local_endpoint(*, redirect: bool = False) -> Iterator[tuple[str, list[dict[str, Any]]]]:
    requests: list[dict[str, Any]] = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            pass

        def do_GET(self) -> None:
            requests.append({"unexpected_get": self.path})
            self.send_error(500)

        def do_POST(self) -> None:
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append({"path": self.path, "payload": payload})
            if redirect:
                self.send_response(302)
                self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/trap")
                self.end_headers()
                return
            if self.path == "/apply-template":
                body = json.dumps({"prompt": "rendered-public-prompt"}).encode()
                content_type = "application/json"
            else:
                body = b"".join(sse(
                    {"content": "", "stop": False}, {"content": "10118", "stop": False},
                    {"content": "", "stop": True, "stop_type": "eos", "truncated": False,
                     "timings": {"cache_n": 90, "prompt_n": 10, "prompt_ms": 1.25,
                                 "predicted_n": 3, "predicted_ms": 2.5}},
                ))
                content_type = "text/event-stream"
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", requests
        finally:
            server.shutdown()
            thread.join(timeout=2)


def test_actual_http_transport_sends_native_options_and_collects_sse(harness: ModuleType) -> None:
    with local_endpoint() as (endpoint, requests):
        prompt = harness.render_prompt(endpoint, [{"role": "user", "content": "public"}], 2)
        completion = harness.complete(endpoint, prompt, True, 2)
    assert prompt == "rendered-public-prompt"
    assert completion.content == "10118"
    assert 0 <= completion.first_content_ms <= completion.wall_ms
    assert completion.native_timings["cache_n"] == 90
    assert requests[-1] == {"path": "/completion", "payload": {
        "prompt": "rendered-public-prompt", "stream": True, "cache_prompt": True,
        "id_slot": 0, "temperature": 0, "seed": 4242, "n_predict": 16,
    }}


def test_redirect_is_refused_before_any_second_request(harness: ModuleType) -> None:
    with local_endpoint(redirect=True) as (endpoint, requests):
        with pytest.raises(harness.MeasurementError, match="redirected"):
            harness.render_prompt(endpoint, [{"role": "user", "content": "public"}], 2)
    assert len(requests) == 1


def published_capture(name: str) -> dict[str, Any]:
    return json.loads((SCRIPT.parent / name).read_text(encoding="utf-8"))


def test_published_receipts_bind_source_and_reconstruct_all_87_raw_records(
    harness: ModuleType,
) -> None:
    execution = published_capture("execution.json")
    assert execution["executed_runner_sha256"] == hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
    assert set(execution["receipts"]) == {
        "results.json", "pilot-results.json", "rejected-ram-cache-results.json",
        "state-isolation-results.json",
    }
    retained = 0
    for name, receipt in execution["receipts"].items():
        payload = (SCRIPT.parent / name).read_bytes()
        assert hashlib.sha256(payload).hexdigest() == receipt["sha256"]
        raw = json.loads(payload)
        export = raw.pop("public_export")
        assert export["raw_capture_sha256"] == receipt["raw_capture_sha256"]
        assert receipt["sha256"] != receipt["raw_capture_sha256"]
        assert raw["origin"] == "real_local_inference"
        assert len(raw["records"]) == receipt["completion_requests"]
        retained += len(raw["records"])
        if "fixture" in raw:
            raw["fixture"] = harness.build_fixture()
        reconstructed = (json.dumps(raw, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode()
        # Restore only the omitted public synthetic fixture. Every record must match the raw digest.
        assert hashlib.sha256(reconstructed).hexdigest() == receipt["raw_capture_sha256"]
    assert retained == execution["all_retained_completion_requests"] == 87
    assert execution["accepted_method_primary_requests"] == 16
    assert execution["backend"]["source_commit"] == "171527522610996f5f0acf12334e185156ca8f44"
    assert execution["backend"]["server_options"]["cache_ram_mib"] == 0
    assert execution["provider_inference_requests"] == 0
    assert execution["provider_billed_charges_usd"] is None
    assert execution["electricity_cost_usd"] is None


def test_published_final_metrics_preserve_failed_quality_despite_measured_reuse() -> None:
    report = published_capture("results.json")
    assert report["status"] == "completed" and report["experiment_valid"] is True
    assert report["counts"] == {
        "inference_requests": 37, "successful_requests": 37, "measured_requests": 16,
        "primer_requests": 18, "warmup_requests": 1, "control_requests": 2,
    }
    records = report["records"]
    assert [record["sequence"] for record in records] == list(range(1, 38))
    assert Counter(record["phase"] for record in records) == {
        "warmup": 1, "primer": 18, "measured": 16, "control": 2,
    }
    measured = [record for record in records if record["phase"] == "measured"]
    assert [record["condition"] for record in measured] == ["cold", "warm", "warm", "cold"] * 4
    for arm in ("cold", "warm"):
        rows = [record for record in measured if record["condition"] == arm]
        summary = report["summary"][arm]
        assert len(rows) == summary["request_count"] == 8
        cached = sum(record["native_timings"]["cache_n"] for record in rows)
        processed = sum(record["native_timings"]["prompt_n"] for record in rows)
        assert summary["cache_read_tokens"] == cached
        assert summary["newly_processed_prompt_tokens"] == processed
        assert summary["input_tokens"] == cached + processed == 8208
        assert summary["cache_reuse_fraction"] == pytest.approx(cached / (cached + processed))
        assert summary["native_counter_coverage"] == 1
        assert sum(record["answer_correct"] for record in rows) == 4
        for name in ("wall_ms", "first_content_ms"):
            assert summary[name + "_median"] == statistics.median(record[name] for record in rows)
        assert summary["prompt_processing_ms_median"] == statistics.median(
            record["native_timings"]["prompt_ms"] for record in rows
        )
    for name in ("wall", "first_content"):
        cold = report["summary"]["cold"][name + "_ms_median"]
        warm = report["summary"]["warm"][name + "_ms_median"]
        assert report["summary"][name + "_median_reduction_fraction"] == pytest.approx(1 - warm / cold)
    for index, case_id in enumerate(report["fixture"]["case_ids"]):
        pair = [record for record in measured if record["case_id"] == case_id]
        assert len(pair) == 2
        assert pair[0]["prompt_sha256"] == pair[1]["prompt_sha256"]
        assert pair[0]["content_sha256"] == pair[1]["content_sha256"]
        quality = report["quality"]["cases"][index]
        assert quality["baseline_score"] == quality["optimized_score"] == float(pair[0]["answer_correct"])
        assert quality["status"] == ("pass" if pair[0]["answer_correct"] else "fail")
    for record in records:
        native = record["native_timings"]
        assert record["input_tokens"] == native["cache_n"] + native["prompt_n"]
        assert 0 <= record["first_content_ms"] <= record["wall_ms"]
        assert record["status"] == "success" and record["truncated"] is False
        assert record["warnings"] == []
    assert all(report["control_checks"].values())
    controls = {record["condition"]: record for record in records if record["phase"] == "control"}
    assert (controls["repeat_prompt"]["native_timings"]["cache_n"]
            > controls["early_prefix_change"]["native_timings"]["cache_n"])
    assert report["summary"]["cold"]["cache_read_tokens"] == 0
    assert report["quality"]["status"] == "fail"
    assert report["quality"]["passed"] is False and report["quality"]["exit_code"] == 1
    assert report["quality"]["evaluated_count"] == report["quality"]["sample_count"] == 8
    assert report["quality"]["missing_count"] == 0
    assert report["quality"]["quality_delta"] == 0 and report["quality"]["ties"] == 8
    assert report["cost"]["provider_billed_usd"] is None
    assert report["cost"]["electricity_usd"] is None
    assert published_capture("execution.json")["acceptance"] == {
        "experimental_controls": "pass", "quality": "fail", "production_adoption_approved": False,
    }


def test_published_calibration_counterexample_and_text_omission_remain_explicit() -> None:
    rejected = published_capture("rejected-ram-cache-results.json")
    assert rejected["status"] == "completed" and rejected["experiment_valid"] is False
    assert rejected["counts"]["inference_requests"] == 37
    assert rejected["control_checks"]["early_change_reuses_less"] is False
    controls = {record["condition"]: record for record in rejected["records"]
                if record["phase"] == "control"}
    assert (controls["repeat_prompt"]["native_timings"]["cache_n"]
            == controls["early_prefix_change"]["native_timings"]["cache_n"])
    pilot = published_capture("pilot-results.json")
    assert pilot["protocol"]["case_count"] == 1
    assert pilot["counts"]["inference_requests"] == 9 and pilot["counts"]["measured_requests"] == 2
    assert pilot["summary"]["wall_median_reduction_fraction"] < 0
    state = published_capture("state-isolation-results.json")
    assert state["valid"] is True
    assert [record["native_timings"]["cache_n"] for record in state["records"]] == [0, 4, 0, 4]
    allowed_record_fields = {
        "sequence", "phase", "condition", "case_id", "cache_prompt", "prompt_sha256",
        "prompt_utf8_bytes", "status", "content_sha256", "answer_correct", "first_content_ms",
        "wall_ms", "native_timings", "input_tokens", "stop_type", "truncated", "warnings",
        "repetition",
    }
    for name in published_capture("execution.json")["receipts"]:
        report = published_capture(name)
        if "fixture" in report:
            assert set(report["fixture"]) == {
                "sha256", "catalogue_rows", "defined_case_count", "selected_case_count",
                "case_ids", "publication_scope",
            }
        for record in report["records"]:
            assert set(record) <= allowed_record_fields
            assert set(record["native_timings"]) == {
                "cache_n", "prompt_n", "prompt_ms", "predicted_n", "predicted_ms",
            }
