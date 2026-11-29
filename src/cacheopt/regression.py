"""Content-free exact-prefix checks and independent, paired quality/cache gates.

``snapshot`` creates a candidate only; persist it separately from approved baselines.
``approve_snapshot`` is an explicit acknowledgement, not human authentication. Checks
perform no IO. Exactness covers the supplied declared bytes, not provider tokens or
uncaptured HTTP bytes. HMAC metadata reveals equality, lengths and structure.

Quality cases supply ``baseline_output`` and ``optimized_output``, with ``expected``
for deterministic equality or a trusted local ``grader(output, expected)`` callable.
Graders return bool or a finite score in [0, 1], higher is better. Case dictionaries
are paired units; callers own corpus/state/repeat matching and cache isolation.
Results describe this supplied corpus only, without statistical equivalence claims.
No prompts, outputs, arbitrary IDs, grader exception text or callable source are
included in result dictionaries. No remote grader or downloaded code is executed.
"""

from __future__ import annotations

import copy
import hmac
import json
import math
import re
from collections import Counter
from decimal import Decimal
from typing import Any

from cacheopt.common import fingerprint

_BOUNDARY = "declared-prefix-bytes-v1"
_SCHEME = "hmac-sha256-v1"
_BLOCK_SIZE = 64
_MAX_NODES = 4096
_DIGEST = re.compile(r"v1:[0-9a-f]{64}\Z")
_LABELS = frozenset(
    {
        "system",
        "messages",
        "role",
        "content",
        "tools",
        "type",
        "function",
        "name",
        "description",
        "parameters",
        "properties",
        "required",
        "items",
        "input_schema",
        "timestamp",
        "model",
        "temperature",
        "cache_control",
        "top_p",
        "tool_choice",
        "max_tokens",
        "text",
        "metadata",
        "instructions",
        "input",
        "output",
        "format",
    }
)


def _result(status: str, **fields: Any) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "status": status,
        "passed": status == "pass",
        "exit_code": {"pass": 0, "fail": 1, "inconclusive": 2}[status],
        **fields,
    }


def _identity(prefix: bytes, key: bytes, scope: str) -> str:
    if not isinstance(prefix, bytes) or not isinstance(key, bytes):
        raise TypeError("Prefix and fingerprint key must be exact bytes.")
    if not isinstance(scope, str) or not scope or "\0" in scope:
        raise ValueError("Scope must be a nonempty public identifier without NUL.")
    return fingerprint(prefix, key, scope)


def _private(data: bytes, key: bytes, scope: str, purpose: str) -> str:
    return fingerprint(data, key, f"cacheopt-regression:{purpose}:{scope}")


def _structure(prefix: bytes, key: bytes, scope: str) -> dict[str, dict[str, Any]]:
    """JSON is diagnostic only: it never replaces exact-byte comparison."""
    nodes: dict[str, dict[str, Any]] = {}
    if len(prefix) > 1024 * 1024:
        return nodes

    def visit(value: Any, path: str, depth: int) -> None:
        if depth > 64 or len(nodes) >= _MAX_NODES:
            return
        encoded = json.dumps(value, ensure_ascii=True, allow_nan=False).encode()
        node: dict[str, Any] = {
            "kind": "value",
            "fingerprint": _private(encoded, key, scope, "json-value"),
        }
        nodes[path] = node
        if isinstance(value, dict):
            node["kind"] = "object"
            members: list[str] = []
            for index, (label, child) in enumerate(value.items()):
                if index >= _MAX_NODES:
                    break
                safe = (
                    label
                    if label in _LABELS
                    else "field-" + _private(label.encode(), key, scope, "json-label")[-16:]
                )
                members.append(safe)
                visit(child, f"{path}/{safe}", depth + 1)
            node["members"] = members
        elif isinstance(value, list):
            node["kind"] = "array"
            node["members"] = [
                _private(
                    json.dumps(child, ensure_ascii=True, allow_nan=False).encode(),
                    key,
                    scope,
                    "json-value",
                )
                for child in value[:_MAX_NODES]
            ]
            for index, child in enumerate(value[:_MAX_NODES]):
                visit(child, f"{path}/{index}", depth + 1)

    try:
        value = json.loads(prefix)
        visit(value, "$", 0)
    except (ValueError, UnicodeError, RecursionError):
        return {}
    return nodes


def snapshot(prefix: bytes, key: bytes, scope: str = "local") -> dict[str, Any]:
    """Create a deterministic, privacy-preserving baseline *candidate*; write nothing.

    Block HMACs locate drift to a 64-byte window. JSON paths/order are best-effort
    diagnostics (up to 1 MiB/4096 nodes/64 levels); unknown field names are keyed.
    Raw values are never retained and normalization cannot hide byte differences.
    """
    exact = _identity(prefix, key, scope)
    return {
        "schema_version": 1,
        "state": "candidate",
        "scheme": _SCHEME,
        "boundary": _BOUNDARY,
        "scope": scope,
        "fingerprint": exact,
        "key_id": _private(b"key-identity-v1", key, "local", "key-id"),
        "byte_length": len(prefix),
        "block_size": _BLOCK_SIZE,
        "blocks": [
            _private(
                offset.to_bytes(8, "big") + prefix[offset : offset + _BLOCK_SIZE],
                key,
                scope,
                "byte-block",
            )
            for offset in range(0, len(prefix), _BLOCK_SIZE)
        ],
        "structure": _structure(prefix, key, scope),
        "privacy": "No raw prefix retained; keyed equality, length and structure remain visible.",
    }


def _valid_snapshot(value: dict[str, Any]) -> bool:
    if (
        type(value.get("schema_version")) is not int
        or value.get("schema_version") != 1
        or value.get("scheme") != _SCHEME
        or value.get("boundary") != _BOUNDARY
        or value.get("block_size") != _BLOCK_SIZE
        or value.get("state") not in ("candidate", "approved")
    ):
        return False
    for field in ("fingerprint", "key_id"):
        if not isinstance(value.get(field), str) or not _DIGEST.fullmatch(value[field]):
            return False
    size = value.get("byte_length")
    blocks = value.get("blocks")
    structure = value.get("structure")
    if (
        type(size) is not int
        or size < 0
        or not isinstance(blocks, list)
        or len(blocks) != (size + _BLOCK_SIZE - 1) // _BLOCK_SIZE
        or not all(isinstance(item, str) and _DIGEST.fullmatch(item) for item in blocks)
        or not isinstance(structure, dict)
        or len(structure) > _MAX_NODES
    ):
        return False
    for path, node in structure.items():
        if not isinstance(path, str) or (path != "$" and not path.startswith("$/")):
            return False
        if any(
            part not in _LABELS and not re.fullmatch(r"field-[0-9a-f]{16}|[0-9]+", part)
            for part in path.split("/")[1:]
        ):
            return False
        if (
            not isinstance(node, dict)
            or node.get("kind") not in ("object", "array", "value")
            or not isinstance(node.get("fingerprint"), str)
            or not _DIGEST.fullmatch(node["fingerprint"])
        ):
            return False
        if node["kind"] in ("object", "array"):
            members = node.get("members")
            if not isinstance(members, list) or not all(isinstance(x, str) for x in members):
                return False
    return True


def approve_snapshot(
    candidate: dict[str, Any],
    *,
    reason: str,
    previous: dict[str, Any] | None = None,
    expected_previous_fingerprint: str | None = None,
) -> dict[str, Any]:
    """Explicitly approve a copy; require optimistic identity when replacing a baseline.

    Caller must persist candidates and baselines separately and prevent accidental
    path replacement. This acknowledgement does not authenticate a human reviewer.
    """
    if not reason.strip() or not _valid_snapshot(candidate) or candidate["state"] != "candidate":
        raise ValueError("Approval requires a valid candidate and a recorded review reason.")
    if previous is not None and (
        not _valid_snapshot(previous)
        or previous["state"] != "approved"
        or expected_previous_fingerprint != previous["fingerprint"]
    ):
        raise ValueError("Replacement requires the matching prior approved fingerprint.")
    result = copy.deepcopy(candidate)
    result["state"] = "approved"
    result["approval"] = {"reason": reason.strip(), "human_identity_verified": False}
    result["previous_fingerprint"] = previous["fingerprint"] if previous else None
    return result


def _differences(
    before: dict[str, dict[str, Any]],
    after: dict[str, dict[str, Any]],
) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    for path in sorted(before.keys() | after.keys()):
        old, new = before.get(path), after.get(path)
        change = ""
        if old is None:
            change = "field_added"
        elif new is None:
            change = "field_removed"
        elif old["kind"] != new["kind"]:
            change = "type_changed"
        elif old["fingerprint"] != new["fingerprint"]:
            if old["kind"] == "value":
                change = "value_changed"
            elif old["members"] != new["members"] and Counter(old["members"]) == Counter(
                new["members"]
            ):
                change = "order_changed"
        if change:
            result.append({"path": path, "change": change})
        if len(result) >= 100:
            break
    return result or [{"path": "$", "change": "representation_changed"}]


def compare_prefix(
    baseline: dict[str, Any],
    prefix: bytes,
    key: bytes,
    scope: str = "local",
) -> dict[str, Any]:
    """Read-only exact-byte check; invalid/mismatched contracts are inconclusive."""
    actual = snapshot(prefix, key, scope)
    if not _valid_snapshot(baseline) or baseline["state"] != "approved":
        return _result("inconclusive", reason="missing_or_unapproved_baseline", drift=None)
    if baseline.get("scope") != scope or not hmac.compare_digest(
        baseline["key_id"], actual["key_id"]
    ):
        return _result("inconclusive", reason="scope_or_key_identity_mismatch", drift=None)
    if hmac.compare_digest(baseline["fingerprint"], actual["fingerprint"]):
        if (
            baseline["byte_length"] != actual["byte_length"]
            or baseline["blocks"] != actual["blocks"]
        ):
            return _result("inconclusive", reason="baseline_metadata_inconsistent", drift=None)
        return _result("pass", drift=None, differences=[], fingerprint=actual["fingerprint"])
    old_blocks, new_blocks = baseline["blocks"], actual["blocks"]
    index = next(
        (
            i
            for i, pair in enumerate(zip(old_blocks, new_blocks, strict=False))
            if not hmac.compare_digest(pair[0], pair[1])
        ),
        min(len(old_blocks), len(new_blocks)),
    )
    start = index * _BLOCK_SIZE
    end = min(start + _BLOCK_SIZE, max(baseline["byte_length"], len(prefix)))
    return _result(
        "fail",
        fingerprint=actual["fingerprint"],
        baseline_fingerprint=baseline["fingerprint"],
        byte_length=len(prefix),
        baseline_byte_length=baseline["byte_length"],
        drift={"byte_start": start, "byte_end": end, "precision": "64-byte block"},
        differences=_differences(baseline["structure"], actual["structure"]),
    )


def _threshold(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Threshold must be a finite number in [0, 1].")
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("Threshold must be a finite number in [0, 1].")
    return float(value)


def _score(value: object) -> float | None:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)) and math.isfinite(value) and 0 <= value <= 1:
        return float(value)
    return None


def _same(actual: object, expected: object) -> bool:
    if type(actual) is not type(expected):
        return False
    if isinstance(actual, dict) and isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            _same(value, expected[key]) for key, value in actual.items()
        )
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _same(a, b) for a, b in zip(actual, expected, strict=True)
        )
    return bool(actual == expected)


def evaluate_quality(
    cases: list[dict[str, Any]],
    max_quality_loss: float = 0.0,
) -> dict[str, Any]:
    """Grade complete paired outputs. Missing pairs are never silently dropped.

    Loss threshold applies per case, so other improvements cannot hide a loss.
    Exact-reference candidate failures always fail, even if the baseline was bad.
    A model-judge prompt or claimed calibration alone is not executed evidence;
    use an explicitly supplied local grader for already obtained actual results.
    """
    margin = _threshold(max_quality_loss)
    rows: list[dict[str, Any]] = []
    deltas: list[float] = []
    failures = 0
    wins = losses = ties = 0
    for index, case in enumerate(cases):
        row: dict[str, Any] = {"case_index": index, "status": "inconclusive"}
        rows.append(row)
        if not all(
            name in case and case[name] is not None
            for name in ("baseline_output", "optimized_output")
        ):
            row["reason"] = "missing_paired_output"
            continue
        grader = case.get("grader")
        if "grader" in case and not callable(grader):
            row["reason"] = "invalid_requested_grader"
            continue
        try:
            if callable(grader):
                before_raw = grader(case["baseline_output"], case.get("expected"))
                after_raw = grader(case["optimized_output"], case.get("expected"))
                before, after = _score(before_raw), _score(after_raw)
                if isinstance(before_raw, bool) != isinstance(after_raw, bool):
                    row["reason"] = "inconsistent_grader_score_types"
                    continue
                kind = "user_boolean_invariant" if isinstance(after_raw, bool) else "user_grader"
            elif "expected" in case and "judge" not in case:
                before = float(_same(case["baseline_output"], case["expected"]))
                after = float(_same(case["optimized_output"], case["expected"]))
                kind = "deterministic_reference"
            else:
                row["reason"] = "missing_evaluator_or_actual_judge_results"
                continue
        except Exception:
            row["reason"] = "grader_error_details_redacted"
            continue
        if before is None or after is None:
            row["reason"] = "invalid_grader_score"
            continue
        # Compare declared decimal scores without relaxing the frozen threshold.
        decimal_delta = Decimal(str(after)) - Decimal(str(before))
        delta = float(decimal_delta)
        deltas.append(delta)
        failed = -decimal_delta > Decimal(str(margin)) or (
            kind in ("deterministic_reference", "user_boolean_invariant") and after != 1
        )
        failures += int(failed)
        wins += int(delta > 0)
        losses += int(delta < 0)
        ties += int(delta == 0)
        row.update(
            status="fail" if failed else "pass",
            evaluator=kind,
            baseline_score=before,
            optimized_score=after,
            quality_delta=delta,
        )
    missing = len(cases) - len(deltas)
    status = "fail" if failures else "inconclusive" if missing or not cases else "pass"
    return _result(
        status,
        sample_count=len(cases),
        evaluated_count=len(deltas),
        missing_count=missing,
        coverage=len(deltas) / len(cases) if cases else None,
        max_quality_loss=margin,
        max_observed_quality_loss=max([0.0, *(-d for d in deltas)]),
        quality_delta=sum(deltas) / len(deltas) if deltas else None,
        wins=wins,
        losses=losses,
        ties=ties,
        cases=rows,
        evidence_scope="Supplied paired cases only; no live calls or statistical equivalence inferred.",
    )


def _native_count(usage: dict[str, Any], field: str) -> int | None:
    value = usage.get(field)
    states = usage.get("states")
    provenance = usage.get("counter_provenance")
    if (
        type(value) is not int
        or value < 0
        or not isinstance(states, dict)
        or states.get(field) != "observed"
        or not isinstance(provenance, dict)
    ):
        return None
    detail = provenance.get(field)
    if not isinstance(detail, dict) or detail.get("native_presence") not in (
        "mapping",
        "sdk_fields_set",
    ):
        return None
    return value


def _cache_counts(usage: dict[str, Any]) -> tuple[int, int] | None:
    if (
        type(usage.get("schema_version")) is not int
        or usage.get("schema_version") != 1
        or usage.get("usage_state") != "present"
        or not (usage.get("stream_complete") is None or usage.get("stream_complete") is True)
        or usage.get("terminal") not in ("unknown", "completed")
        or not isinstance(usage.get("provenance"), str)
        or usage.get("warnings") != []
    ):
        return None
    read = _native_count(usage, "cache_read_tokens")
    total = _native_count(usage, "input_tokens")
    states = usage.get("states")
    if total is None and isinstance(states, dict) and states.get("input_tokens") == "derived":
        parts = [
            _native_count(usage, field)
            for field in ("ordinary_input_tokens", "cache_read_tokens", "cache_write_tokens")
        ]
        if all(part is not None for part in parts):
            derived = sum(part for part in parts if part is not None)
            if type(usage.get("input_tokens")) is int and usage["input_tokens"] == derived:
                total = derived
    if read is None or total is None or total <= 0 or read > total:
        return None
    return read, total


def _event_usage(record: dict[str, Any]) -> dict[str, Any]:
    nested = record.get("usage")
    if not isinstance(nested, dict):
        return record
    for flag in ("complete", "stream_complete"):
        if flag in record and record[flag] is not True:
            return {}
    if "status" in record and record["status"] not in ("success", "completed"):
        return {}
    for name in ("http_status", "status_code"):
        if name in record and (type(record[name]) is not int or not 200 <= record[name] < 300):
            return {}
    if "schema_version" not in nested and type(record.get("schema_version")) is int:
        # Observer v1 retains warning counts, not arbitrary warning strings.
        count = nested.get("warning_count")
        if record["schema_version"] == 1 and type(count) is int and count >= 0:
            return {
                **nested,
                "schema_version": 1,
                "warnings": [] if count == 0 else ["sanitized_warning_present"],
            }
    return nested


def check_cache(records: list[dict[str, Any]], minimum_hit_rate: float) -> dict[str, Any]:
    """Gate native-vetted read/total input tokens across *all* submitted requests.

    Records are canonical ``normalize_usage`` dictionaries or observation events
    containing one as ``usage``. Inclusive inputs need native presence; disjoint
    input totals must derive from three native ordinary/read/write counters. This
    checks the reported schema, not authenticated wire provenance. Normalized-only
    counters cannot establish a native zero or hit. Cold calls remain included.
    Unknown, malformed or incomplete records remain in the sample denominator and
    make the full rate inconclusive; the observed subset is separately labelled.
    """
    minimum = _threshold(minimum_hit_rate)
    observed_read = observed_input = evaluated = 0
    kinds: set[str] = set()
    rows: list[dict[str, Any]] = []
    for index, record in enumerate(records):
        usage = _event_usage(record)
        counts = _cache_counts(usage)
        provenance = usage.get("provenance")
        kinds.add(
            provenance
            if isinstance(provenance, str)
            and provenance
            in {
                "synthetic",
                "synthetic_test",
                "simulation",
                "recorded_provider",
                "live_provider",
                "provider_native",
                "callback",
                "gateway",
                "unknown",
            }
            else "unknown"
        )
        if counts is None:
            rows.append(
                {
                    "record_index": index,
                    "status": "inconclusive",
                    "reason": "native_usage_missing_invalid_or_incomplete",
                }
            )
            continue
        read, total = counts
        observed_read += read
        observed_input += total
        evaluated += 1
        rows.append({"record_index": index, "status": "observed"})
    missing = len(records) - evaluated
    observed_rate = observed_read / observed_input if observed_input else None
    complete = bool(records) and not missing and observed_rate is not None
    status = (
        ("fail" if observed_rate is not None and observed_rate < minimum else "pass")
        if complete
        else "inconclusive"
    )
    return _result(
        status,
        minimum_hit_rate=minimum,
        sample_count=len(records),
        evaluated_count=evaluated,
        missing_count=missing,
        coverage=evaluated / len(records) if records else None,
        cache_hit_rate=observed_rate if complete else None,
        observed_subset_hit_rate=observed_rate,
        observed_cache_read_tokens=observed_read,
        observed_input_tokens=observed_input,
        denominator="sum(input_tokens), including submitted cold calls; read tokens only numerator",
        measurement_kinds=sorted(kinds),
        records=rows,
        evidence_scope="Supplied schema-native usage only; no live calls or wire provenance inferred.",
    )
