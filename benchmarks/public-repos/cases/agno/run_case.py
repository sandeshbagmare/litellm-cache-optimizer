"""Execute Agno's real example through its real SDK, with network transport replaced."""

from __future__ import annotations

import argparse
import asyncio
import copy
import hashlib
import json
import os
import platform
import runpy
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path
from typing import Any

SOURCE = Path("cookbook/90_models/anthropic/tool_use.py")
SHA = "9a5bdbe2a87f1359074114849159399731827de9"


def encoded(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def prompt_payload(request: dict[str, Any]) -> dict[str, Any]:
    """An application-level view, not Anthropic's private token serialization."""
    return {key: request[key] for key in ("tools", "system", "messages") if key in request}


def run(repo: Path, output: Path) -> dict[str, Any]:
    repo = repo.resolve()
    output.mkdir(parents=True, exist_ok=True)
    allowed = (
        "PATH",
        "SystemRoot",
        "TEMP",
        "TMP",
        "USERPROFILE",
        "APPDATA",
        "LOCALAPPDATA",
        "COMSPEC",
    )
    process_environment = {name: os.environ[name] for name in allowed if name in os.environ}
    os.environ.clear()
    os.environ.update(process_environment)
    os.environ.update(AGNO_TELEMETRY="false", ANTHROPIC_API_KEY="offline-test-not-a-key")
    sys.path.insert(0, str(repo / "libs/agno"))
    import httpx2 as httpx
    from anthropic import Anthropic, AsyncAnthropic

    revision = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
    ).strip()
    if revision != SHA:
        raise ValueError(f"Expected pinned Agno {SHA}; found {revision}")
    original = subprocess.check_output(
        ["git", "-C", str(repo), "show", f"HEAD:{SOURCE.as_posix()}"]
    )
    baseline_file = output / "baseline_sample.py"
    baseline_file.write_bytes(original)
    readme = (repo / "README.md").read_text(encoding="utf-8")
    questions = [
        "Which agent frameworks does the supplied README say can be used?",
        "Which deployment templates does the supplied README list?",
    ]
    requests: dict[str, list[dict[str, Any]]] = {"baseline": [], "candidate": []}
    completions: dict[str, list[str | None]] = {"baseline": [], "candidate": []}

    def response(variant: str, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        requests[variant].append(body)
        # Test response only. Its zero usage is never reported as provider measurement.
        message = {
            "id": "msg_offline_test",
            "type": "message",
            "role": "assistant",
            "model": body["model"],
            "content": [{"type": "text", "text": "offline-test-response"}],
            "stop_reason": "end_turn",
            "stop_sequence": None,
            "usage": {
                "input_tokens": 0,
                "output_tokens": 0,
                "cache_creation_input_tokens": 0,
                "cache_read_input_tokens": 0,
            },
        }
        if not body.get("stream"):
            return httpx.Response(200, json=message)
        events = [
            (
                "message_start",
                {
                    "type": "message_start",
                    "message": {**message, "content": [], "stop_reason": None},
                },
            ),
            (
                "content_block_start",
                {
                    "type": "content_block_start",
                    "index": 0,
                    "content_block": {"type": "text", "text": ""},
                },
            ),
            (
                "content_block_delta",
                {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {"type": "text_delta", "text": "offline-test-response"},
                },
            ),
            ("content_block_stop", {"type": "content_block_stop", "index": 0}),
            (
                "message_delta",
                {
                    "type": "message_delta",
                    "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                    "usage": {"output_tokens": 0},
                },
            ),
            ("message_stop", {"type": "message_stop"}),
        ]
        content = "".join(f"event: {event}\ndata: {json.dumps(data)}\n\n" for event, data in events)
        return httpx.Response(200, text=content, headers={"content-type": "text/event-stream"})

    async def run_variant(variant: str, source: Path) -> None:
        agent = runpy.run_path(str(source), run_name="offline_benchmark")["agent"]
        def handler(request: httpx.Request) -> httpx.Response:
            return response(variant, request)
        with httpx.Client(transport=httpx.MockTransport(handler), trust_env=False) as client:
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler), trust_env=False
            ) as async_client:
                agent.model.client = Anthropic(
                    api_key="offline-test-not-a-key",
                    base_url="http://127.0.0.1/offline",
                    http_client=client,
                )
                agent.model.async_client = AsyncAnthropic(
                    api_key="offline-test-not-a-key",
                    base_url="http://127.0.0.1/offline",
                    http_client=async_client,
                )
                for mode in ("sync", "stream", "async", "async_stream"):
                    for question in questions:
                        task = (
                            "Use only this upstream README as context.\n\n"
                            + readme
                            + "\n\nQuestion: "
                            + question
                        )
                        if mode == "sync":
                            result = agent.run(task)
                            completions[variant].append(result.content)
                        elif mode == "stream":
                            completions[variant].append(
                                "".join(
                                    chunk.content or "" for chunk in agent.run(task, stream=True)
                                )
                            )
                        elif mode == "async":
                            result = await agent.arun(task)
                            completions[variant].append(result.content)
                        else:
                            chunks = agent.arun(task, stream=True)
                            completions[variant].append(
                                "".join([chunk.content or "" async for chunk in chunks])
                            )

    asyncio.run(run_variant("baseline", baseline_file))
    asyncio.run(run_variant("candidate", repo / SOURCE))
    payloads = {
        key: [encoded(prompt_payload(row)) for row in rows] for key, rows in requests.items()
    }
    common = {key: len(os.path.commonprefix(rows)) for key, rows in payloads.items()}
    markers = {key: sum("cache_control" in row for row in rows) for key, rows in requests.items()}
    marked_bytes = {
        key: sum(
            len(payload)
            for row, payload in zip(requests[key], payloads[key], strict=True)
            if row.get("cache_control") == {"type": "ephemeral"}
        )
        for key in requests
    }
    marker_stripped_requests = [
        {key: value for key, value in request.items() if key != "cache_control"}
        for request in requests["candidate"]
    ]
    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "src"))
    from cacheopt.regression import approve_snapshot, compare_prefix, snapshot

    # A public test key for reproducible content-free diagnostics, never a service credential.
    test_key = b"agno-public-benchmark-test-key-v1"
    stable_prefix = os.path.commonprefix(payloads["baseline"])
    approved = approve_snapshot(
        snapshot(stable_prefix, test_key, "agno-case"),
        reason="Research benchmark baseline, not a production baseline approval",
    )
    reordered = copy.deepcopy(prompt_payload(requests["candidate"][0]))
    reordered["tools"].reverse()
    injected = b"timestamp=2026-11-29T00:00:00Z\n" + stable_prefix
    faults = {
        "unchanged_prefix": compare_prefix(approved, stable_prefix, test_key, "agno-case")[
            "status"
        ],
        "timestamp_in_prefix": compare_prefix(approved, injected, test_key, "agno-case")["status"],
        "reordered_tools": compare_prefix(
            approved, encoded(reordered)[: len(stable_prefix)], test_key, "agno-case"
        )["status"],
    }
    report = {
        "schema_version": 1,
        "repository": "https://github.com/agno-agi/agno",
        "revision": revision,
        "license": "Apache-2.0",
        "source": SOURCE.as_posix(),
        "retrieved_at": "2026-11-29",
        "scope": "Original upstream tool-use Agent, real Agno and Anthropic SDK, HTTPX MockTransport only",
        "input": {
            "context_source": "README.md",
            "context_sha256": hashlib.sha256(readme.encode()).hexdigest(),
            "context_utf8_bytes": len(readme.encode()),
            "question_count": len(questions),
            "question_sha256": [
                hashlib.sha256(question.encode()).hexdigest() for question in questions
            ],
            "modes": ["sync", "stream", "async", "async_stream"],
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "anthropic": version("anthropic"),
            "httpx2": version("httpx2"),
            "ddgs": version("ddgs"),
        },
        "request_counts": {key: len(rows) for key, rows in requests.items()},
        "root_cache_control_request_counts": markers,
        "application_prompt_payload_bytes": {
            key: [len(row) for row in rows] for key, rows in payloads.items()
        },
        "marker_covered_application_payload_bytes_total": marked_bytes,
        "application_common_prefix_bytes": common,
        "application_common_prefix_gain_bytes": common["candidate"] - common["baseline"],
        "prompt_payloads_pairwise_identical": payloads["baseline"] == payloads["candidate"],
        "full_requests_identical_except_root_cache_control": requests["baseline"]
        == marker_stripped_requests,
        "test_transport_outputs_identical": completions["baseline"] == completions["candidate"],
        "prompt_payload_sha256": {
            key: [hashlib.sha256(row).hexdigest() for row in rows] for key, rows in payloads.items()
        },
        "fault_injection_controls": faults,
        "live_provider_requests": 0,
        "provider_cache_hit_rate": None,
        "provider_cached_tokens": None,
        "provider_cache_write_tokens": None,
        "provider_latency_change_ms": None,
        "provider_cost_change_usd": None,
        "answer_quality_change": None,
        "limitations": [
            "No provider requests: cache reads, cache writes, model token thresholds, latency, cost and answer quality are unmeasured.",
            "Marker-covered bytes are UTF-8 application JSON bytes, not tokens, eligibility, cache hits, or savings.",
            "Common prefix uses explicit tools/system/messages application ordering, not private provider serialization.",
            "Mock end-turn response exercises no tool execution; tools are still constructed and serialized by the real agent.",
            "The original sample's model ID emits an SDK deprecation warning; live use requires separate current-model review.",
        ],
    }
    (output / "wire_requests.json").write_text(json.dumps(requests, indent=2), encoding="utf-8")
    (output / "results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.repo, args.output), indent=2))
