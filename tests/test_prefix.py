"""Tests for the redacted, caller-segmented request prefix analyzer."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from cacheopt import cli
from cacheopt.prefix import analyze_requests


def test_reports_stable_segments_and_first_divergence_without_content() -> None:
    records = [
        {
            "request": {"system": "shared instructions", "messages": ["first"]},
            "segments": [
                {"name": "system", "path": "/system", "value": "shared instructions", "token_count": 4},
                {"name": "history", "path": "/messages", "value": ["first"], "token_count": 2},
            ],
        },
        {
            "request": {"system": "shared instructions", "messages": ["second"]},
            "segments": [
                {"name": "system", "path": "/system", "value": "shared instructions", "token_count": 4},
                {"name": "history", "path": "/messages", "value": ["second"], "token_count": 3},
            ],
        },
    ]

    report = analyze_requests(records)

    pair = report["comparisons"][0]
    assert pair["from_request"] == 1
    assert pair["to_request"] == 2
    assert pair["common_segments"] == 1
    assert pair["first_divergent_segment"] == {
        "index": 1, "label": "history", "path": "/messages",
    }
    assert pair["stable_prefix_tokens"] == 4
    assert pair["current_prompt_tokens"] == 7
    assert pair["cacheable_token_share"] == pytest.approx(4 / 7)
    assert pair["longest_common_prefix_bytes"] > 0
    assert "shared instructions" not in json.dumps(report)


def test_identical_requests_have_full_prefix_and_no_divergence() -> None:
    record = {
        "request": {"messages": ["same"]},
        "segments": [{"name": "history", "path": "/messages", "value": ["same"], "token_count": 5}],
    }

    pair = analyze_requests([record, record])["comparisons"][0]

    assert pair["common_segments"] == 1
    assert pair["first_divergent_segment"] is None
    assert pair["cacheable_token_share"] == 1.0


def test_token_share_is_unknown_when_token_counts_are_missing() -> None:
    record = {"request": {}, "segments": [{"name": "system", "path": "/system", "value": "x"}]}

    pair = analyze_requests([record, record])["comparisons"][0]

    assert pair["cacheable_token_share"] is None
    assert pair["token_share_status"] == "token_counts_not_supplied_for_required_segments"


def test_redacts_untrusted_segment_labels_and_paths() -> None:
    records = [
        {
            "segments": [
                {"name": "system", "path": "/system", "value": "same"},
                {"name": "private-label-canary", "path": "/private-path-canary", "value": "first"},
            ]
        },
        {
            "segments": [
                {"name": "system", "path": "/system", "value": "same"},
                {"name": "private-label-canary", "path": "/private-path-canary", "value": "second"},
            ]
        },
    ]

    report = json.dumps(analyze_requests(records))

    assert "private-label-canary" not in report
    assert "private-path-canary" not in report


def test_rejects_extremely_large_integer_threshold_with_value_error() -> None:
    record = {"segments": [{"name": "system", "path": "/system", "value": "x"}]}

    with pytest.raises(ValueError):
        analyze_requests([record, record], 10**400)


@pytest.mark.parametrize(
    "records",
    [
        [],
        [{"request": {}, "segments": []}],
        [{"request": {}, "segments": [{"name": "x", "path": "/x", "value": "x", "token_count": -1}]}],
        [{"request": {}, "segments": [{"name": "x", "path": "/x", "value": object()}]}],
    ],
)
def test_rejects_invalid_capture_records(records: object) -> None:
    # Reach segment validation instead of failing every fixture at the two-record minimum.
    if isinstance(records, list):
        records = records * 2
    with pytest.raises(ValueError):
        analyze_requests(records)  # type: ignore[arg-type]


def test_cli_reads_capture_segments_and_returns_content_free_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    path = tmp_path / "capture.json"
    path.write_text(
        json.dumps(
            [
                {"segments": [{"name": "system", "path": "/system", "value": "private-a", "token_count": 4}]},
                {"segments": [{"name": "system", "path": "/system", "value": "private-b", "token_count": 5}]},
            ]
        ),
        encoding="utf-8",
    )

    code = cli.main(["prefix", "analyze", str(path), "--minimum-stable-token-share", "0.5"])
    captured = capsys.readouterr()

    result = json.loads(captured.out)
    assert code == 1
    assert result["status"] == "fail"
    assert "private-a" not in captured.out + captured.err
    assert "private-b" not in captured.out + captured.err
