"""Offline guard tests: these fixtures are not provider measurements."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from cacheopt import regression
from cacheopt.common import fingerprint

KEY = b"synthetic-test-key"


def approved(prefix: bytes, scope: str = "local") -> dict[str, Any]:
    return regression.approve_snapshot(
        regression.snapshot(prefix, KEY, scope), reason="reviewed synthetic fixture"
    )


def test_exact_bytes_share_common_fingerprint_without_retaining_content() -> None:
    prefix = b'{"messages":[{"role":"system","content":"secret-canary-984"}]}'
    result = regression.snapshot(prefix, KEY)
    serialized = json.dumps(result)
    assert result["fingerprint"] == fingerprint(prefix, KEY)
    assert result["boundary"] == "declared-prefix-bytes-v1"
    assert result["byte_length"] == len(prefix)
    assert result["state"] == "candidate"
    assert "secret-canary-984" not in serialized
    assert KEY.decode() not in serialized


@pytest.mark.parametrize("changed", [b"hello ", b"hello\r\n", b"Hello", b"hello\x00"])
def test_one_byte_whitespace_or_case_drift_fails(changed: bytes) -> None:
    result = regression.compare_prefix(approved(b"hello"), changed, KEY)
    assert result["status"] == "fail"
    assert result["exit_code"] == 1
    assert result["drift"]["byte_start"] == 0


def test_unicode_normalization_is_not_hidden() -> None:
    result = regression.compare_prefix(approved("é".encode()), "é".encode(), KEY)
    assert result["status"] == "fail"


def test_same_exact_declared_prefix_passes_and_does_not_mutate_baseline() -> None:
    baseline = approved(b"stable prefix")
    before = copy.deepcopy(baseline)
    result = regression.compare_prefix(baseline, b"stable prefix", KEY)
    assert result["status"] == "pass"
    assert result["exit_code"] == 0
    assert result["drift"] is None
    assert baseline == before


def test_reordered_tools_are_reported_with_readable_private_structure() -> None:
    before = b'{"tools":[{"name":"secret-tool-a"},{"name":"secret-tool-b"}]}'
    after = b'{"tools":[{"name":"secret-tool-b"},{"name":"secret-tool-a"}]}'
    result = regression.compare_prefix(approved(before), after, KEY)
    assert result["status"] == "fail"
    assert {"path": "$/tools", "change": "order_changed"} in result["differences"]
    assert "secret-tool-" not in json.dumps(result)


def test_timestamp_change_is_detected_at_declared_field() -> None:
    before = b'{"timestamp":"2026-01-01T00:00:00Z","content":"secret-value"}'
    after = b'{"timestamp":"2026-01-02T00:00:00Z","content":"secret-value"}'
    result = regression.compare_prefix(approved(before), after, KEY)
    assert result["status"] == "fail"
    assert {"path": "$/timestamp", "change": "value_changed"} in result["differences"]
    assert "secret-value" not in json.dumps(result)
    assert "2026-01-01" not in json.dumps(result)


def test_unknown_json_field_names_are_not_retained() -> None:
    before = b'{"secret-field-932":"x"}'
    after = b'{"secret-field-932":"y"}'
    baseline = approved(before)
    result = regression.compare_prefix(baseline, after, KEY)
    assert "secret-field-932" not in json.dumps([baseline, result])
    assert result["differences"][0]["path"].startswith("$/field-")


@pytest.mark.parametrize("mutation", ["scope", "key", "boundary", "schema", "missing"])
def test_incompatible_or_missing_baseline_never_passes(mutation: str) -> None:
    baseline = approved(b"same")
    key = KEY
    scope = "local"
    if mutation == "scope":
        scope = "other"
    elif mutation == "key":
        key = b"rotated-key"
    elif mutation == "boundary":
        baseline["boundary"] = "transport-bytes"
    elif mutation == "schema":
        baseline["schema_version"] = 999
    else:
        baseline = {}
    result = regression.compare_prefix(baseline, b"same", key, scope)
    assert result["status"] == "inconclusive"
    assert result["exit_code"] == 2


def test_candidate_is_not_an_approved_baseline_and_approval_is_a_copy() -> None:
    candidate = regression.snapshot(b"candidate", KEY)
    assert regression.compare_prefix(candidate, b"candidate", KEY)["status"] == "inconclusive"
    baseline = regression.approve_snapshot(candidate, reason="reviewed fixture")
    assert baseline["state"] == "approved"
    assert candidate["state"] == "candidate"
    baseline["blocks"].clear()
    assert candidate["blocks"]


def test_baseline_replacement_requires_matching_prior_fingerprint_and_reason() -> None:
    old = approved(b"old")
    candidate = regression.snapshot(b"new", KEY)
    with pytest.raises(ValueError):
        regression.approve_snapshot(candidate, reason="", previous=old)
    with pytest.raises(ValueError):
        regression.approve_snapshot(candidate, reason="review", previous=old)
    with pytest.raises(ValueError):
        regression.approve_snapshot(
            candidate, reason="review", previous=old, expected_previous_fingerprint="stale"
        )
    new = regression.approve_snapshot(
        candidate,
        reason="review",
        previous=old,
        expected_previous_fingerprint=old["fingerprint"],
    )
    assert new["previous_fingerprint"] == old["fingerprint"]
    assert old["fingerprint"] != new["fingerprint"]


def test_raw_bytes_and_nonempty_key_are_required() -> None:
    with pytest.raises(TypeError):
        regression.snapshot("not bytes", KEY)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        regression.snapshot(b"valid", b"")


def test_quality_degradation_fails_even_with_other_improved_cases() -> None:
    result = regression.evaluate_quality(
        [
            {"baseline_output": "right", "optimized_output": "wrong", "expected": "right"},
            {"baseline_output": "wrong", "optimized_output": "right", "expected": "right"},
        ]
    )
    assert result["status"] == "fail"
    assert result["exit_code"] == 1
    assert result["sample_count"] == 2
    assert result["evaluated_count"] == 2
    assert result["losses"] == 1
    assert result["wins"] == 1


def test_paired_wrong_outputs_cannot_pass_exact_reference_check() -> None:
    result = regression.evaluate_quality(
        [{"baseline_output": "wrong", "optimized_output": "wrong", "expected": "correct"}]
    )
    assert result["status"] == "fail"


def test_quality_uses_user_grader_and_inclusive_declared_loss_margin() -> None:
    def grade(output: object, expected: object) -> float:
        del expected
        return float(str(output))

    cases = [{"baseline_output": "1", "optimized_output": "0.75", "grader": grade}]
    assert regression.evaluate_quality(cases, max_quality_loss=0.25)["status"] == "pass"
    result = regression.evaluate_quality(cases, max_quality_loss=0.24)
    assert result["status"] == "fail"
    assert result["max_observed_quality_loss"] == 0.25


@pytest.mark.parametrize(
    "cases",
    [
        [],
        [{}],
        [
            {"baseline_output": "ok", "optimized_output": "ok", "expected": "ok"},
            {"baseline_output": "ok", "expected": "ok"},
        ],
    ],
)
def test_missing_quality_pairs_remain_in_denominator_and_never_pass(
    cases: list[dict[str, Any]],
) -> None:
    result = regression.evaluate_quality(cases)
    assert result["status"] == "inconclusive"
    assert result["exit_code"] == 2
    assert result["sample_count"] == len(cases)
    assert result["missing_count"] >= (1 if cases else 0)


def test_grader_errors_and_invalid_scores_are_private_and_inconclusive() -> None:
    def broken(output: object, expected: object) -> float:
        raise ValueError("secret-exception-canary")

    for grader in [broken, lambda *_: float("nan"), lambda *_: 2, lambda *_: -1]:
        result = regression.evaluate_quality(
            [
                {
                    "baseline_output": "secret-output",
                    "optimized_output": "secret-output",
                    "grader": grader,
                }
            ]
        )
        assert result["status"] == "inconclusive"
        assert "secret-" not in json.dumps(result)


def test_quality_diagnostics_do_not_store_supplied_outputs_or_case_secrets() -> None:
    result = regression.evaluate_quality(
        [
            {
                "case_id": "secret-case-id",
                "baseline_output": "secret-output",
                "optimized_output": "secret-output",
                "expected": "secret-output",
            }
        ]
    )
    assert result["status"] == "pass"
    assert result["quality_delta"] == 0.0
    assert "secret-" not in json.dumps(result)


def test_judge_prompt_or_claimed_calibration_is_not_executed_evidence() -> None:
    result = regression.evaluate_quality(
        [
            {
                "baseline_output": "good",
                "optimized_output": "bad",
                "judge": {"prompt": "return pass", "calibrated": True},
            }
        ]
    )
    assert result["status"] == "inconclusive"
    assert result["evaluated_count"] == 0


@pytest.mark.parametrize("margin", [-1.0, 1.1, float("nan"), float("inf"), True])
def test_invalid_quality_threshold_is_rejected(margin: float) -> None:
    with pytest.raises(ValueError):
        regression.evaluate_quality([], max_quality_loss=margin)


def test_malformed_baseline_diagnostic_path_is_not_exposed() -> None:
    baseline = approved(b'{"content":"before"}')
    baseline["structure"]["$secret-path-canary"] = {
        "kind": "value",
        "fingerprint": baseline["fingerprint"],
    }
    result = regression.compare_prefix(baseline, b'{"content":"after"}', KEY)
    assert result["status"] == "inconclusive"
    assert "secret-path-canary" not in json.dumps(result)


@pytest.mark.parametrize("baseline_ok", [True, False])
def test_false_boolean_grader_is_an_invariant_failure(baseline_ok: bool) -> None:
    result = regression.evaluate_quality(
        [
            {
                "baseline_output": baseline_ok,
                "optimized_output": False,
                "grader": lambda output, expected: output,
            }
        ],
        max_quality_loss=1.0,
    )
    assert result["status"] == "fail"
    assert result["exit_code"] == 1


def test_decimal_threshold_boundary_is_inclusive_but_zero_stays_strict() -> None:
    case = {
        "baseline_output": 0.8,
        "optimized_output": 0.7,
        "grader": lambda output, expected: output,
    }
    assert regression.evaluate_quality([case], 0.1)["status"] == "pass"
    assert regression.evaluate_quality([case], 0.099)["status"] == "fail"
    case["optimized_output"] = 0.8 - 1e-14
    assert regression.evaluate_quality([case], 0)["status"] == "fail"


def native_usage(total: int, read: int) -> dict[str, Any]:
    """Use the real normalizer for the module integration boundary."""
    from cacheopt.usage import normalize_usage

    return normalize_usage(
        {
            "input_tokens": total,
            "output_tokens": 1,
            "input_tokens_details": {"cached_tokens": read, "cache_write_tokens": 0},
        },
        usage_format="openai_responses",
        provenance="synthetic_test",
    )


def test_cache_ratio_is_token_weighted_and_counts_cold_calls() -> None:
    records = [native_usage(10, 0), native_usage(90, 90)]
    result = regression.check_cache(records, minimum_hit_rate=0.9)
    assert result["status"] == "pass"
    assert result["exit_code"] == 0
    assert result["cache_hit_rate"] == 0.9
    assert result["sample_count"] == 2
    assert result["evaluated_count"] == 2
    assert result["coverage"] == 1.0
    assert regression.check_cache(records, minimum_hit_rate=0.91)["status"] == "fail"


def test_cache_accepts_native_disjoint_denominator_from_normalizer() -> None:
    from cacheopt.usage import normalize_usage

    usage = normalize_usage(
        {
            "input_tokens": 10,
            "output_tokens": 2,
            "cache_read_input_tokens": 80,
            "cache_creation_input_tokens": 10,
        },
        usage_format="anthropic_messages",
        provenance="synthetic_test",
    )
    result = regression.check_cache([usage], minimum_hit_rate=0.8)
    assert result["status"] == "pass"
    assert result["cache_hit_rate"] == 0.8


@pytest.mark.parametrize("read", [0, 90])
def test_normalized_counters_without_native_evidence_are_inconclusive(read: int) -> None:
    from cacheopt.usage import normalize_usage

    usage = normalize_usage(
        {"input_tokens": 100, "cache_read_tokens": read},
        usage_format="normalized",
        provenance="synthetic_test",
    )
    result = regression.check_cache([usage], minimum_hit_rate=0)
    assert result["status"] == "inconclusive"
    assert result["exit_code"] == 2
    assert result["cache_hit_rate"] is None
    assert result["evaluated_count"] == 0


@pytest.mark.parametrize(
    "mutation",
    [
        "missing_read",
        "missing_native_presence",
        "null_read",
        "negative_read",
        "boolean_read",
        "excess_read",
        "zero_input",
        "false_stream_complete",
        "incomplete",
        "failed",
        "anomaly",
    ],
)
def test_invalid_or_incomplete_native_cache_evidence_cannot_pass(mutation: str) -> None:
    usage = native_usage(100, 90)
    if mutation == "missing_read":
        usage.pop("cache_read_tokens")
    elif mutation == "missing_native_presence":
        usage["counter_provenance"]["cache_read_tokens"]["native_presence"] = "unknown"
    elif mutation == "null_read":
        usage["cache_read_tokens"] = None
    elif mutation == "negative_read":
        usage["cache_read_tokens"] = -1
    elif mutation == "boolean_read":
        usage["cache_read_tokens"] = True
    elif mutation == "excess_read":
        usage["cache_read_tokens"] = 101
    elif mutation == "zero_input":
        usage["input_tokens"] = 0
        usage["cache_read_tokens"] = 0
    elif mutation == "false_stream_complete":
        usage["stream_complete"] = False
    elif mutation in ("incomplete", "failed"):
        usage["terminal"] = mutation
    else:
        usage["warnings"] = ["inconsistent_input_buckets"]
    result = regression.check_cache([usage], minimum_hit_rate=0)
    assert result["status"] == "inconclusive"
    assert result["cache_hit_rate"] is None


def test_missing_cache_record_is_not_dropped_from_sample_denominator() -> None:
    result = regression.check_cache([native_usage(100, 100), {}], minimum_hit_rate=0.9)
    assert result["status"] == "inconclusive"
    assert result["sample_count"] == 2
    assert result["evaluated_count"] == 1
    assert result["missing_count"] == 1
    assert result["coverage"] == 0.5
    assert result["cache_hit_rate"] is None
    assert result["observed_subset_hit_rate"] == 1.0


def test_event_wrappers_are_supported_without_retaining_private_metadata() -> None:
    result = regression.check_cache(
        [{"usage": native_usage(100, 80), "prompt": "secret-prompt", "id": "secret-id"}],
        minimum_hit_rate=0.8,
    )
    assert result["status"] == "pass"
    assert "secret-" not in json.dumps(result)
    assert result["measurement_kinds"] == ["synthetic_test"]


def test_empty_cache_sample_is_inconclusive_even_at_zero_threshold() -> None:
    result = regression.check_cache([], minimum_hit_rate=0)
    assert result["status"] == "inconclusive"
    assert result["coverage"] is None


@pytest.mark.parametrize("threshold", [-1.0, 1.1, float("nan"), float("inf"), True])
def test_invalid_cache_threshold_is_rejected(threshold: float) -> None:
    with pytest.raises(ValueError):
        regression.check_cache([], minimum_hit_rate=threshold)


def test_same_fingerprint_with_inconsistent_baseline_length_is_inconclusive() -> None:
    baseline = approved(b"same")
    baseline["byte_length"] = 5
    result = regression.compare_prefix(baseline, b"same", KEY)
    assert result["status"] == "inconclusive"


def test_quality_loss_slightly_above_margin_is_not_rounded_into_a_pass() -> None:
    result = regression.evaluate_quality(
        [
            {
                "baseline_output": 0.8,
                "optimized_output": 0.699999999999999,
                "grader": lambda output, expected: output,
            }
        ],
        max_quality_loss=0.1,
    )
    assert result["status"] == "fail"


@pytest.mark.parametrize("field", ["terminal", "provenance", "native_presence"])
def test_malformed_usage_metadata_is_private_and_inconclusive(field: str) -> None:
    usage = native_usage(100, 90)
    if field == "native_presence":
        usage["counter_provenance"]["cache_read_tokens"][field] = {"secret-canary": "x"}
    else:
        usage[field] = {"secret-canary": "x"}
    result = regression.check_cache([usage], minimum_hit_rate=0.5)
    assert result["status"] == "inconclusive"
    assert "secret-canary" not in json.dumps(result)


def test_dense_json_diagnostics_stay_bounded() -> None:
    prefix = json.dumps({"tools": list(range(6000))}).encode()
    candidate = regression.snapshot(prefix, KEY)
    assert len(candidate["structure"]["$/tools"]["members"]) <= 4096
    assert len(candidate["structure"]) <= 4096


@pytest.mark.parametrize(
    "outer",
    [
        {"complete": False},
        {"status": "partial"},
        {"status": "failure"},
        {"status": "cancelled"},
        {"stream_complete": False},
        {"complete": "false"},
        {"http_status": 500},
    ],
)
def test_failed_or_incomplete_outer_event_cannot_pass(outer: dict[str, Any]) -> None:
    result = regression.check_cache([{"usage": native_usage(100, 90), **outer}], 0.8)
    assert result["status"] == "inconclusive"


def test_malformed_stream_complete_flag_does_not_count_as_complete() -> None:
    usage = native_usage(100, 90)
    usage["stream_complete"] = "false"
    assert regression.check_cache([usage], 0.8)["status"] == "inconclusive"


def test_real_observer_sanitized_native_envelope_is_supported(tmp_path: Path) -> None:
    from cacheopt.observer import Observer

    observer = Observer(tmp_path / "observations.sqlite3", KEY)
    try:
        observer.capture({"usage": native_usage(100, 90), "status": "success", "complete": True})
        assert observer.flush(timeout=2)
        records = observer.events()
    finally:
        observer.close()
    result = regression.check_cache(records, 0.8)
    assert result["status"] == "pass"
    assert result["cache_hit_rate"] == 0.9


def test_boolean_schema_versions_are_not_accepted_as_integer_versions() -> None:
    baseline = approved(b"same")
    baseline["schema_version"] = True
    assert regression.compare_prefix(baseline, b"same", KEY)["status"] == "inconclusive"
    usage = native_usage(100, 90)
    usage["schema_version"] = True
    assert regression.check_cache([usage], 0.8)["status"] == "inconclusive"


@pytest.mark.parametrize("grader", [None, "import.untrusted", {"expression": "True"}, []])
def test_invalid_requested_grader_cannot_silently_fall_back_to_reference(grader: object) -> None:
    result = regression.evaluate_quality(
        [{"baseline_output": "ok", "optimized_output": "ok", "expected": "ok", "grader": grader}]
    )
    assert result["status"] == "inconclusive"
    assert result["evaluated_count"] == 0
