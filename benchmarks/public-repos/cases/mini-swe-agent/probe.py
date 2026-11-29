"""Capture the real mini-swe hello-world loop at its mocked LiteLLM boundary.

Only public upstream prompt text and an in-tree synthetic task reach the trace.
No provider is contacted and no value is a provider token/cache measurement.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.metadata
import json
import os
import platform
import sys
from pathlib import Path
from unittest.mock import patch


def text_messages(messages: list[dict]) -> list[dict]:
    result = []
    for message in messages:
        content = message.get("content")
        if isinstance(content, list):
            content = "".join(block.get("text", "") for block in content)
        result.append({**{k: v for k, v in message.items() if k not in {"content", "cache_control"}}, "content": content})
    return result


def encode(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def marker_count(messages: list[dict]) -> int:
    return sum(
        bool(message.get("cache_control"))
        + (sum(bool(block.get("cache_control")) for block in message["content"])
           if isinstance(message.get("content"), list) else 0)
        for message in messages
    )


def marker_paths(value: object, path: tuple = ()) -> list[tuple]:
    if isinstance(value, dict):
        return ([path] if "cache_control" in value else []) + [
            child for key, item in value.items() if key != "cache_control"
            for child in marker_paths(item, (*path, key))
        ]
    if isinstance(value, list):
        return [child for index, item in enumerate(value) for child in marker_paths(item, (*path, index))]
    return []


def without_markers(value: object) -> object:
    if isinstance(value, dict):
        return {key: without_markers(item) for key, item in value.items() if key != "cache_control"}
    if isinstance(value, list):
        return [without_markers(item) for item in value]
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--variant", required=True, choices=("baseline", "candidate"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    os.environ["MSWEA_GLOBAL_CONFIG_DIR"] = str(args.output.parent / "empty-config")
    os.environ["MSWEA_SILENT_STARTUP"] = "1"
    os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
    sys.path.insert(0, str(args.repo / "src"))
    import httpx
    import litellm
    from minisweagent.run.hello_world import main as run_agent

    requests: list[dict] = []
    wire_requests: list[dict] = []
    commands = ["echo CACHE_PROBE_ALPHA", "echo CACHE_PROBE_BETA", "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"]

    def completion(**kwargs):
        requests.append(copy.deepcopy(kwargs))
        return actual_completion(**kwargs, api_key="benchmark-dummy-not-a-secret",
                                 api_base="http://127.0.0.1:9", max_tokens=64, num_retries=0)

    def transport(_self, url, **kwargs):
        assert url.startswith("http://127.0.0.1:9/")
        wire_requests.append(json.loads(kwargs["data"]))
        command = commands[len(wire_requests) - 1]
        return httpx.Response(200, request=httpx.Request("POST", url), json={
            "id": f"msg_benchmark_{len(wire_requests)}", "type": "message", "role": "assistant",
            "model": "claude-sonnet-4-5-20250929", "stop_reason": "tool_use", "stop_sequence": None,
            "content": [{"type": "tool_use", "id": f"call_{len(wire_requests)}",
                         "name": "bash", "input": {"command": command}}],
            "usage": {"input_tokens": 0, "output_tokens": 0},
        })

    actual_completion = litellm.completion
    with (
        patch("socket.create_connection", side_effect=RuntimeError("Network disabled for offline benchmark")),
        patch("socket.socket.connect", side_effect=RuntimeError("Network disabled for offline benchmark")),
        patch("litellm.completion", side_effect=completion),
        patch("litellm.llms.custom_httpx.http_handler.HTTPHandler.post", new=transport),
        patch("litellm.cost_calculator.completion_cost", return_value=0.001),
    ):
        agent = run_agent(
            task="Inspect the cache boundary with two harmless echo commands, then submit. Do not edit files.",
            model_name="anthropic/claude-sonnet-4-5-20250929",
        )
    assert agent.n_calls == 3
    assert [message["extra"]["actions"][0]["command"] for message in agent.messages
            if message["role"] == "assistant"] == commands
    assert agent.messages[-1]["extra"]["exit_status"] == "Submitted"
    rows = []
    for index, request in enumerate(requests):
        messages = request["messages"]
        texts = text_messages(messages)
        byte_count = sum(len((message["content"] or "").encode("utf-8")) for message in texts)
        count = marker_count(messages)
        assert count == int(args.variant == "candidate")
        wire = wire_requests[index]
        paths = marker_paths(wire)
        expected_path = ("messages", len(wire["messages"]) - 1, "content",
                         len(wire["messages"][-1]["content"]) - 1)
        assert paths == ([expected_path] if count else [])
        rows.append({
            "request": index + 1, "message_count": len(messages), "marker_count": count,
            "message_text_utf8_bytes": byte_count,
            "text_bytes_through_last_explicit_marker": byte_count if count else 0,
            "content_sha256": hashlib.sha256(encode(texts)).hexdigest(),
            "tools_sha256": hashlib.sha256(encode(request["tools"])).hexdigest(),
            "semantic_request_sha256": hashlib.sha256(encode({**request, "messages": texts})).hexdigest(),
            "wire_marker_paths": paths, "wire_marker_count": len(paths),
            "wire_semantic_sha256": hashlib.sha256(encode(without_markers(wire))).hexdigest(),
        })
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({
        "variant": args.variant, "scope": "actual hello_world.main -> DefaultAgent -> LitellmModel.query -> actual LiteLLM Anthropic adapter -> mocked HTTPHandler.post",
        "environment": {"python": platform.python_version(), "platform": platform.system(),
                        "packages": {name: importlib.metadata.version(name)
                                     for name in ("litellm", "pydantic", "pytest", "typer")}},
        "requests": rows, "traces": requests, "wire_traces": wire_requests,
        "result": {"model_calls": 3, "real_provider_calls": 0, "exit_status": "Submitted",
                   "provider_cache_hits": None, "cached_tokens": None, "cost_savings_usd": None,
                   "provider_latency_ms": None, "model_quality_score": None},
        "bookkeeping": "completion_cost is mocked to 0.001 only to let the actual agent loop run; it is never a measurement.",
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
