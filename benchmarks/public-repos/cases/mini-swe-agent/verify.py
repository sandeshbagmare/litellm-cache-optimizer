"""Compare real adapter boundary traces; emit hashes/counts without prompt text."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from probe import encode, marker_paths, without_markers


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    candidate = json.loads(args.candidate.read_text(encoding="utf-8"))
    assert len(baseline["wire_traces"]) == len(candidate["wire_traces"]) == 3
    checks = []
    for index, (before, after) in enumerate(zip(baseline["wire_traces"], candidate["wire_traces"], strict=True)):
        assert encode(without_markers(before)) == encode(without_markers(after))
        assert not marker_paths(before)
        assert marker_paths(after) == [("messages", len(after["messages"]) - 1,
                                       "content", len(after["messages"][-1]["content"]) - 1)]
        assert baseline["requests"][index]["content_sha256"] == candidate["requests"][index]["content_sha256"]
        assert baseline["requests"][index]["tools_sha256"] == candidate["requests"][index]["tools_sha256"]
        assert baseline["requests"][index]["message_text_utf8_bytes"] == candidate["requests"][index]["message_text_utf8_bytes"]
        checks.append({"request": index + 1, "passed": True,
                       "wire_semantic_sha256": hashlib.sha256(encode(without_markers(after))).hexdigest(),
                       "baseline_wire_markers": 0, "candidate_wire_markers": 1,
                       "candidate_marker_paths": [list(path) for path in marker_paths(after)],
                       "message_text_utf8_bytes": candidate["requests"][index]["message_text_utf8_bytes"]})
    assert baseline["result"] == candidate["result"]
    args.output.write_text(json.dumps({
        "passed": True, "request_pair_count": 3, "checks": checks,
        "scope": "Exact ordered provider-wire JSON equality after recursively removing only cache_control; all request fields retained.",
        "baseline_marker_requests": 0, "candidate_marker_requests": 3,
        "baseline_text_bytes_through_explicit_markers": 0,
        "candidate_text_bytes_through_explicit_markers": sum(row["message_text_utf8_bytes"] for row in candidate["requests"]),
        "cache_hit_rate": None, "cached_tokens": None, "cost_savings_usd": None,
        "cache_latency_improvement_ms": None, "answer_quality_change": None,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
