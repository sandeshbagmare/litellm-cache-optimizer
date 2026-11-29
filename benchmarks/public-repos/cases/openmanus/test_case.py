"""Focused request-boundary regressions, not model-quality evaluations."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any

import pytest
from harness import discovered_tools, load_upstream, run_capture


@pytest.fixture(scope="module")
def upstream() -> dict[str, Any]:
    return load_upstream(Path(os.environ["OPENMANUS_BENCHMARK_REPO"]))


def test_tool_prefix_stable_across_mcp_discovery_order(upstream: dict[str, Any]) -> None:
    first = run_capture(upstream, False, "Inspect the public example")
    second = run_capture(upstream, True, "Inspect the public example")
    assert first["prefix"] == second["prefix"]


def test_every_tool_schema_is_preserved(upstream: dict[str, Any]) -> None:
    for reverse in (False, True):
        result = run_capture(upstream, reverse, "Inspect the public example")
        before = {tool["function"]["name"]: tool for tool in result["raw_tools"]}
        after = {tool["function"]["name"]: tool for tool in result["payload"]["tools"]}
        assert before == after


def test_messages_and_system_text_are_exact(upstream: dict[str, Any]) -> None:
    result = run_capture(upstream, True, "Inspect the public example")
    assert result["messages"] == result["original_messages"]
    assert result["payload"]["messages"] == [
        {"role": "system", "content": result["system"]},
        *result["original_messages"],
    ]


def test_execution_collection_and_dispatch_order_unchanged(upstream: dict[str, Any]) -> None:
    clients = asyncio.run(discovered_tools(upstream, True))
    old_tools, old_map = clients.tools, dict(clients.tool_map)
    clients.to_params()
    assert clients.tools is old_tools
    assert clients.tool_map == old_map
    assert [tool.name for tool in clients] == ["browser_screenshot", "browser_exec"]
    for name, tool in old_map.items():
        assert clients.get_tool(name) is tool


def test_repeated_serialization_is_identical_and_nonmutating(upstream: dict[str, Any]) -> None:
    clients = asyncio.run(discovered_tools(upstream, False))
    first = clients.to_params()
    assert clients.to_params() == first
    first[0]["function"]["description"] = "caller-local mutation"
    assert clients.to_params()[0]["function"]["description"] != "caller-local mutation"


def test_empty_collection(upstream: dict[str, Any]) -> None:
    assert upstream["collection"].ToolCollection().to_params() == []
