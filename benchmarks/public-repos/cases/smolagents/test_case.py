"""Tests the real wire path and makes the deliberately broken config visible."""

import pytest
from benchmark import checkpoint_count, run_case


@pytest.fixture(scope="module")
def measured():
    return run_case()


def test_native_config_reaches_actual_http_system_block(measured):
    assert measured["baseline"]["checkpoints_per_request"] == [0] * 6
    assert measured["candidate"]["checkpoints_per_request"] == [1] * 6
    assert measured["candidate"]["explicit_checkpoint_coverage_fraction"] == 1


def test_exact_prompt_task_tools_and_generation_options_unchanged(measured):
    assert measured["invariants"]["all_body_fields_equal_except_cache_control"]
    assert measured["invariants"]["all_projected_prefix_bytes_equal"]
    assert measured["invariants"]["stub_tool_execution_answers_equal"]


def test_repeated_tasks_have_same_static_prefix_without_canonicalizing_content(measured):
    assert measured["baseline"]["unique_projected_prefixes"] == 1
    assert measured["candidate"]["unique_projected_prefixes"] == 1


def test_stripped_parameter_fault_is_caught_at_http_boundary(measured):
    assert measured["fault"]["checkpoints_per_request"] == [0] * 6
    assert measured["fault"]["explicit_checkpoint_coverage_fraction"] == 0
    assert measured["invariants"]["stripped_parameter_fault_detected"]


def test_no_marker_added_to_dynamic_task(measured):
    assert measured["invariants"]["each_candidate_has_one_system_checkpoint"]
    assert measured["invariants"]["candidate_has_no_message_checkpoints"]


def test_synthetic_usage_is_never_presented_as_provider_measurement(measured):
    for name in ("baseline", "candidate", "fault"):
        assert measured[name]["provider_cache_hit_rate"] is None
        assert measured[name]["provider_cached_tokens"] is None
        assert measured[name]["provider_cache_write_tokens"] is None
        assert measured[name]["provider_uncached_tokens"] is None
        assert measured[name]["provider_cost_usd"] is None
        assert measured[name]["provider_savings_usd"] is None
        assert measured[name]["provider_latency_ms"] is None
        assert measured[name]["answer_quality_score"] is None
    assert measured["paid_provider_calls"] == 0


def test_checkpoint_counter_handles_missing_and_nested_markers():
    assert checkpoint_count(None) == 0
    assert checkpoint_count({"system": [{"cache_control": {"type": "ephemeral"}}]}) == 1
