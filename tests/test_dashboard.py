"""Dashboard accounting, privacy, and snapshot exposition behavior."""
from __future__ import annotations

import importlib
import importlib.util
import json
import math
import re
from typing import Any

import pytest


def dashboard() -> Any:
    assert importlib.util.find_spec("cacheopt.dashboard") is not None, "dashboard is not implemented"
    return importlib.import_module("cacheopt.dashboard")


def event(**changes: Any) -> dict[str, Any]:
    value: dict[str, Any] = {
        "provider": "openai", "model": "test-model", "endpoint": "chat",
        "deployment": "local", "mode": "callback", "origin": "simulation",
        "timestamp": "2026-11-29T10:00:00+00:00", "status": "success",
        "usage": {"input_tokens": 100, "cache_read_tokens": 50, "cache_write_tokens": 0,
                  "ordinary_input_tokens": 50, "output_tokens": 10, "provenance": "native"},
    }
    value.update(changes)
    return value


def test_empty_observation_is_not_zero_cache_usage() -> None:
    result = dashboard().aggregate([])
    assert result["requests"] == 0
    assert result["usage"]["input_tokens"] is None
    assert result["ratios"]["token_hit_rate"]["value"] is None
    assert result["coverage"]["input_tokens"] == {"known": 0, "total": 0, "ratio": None}
    assert result["cost"]["estimated_cost"] is None


def test_weighted_ratios_use_only_same_complete_cohort() -> None:
    events = [
        event(usage={"input_tokens": 100, "cache_read_tokens": 90}),
        event(usage={"input_tokens": 900, "cache_read_tokens": 90}),
        event(status="partial", usage={"input_tokens": 500, "cache_read_tokens": 500}),
        event(usage={"input_tokens": 100}),
        event(usage={"input_tokens": 100, "cache_read_tokens": 0,
                     "states": {"cache_read_tokens": "unverified"}}),
    ]
    result = dashboard().aggregate(events)
    assert result["ratios"]["token_hit_rate"] == {
        "value": 0.18, "numerator": 180, "denominator": 1000,
        "included_requests": 2, "excluded_requests": 3,
    }
    assert result["ratios"]["request_hit_rate"]["value"] == 1.0
    assert result["coverage"]["cache_read_tokens"]["known"] == 3


def test_verified_zero_is_miss_but_zero_input_has_no_token_ratio() -> None:
    result = dashboard().aggregate([
        event(usage={"input_tokens": 0, "cache_read_tokens": 0}),
        event(usage={"input_tokens": 100, "cache_read_tokens": 0}),
    ])
    assert result["usage"]["cache_read_tokens"] == 0
    assert result["ratios"]["token_hit_rate"]["value"] == 0.0
    assert result["ratios"]["request_hit_rate"]["value"] == 0.0
    assert dashboard().aggregate([event(usage={"input_tokens": 0, "cache_read_tokens": 0})])[
        "ratios"]["token_hit_rate"]["value"] is None


@pytest.mark.parametrize("bad", [-1, True, 1.2, float("nan"), float("inf"), "100", 2**80])
def test_invalid_usage_is_not_a_numeric_sample(bad: object) -> None:
    result = dashboard().aggregate([event(usage={"input_tokens": bad})])
    assert result["usage"]["input_tokens"] is None
    assert result["coverage"]["input_tokens"]["known"] == 0
    json.dumps(result, allow_nan=False)


def test_inconsistent_read_does_not_produce_rate_above_one() -> None:
    result = dashboard().aggregate([event(usage={"input_tokens": 5, "cache_read_tokens": 10})])
    assert result["usage"]["cache_read_tokens"] is None
    assert result["ratios"]["token_hit_rate"]["value"] is None
    assert result["invalid_usage_fields"] == 1


def test_latest_final_snapshot_deduplicates_attempt_not_retry() -> None:
    events = [event(attempt_id="a", logical_request_id="logical", status="success"),
              event(attempt_id="a", logical_request_id="logical", status="partial",
                    timestamp="2026-11-29T09:59:59Z", usage={"input_tokens": 10}),
              event(attempt_id="b", logical_request_id="logical", status="failed")]
    result = dashboard().aggregate(events)
    assert result["requests"] == 2
    assert result["deduplicated_observations"] == 1
    assert result["usage"]["input_tokens"] == 200
    assert result["statuses"] == {"failed": 1, "success": 1}


def test_response_cache_hit_does_not_become_provider_cache_hit() -> None:
    result = dashboard().aggregate([event(response_cache_hit=True)])
    assert result["response_cache_hits"] == 1
    assert result["ratios"]["token_hit_rate"]["value"] is None


def test_out_of_order_utc_trends_keep_real_gaps_and_unknown_timestamps() -> None:
    result = dashboard().aggregate([
        event(timestamp="2026-11-29T12:05:20+02:00"),
        event(timestamp="2026-11-29T10:00:20Z"),
        event(timestamp="2026-11-29T10:01:00"),
    ])
    assert [row["timestamp"] for row in result["trends"]] == [
        "2026-11-29T10:00:00+00:00", "2026-11-29T10:05:00+00:00"]
    assert result["window"]["unknown_timestamps"] == 1
    assert result["window"]["end"] == "2026-11-29T10:05:20+00:00"


def test_origins_remain_separate_and_partial_cost_is_unavailable() -> None:
    result = dashboard().aggregate([
        event(origin="live", estimated_cost=0.01, currency="USD"),
        event(origin="simulation", estimated_cost=0.02, currency="EUR"),
    ])
    assert result["origins"] == {"live": 1, "simulation": 1}
    assert len(result["groups"]) == 2
    assert result["cost"]["estimated_cost"] is None
    assert result["cost"]["savings"] is None
    assert result["cost"]["priced_requests"] == 0


def test_only_versioned_fingerprints_and_allowlisted_fields_survive() -> None:
    secret = "CANARY-never-collect-prompts"
    good = "v1:" + "a" * 64
    events = [event(fingerprint=good, prompt=secret, headers={"Authorization": secret},
                    request_id=secret, usage={"input_tokens": 100, "prompt": secret}),
              event(fingerprint=secret)]
    result = dashboard().aggregate(events)
    serialized = json.dumps(result)
    assert secret not in serialized
    assert [row["fingerprint"] for row in result["requests_detail"]] == [good, None]
    assert good not in dashboard().prometheus(events)
    assert secret not in dashboard().dashboard_html(events)


def test_html_untrusted_metadata_cannot_escape_json_or_markup() -> None:
    attack = '</script><script>alert("x")</script>\\\n<svg onload=alert(1)>'
    html = dashboard().dashboard_html([event(model=attack)])
    assert html.count("</script>") == 1
    assert '<script>alert' not in html
    assert '<svg onload=' not in html
    embedded = re.search(r'<script id="cacheopt-data" type="application/json">(.*?)</script>',
                         html, re.DOTALL)
    assert embedded is not None
    data = json.loads(embedded.group(1))
    assert data["requests"] == 1
    assert 'src="http' not in html and 'href="http' not in html
    assert "unavailable" in html.lower()


def test_snapshot_prometheus_omits_missing_samples_and_uses_gauges() -> None:
    text = dashboard().prometheus([event(usage={"input_tokens": 100})])
    assert text.endswith("\n")
    assert "# TYPE cacheopt_window_input_tokens gauge" in text
    assert "# TYPE cacheopt_window_requests gauge" in text
    assert not re.search(r"^cacheopt_window_cache_read_tokens(?:\{| )", text, re.MULTILINE)
    assert not re.search(r"^cacheopt_window_token_hit_ratio(?:\{| )", text, re.MULTILINE)
    assert "_total" not in text
    for line in text.splitlines():
        if not line.startswith("#"):
            assert re.fullmatch(r'[a-zA-Z_:][a-zA-Z0-9_:]*(\{.*\})? [-+0-9.eE]+', line)
            assert math.isfinite(float(line.rsplit(" ", 1)[1]))


def test_high_cardinality_is_bounded_stable_and_no_raw_alias_labels() -> None:
    events = [event(provider=f"p{i}", model=f"secret-model-{i}", deployment=f"tenant-{i}",
                    endpoint=f"path-{i}", mode=f"mode-{i}") for i in range(2000)]
    result = dashboard().aggregate(events)
    text = dashboard().prometheus(events)
    assert len(result["groups"]) <= 64
    assert result["label_overflow_requests"] > 0
    assert len([line for line in text.splitlines() if not line.startswith("#")]) < 2500
    assert "secret-model-" not in text and "tenant-" not in text
    assert text == dashboard().prometheus(list(reversed(events)))
    assert sum(group["requests"] for group in result["groups"]) == 2000


def test_hypotheses_require_samples_and_do_not_claim_ttl_cause() -> None:
    fingerprint = "v1:" + "b" * 64
    events = [event(fingerprint=fingerprint, timestamp=f"2026-11-29T10:{i:02}:00Z",
                    usage={"input_tokens": 100, "cache_read_tokens": 90 if i < 10 else 0})
              for i in range(20)]
    assert dashboard().aggregate(events[:9])["findings"] == []
    findings = dashboard().aggregate(events)["findings"]
    collapse = next(row for row in findings if row["kind"] == "hit_rate_collapse")
    assert collapse["classification"] == "hypothesis"
    assert collapse["minimum_samples"] == 20
    assert collapse["samples"] == 20
    assert "unproven" in collapse["message"]
    mixed = [dict(row, model="new-model") if i >= 10 else row for i, row in enumerate(events)]
    assert not any(row["kind"] == "hit_rate_collapse"
                   for row in dashboard().aggregate(mixed)["findings"])


def test_latency_percentiles_use_observations_and_count_separate_timings() -> None:
    result = dashboard().aggregate([
        event(duration_seconds=1.0, first_byte_seconds=0.1),
        event(duration_seconds=3.0, first_content_seconds=0.5),
        event(duration_seconds=float("inf")),
    ])
    assert result["latency"]["duration_seconds"] == {"samples": 2, "p50": 1.0, "p95": 3.0}
    assert result["latency"]["first_byte_seconds"]["samples"] == 1
    assert result["latency"]["first_content_seconds"]["samples"] == 1


def test_native_and_normalized_zero_are_not_interchangeable() -> None:
    result = dashboard().aggregate([
        event(usage={"input_tokens": 100, "cache_read_tokens": 0,
                     "states": {"input_tokens": "observed", "cache_read_tokens": "observed"}}),
        event(usage={"input_tokens": 100, "cache_read_tokens": 0,
                     "states": {"input_tokens": "normalized", "cache_read_tokens": "normalized"}}),
        event(usage={"input_tokens": 100, "cache_read_tokens": 50,
                     "states": {"input_tokens": "normalized", "cache_read_tokens": "normalized"}}),
    ])
    assert result["ratios"]["token_hit_rate"]["value"] == 0.25
    assert result["ratios"]["request_hit_rate"]["value"] == 0.5
    assert result["coverage"]["cache_read_tokens"]["known"] == 2


def test_observer_aliases_preserve_scoped_model_and_prefix_drilldown() -> None:
    fp = "v1:" + "c" * 64
    model = "v1:" + "d" * 64
    result = dashboard().aggregate([{
        "provider": "openai", "model": "unknown", "model_fingerprint": model,
        "capture_surface": "gateway", "prefix_fingerprint": fp, "complete": False,
        "usage": {"input_tokens": 100, "cache_read_tokens": 50},
    }])
    row = result["requests_detail"][0]
    assert row["fingerprint"] == fp
    assert row["model"] == model
    assert row["mode"] == "gateway"
    assert result["ratios"]["token_hit_rate"]["value"] is None


def test_prometheus_collapses_equivalent_labelsets_without_duplicate_samples() -> None:
    text = dashboard().prometheus([event(provider="unknown-vendor-a"),
                                     event(provider="unknown-vendor-b")])
    requests = [line for line in text.splitlines() if line.startswith("cacheopt_window_requests{")]
    assert len(requests) == 1
    assert requests[0].endswith(" 2")


def test_overflow_does_not_combine_live_and_synthetic_group_measurements() -> None:
    events = [event(model=f"m{i}", origin="live" if i % 2 else "simulation") for i in range(100)]
    result = dashboard().aggregate(events)
    assert len(result["groups"]) <= 64
    assert {group["origin"] for group in result["groups"]} == {"live", "simulation"}
    assert sum(group["requests"] for group in result["groups"] if group["origin"] == "live") == 50


def test_unhashable_untrusted_state_and_provenance_do_not_crash() -> None:
    result = dashboard().aggregate([event(usage={
        "input_tokens": 100, "cache_read_tokens": 0, "provenance": [],
        "states": {"cache_read_tokens": []},
    })])
    assert result["requests"] == 1


def test_request_hit_ratio_uses_read_coverage_without_requiring_input_total() -> None:
    result = dashboard().aggregate([
        event(usage={"cache_read_tokens": 40}),
        event(usage={"input_tokens": 100, "cache_read_tokens": 0}),
        event(usage={"input_tokens": 100}),
    ])
    assert result["ratios"]["request_hit_rate"] == {
        "value": 0.5, "numerator": 1, "denominator": 2,
        "included_requests": 2, "excluded_requests": 1,
    }
    assert result["ratios"]["token_hit_rate"]["value"] == 0.0
    assert result["ratios"]["token_hit_rate"]["included_requests"] == 1


@pytest.mark.parametrize("usage_metadata", [{"usage_state": "partial"}, {"terminal": "incomplete"}])
def test_partial_normalizer_envelope_does_not_produce_complete_ratios(
    usage_metadata: dict[str, str],
) -> None:
    result = dashboard().aggregate([event(usage={
        "input_tokens": 100, "cache_read_tokens": 50, **usage_metadata,
    })])
    assert result["ratios"]["token_hit_rate"]["value"] is None
    assert result["ratios"]["request_hit_rate"]["value"] is None


def test_inconsistent_known_subsets_are_not_accepted_without_ordinary_count() -> None:
    result = dashboard().aggregate([event(usage={
        "input_tokens": 100, "cache_read_tokens": 60, "cache_write_tokens": 60,
    })])
    assert result["ratios"]["token_hit_rate"]["value"] is None
    assert result["usage"]["cache_read_tokens"] is None
    assert result["usage"]["cache_write_tokens"] is None


@pytest.mark.parametrize("state", ["null", "conflict"])
def test_unusable_counter_states_override_even_numeric_values(state: str) -> None:
    result = dashboard().aggregate([event(usage={
        "input_tokens": 100, "cache_read_tokens": 50, "states": {"cache_read_tokens": state},
    })])
    assert result["coverage"]["cache_read_tokens"]["known"] == 0


@pytest.mark.parametrize("state", ["partial", "incomplete", "unmapped"])
def test_incomplete_counter_states_do_not_enter_ratio_cohort(state: str) -> None:
    result = dashboard().aggregate([event(usage={
        "input_tokens": 100, "cache_read_tokens": 50, "states": {"cache_read_tokens": state},
    })])
    assert result["ratios"]["token_hit_rate"]["included_requests"] == 0


def test_unknown_envelope_state_preserves_observer_explicit_native_alias() -> None:
    result = dashboard().aggregate([event(usage={
        "input_tokens": 100, "cache_read_tokens": 50,
        "states": {"input_tokens": "unknown", "cache_read_tokens": "unknown"},
        "input_state": "observed", "cache_read_state": "observed",
    })])
    assert result["ratios"]["token_hit_rate"]["value"] == 0.5


def test_metric_alias_labels_have_bounded_vocabulary_across_snapshots() -> None:
    label_sets = set()
    for index in range(100):
        text = dashboard().prometheus([event(model=f"model-{index}", deployment=f"tenant-{index}")])
        label_sets.update(line.split(" ", 1)[0] for line in text.splitlines()
                          if line.startswith("cacheopt_window_requests{"))
    assert len(label_sets) == 1


@pytest.mark.parametrize("field", ["model", "prefix_scope"])
def test_long_distinct_identities_do_not_merge_for_hypotheses(field: str) -> None:
    events = [event(**{field: "a" * 128 + ("before" if i < 10 else "after")},
                    timestamp=f"2026-11-29T10:{i:02}:00Z",
                    usage={"input_tokens": 100, "cache_read_tokens": 90 if i < 10 else 0})
              for i in range(20)]
    assert not any(row["kind"] == "hit_rate_collapse"
                   for row in dashboard().aggregate(events)["findings"])


def test_response_cache_metadata_is_separate_from_provider_consumption() -> None:
    result = dashboard().aggregate([
        event(response_cache_hit=True), event(usage={"input_tokens": 100, "cache_read_tokens": 0}),
    ])
    assert result["usage"]["input_tokens"] == 100
    assert result["usage"]["cache_read_tokens"] == 0
    assert result["response_cache_usage"]["input_tokens"] == 100


def test_model_change_hint_is_hypothesis_with_minimum_sample_policy() -> None:
    events = [event(model="old-model" if i < 10 else "new-model",
                    timestamp=f"2026-11-29T10:{i:02}:00Z") for i in range(20)]
    hints = dashboard().aggregate(events)["findings"]
    hint = next(row for row in hints if row["kind"] == "model_mix_change")
    assert hint["classification"] == "hypothesis"
    assert hint["minimum_samples"] == 20
    assert not any(row["kind"] == "model_mix_change"
                   for row in dashboard().aggregate(events[:19])["findings"])


def test_usage_provenance_remains_visible_without_copying_arbitrary_values() -> None:
    canary = "CANARY-not-a-provenance-label"
    result = dashboard().aggregate([
        event(usage={"input_tokens": 100, "provenance": "native", "usage_format": "openai_chat"}),
        event(usage={"input_tokens": 100, "provenance": "normalized", "usage_format": "litellm"}),
        event(usage={"input_tokens": 100, "provenance": canary, "usage_format": canary}),
    ])
    assert result["usage_provenance"] == {"native": 1, "normalized": 1, "other": 1}
    assert result["usage_formats"] == {"litellm": 1, "openai_chat": 1, "other": 1}
    assert canary not in json.dumps(result)


def test_actual_normalizer_preserves_native_and_normalized_zero_distinction() -> None:
    from cacheopt.usage import normalize_usage

    wire = {"prompt_tokens": 100, "completion_tokens": 10,
            "prompt_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0}}
    native = normalize_usage(wire, "openai", "openai_chat", "native")
    normalized = normalize_usage(wire, "openai", "litellm", "normalized")
    result = dashboard().aggregate([event(usage=native), event(usage=normalized)])
    assert result["ratios"]["token_hit_rate"]["value"] == 0.0
    assert result["ratios"]["token_hit_rate"]["included_requests"] == 1
    assert result["coverage"]["cache_read_tokens"]["known"] == 1
