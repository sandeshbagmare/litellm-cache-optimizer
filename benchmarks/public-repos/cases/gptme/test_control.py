"""Integrity checks for the no-change control, not model-answer quality tests."""
import json
from pathlib import Path

from benchmark import strip_cache, text_to_markers


def test_control_matches_baseline_exactly():
    root = Path(__file__).parent
    baseline = json.loads((root / "baseline.json").read_text(encoding="utf-8"))
    control = json.loads((root / "control.json").read_text(encoding="utf-8"))
    assert baseline["phase"] == "baseline"
    assert control["phase"] == "control"
    assert {key: value for key, value in baseline.items() if key != "phase"} == {
        key: value for key, value in control.items() if key != "phase"
    }
    assert control["provider_calls"] == 0
    assert control["provider_cache_hit_rate"] is None
    assert control["model_quality_change"] is None


def test_cache_metadata_projection_keeps_content_and_tools():
    original = {"messages": [{"content": [{"text": "retain", "cache_control": {"type": "ephemeral"}}]}],
                "tools": [{"name": "retain-tool"}]}
    assert strip_cache(original) == {
        "messages": [{"content": [{"text": "retain"}]}], "tools": [{"name": "retain-tool"}]
    }
    assert "cache_control" in original["messages"][0]["content"][0]


def test_byte_counter_only_counts_explicit_boundaries_and_utf8():
    text, markers = text_to_markers({"messages": [{"content": [
        {"type": "text", "text": "é", "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": "dynamic"},
    ]}]})
    assert text == "édynamic".encode()
    assert markers == [2]
