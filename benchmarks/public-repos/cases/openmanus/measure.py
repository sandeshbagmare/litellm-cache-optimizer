"""Measure local exact-byte request invariants; never infer provider savings."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import statistics
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from harness import load_upstream, run_capture


def lcp(left: bytes, right: bytes) -> int:
    return next(
        (index for index, (a, b) in enumerate(zip(left, right, strict=False)) if a != b),
        min(len(left), len(right)),
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--stage", required=True, choices=("baseline", "candidate"))
    args = parser.parse_args()
    upstream = load_upstream(args.repo)
    records: list[dict[str, Any]] = []
    prefixes = []
    tools_bytes = []
    invariants = []
    for index in range(12):
        result = run_capture(upstream, bool(index % 2), f"Inspect public example {index}.")
        prefix = result["prefix"]
        prefixes.append(prefix)
        tool_bytes = json.dumps(
            result["payload"]["tools"], separators=(",", ":"), ensure_ascii=False
        ).encode()
        tools_bytes.append(tool_bytes)
        before = {row["function"]["name"]: row for row in result["raw_tools"]}
        after = {row["function"]["name"]: row for row in result["payload"]["tools"]}
        invariants.append(before == after and result["messages"] == result["original_messages"])
        records.append(
            {
                "request_index": index,
                "discovery_reversed": bool(index % 2),
                "sdk_wire_utf8": result["wire"].decode(),
                "projected_prefix_sha256": hashlib.sha256(prefix).hexdigest(),
                "projected_prefix_bytes": len(prefix),
                "tools_bytes": len(tool_bytes),
            }
        )
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / f"{args.stage}-raw.json").write_text(json.dumps(records, indent=2))
    tests = ET.parse(args.output / f"{args.stage}-tests.xml").getroot()
    suite = tests if tests.tag == "testsuite" else tests.find("testsuite")
    if suite is None:
        raise ValueError("Missing JUnit testsuite")
    tool_prefixes = [lcp(a, b) for a, b in zip(tools_bytes, tools_bytes[1:], strict=False)]
    stable_pairs = sum(a == b for a, b in zip(prefixes, prefixes[1:], strict=False))
    measured = {
        "stage": args.stage,
        "requests": 12,
        "comparisons": 11,
        "unique_static_prefix_projections": len(set(prefixes)),
        "adjacent_equal_static_prefix_projections": stable_pairs,
        "adjacent_equal_static_prefix_projection_rate": stable_pairs / 11,
        "static_prefix_projection_bytes": sorted(set(map(len, prefixes))),
        "tool_schema_serialization_bytes": sorted(set(map(len, tools_bytes))),
        "mean_adjacent_common_tool_schema_prefix_bytes": statistics.mean(tool_prefixes),
        "schema_and_message_invariants_passed": sum(invariants),
        "tests": {
            key: int(suite.attrib.get(key, 0)) for key in ("tests", "failures", "errors", "skipped")
        },
        "provider_cache_hit_rate": None,
        "cached_tokens": None,
        "cost_usd": None,
        "provider_latency_ms": None,
        "answer_quality": None,
        "source_revision": subprocess.check_output(
            ["git", "-C", str(args.repo), "rev-parse", "HEAD"], text=True
        ).strip(),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": {
                name: importlib.metadata.version(name)
                for name in (
                    "openai",
                    "httpx",
                    "pydantic",
                    "tiktoken",
                    "tenacity",
                    "mcp",
                    "pytest",
                    "pytest-asyncio",
                    "coverage",
                )
            },
        },
    }
    (args.output / f"{args.stage}-metrics.json").write_text(json.dumps(measured, indent=2))
    print(json.dumps(measured, indent=2))


if __name__ == "__main__":
    main()
