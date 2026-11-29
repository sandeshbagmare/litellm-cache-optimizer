"""Guards the actual outgoing request change, not a reconstructed fixture."""

from pathlib import Path
from uuid import uuid4

import pytest
from run_case import run

ROOT = Path(__file__).resolve().parents[4]


@pytest.fixture(scope="module")
def result():
    output = ROOT / "artifacts/public-repo-benchmarks/agno/test-runs" / uuid4().hex
    return run(ROOT / "artifacts/public-repo-benchmarks/agno/repo", output)


def test_automatic_cache_option_reaches_all_four_wire_paths(result):
    assert result["root_cache_control_request_counts"] == {"baseline": 0, "candidate": 8}


def test_option_preserves_actual_prompt_tool_and_task_payloads(result):
    assert result["prompt_payloads_pairwise_identical"]
    assert result["full_requests_identical_except_root_cache_control"]
    assert result["application_common_prefix_gain_bytes"] == 0


def test_no_provider_savings_or_quality_are_fabricated(result):
    assert result["live_provider_requests"] == 0
    for key in (
        "provider_cache_hit_rate",
        "provider_cached_tokens",
        "provider_cache_write_tokens",
        "provider_latency_change_ms",
        "provider_cost_change_usd",
        "answer_quality_change",
    ):
        assert result[key] is None


def test_candidate_marker_covers_only_unchanged_payloads(result):
    assert result["marker_covered_application_payload_bytes_total"]["baseline"] == 0
    assert result["marker_covered_application_payload_bytes_total"]["candidate"] == sum(
        result["application_prompt_payload_bytes"]["candidate"]
    )


def test_timestamp_and_tool_reordering_fail_existing_cacheopt_regression_check(result):
    assert result["fault_injection_controls"] == {
        "unchanged_prefix": "pass",
        "timestamp_in_prefix": "fail",
        "reordered_tools": "fail",
    }
