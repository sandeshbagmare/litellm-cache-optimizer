"""Execute pinned OpenManus builders with local-only SDK transport interception.

The support-module stubs prevent configuration reads, logging, tool execution,
and AWS initialization. Request formatting, MCP schema conversion, collection
serialization, and the OpenAI SDK serializer execute from the upstream files.
"""

from __future__ import annotations

import ast
import asyncio
import copy
import importlib
import json
import sys
import types
from pathlib import Path
from typing import Any

import httpx
from mcp import ClientSession
from mcp.types import ListToolsResult, Tool
from openai import AsyncOpenAI


class NullLogger:
    def __getattr__(self, _name: str) -> Any:
        return lambda *_args, **_kwargs: None


def load_upstream(repo: Path) -> dict[str, Any]:
    """Load actual upstream files while isolating non-request side effects."""
    package = types.ModuleType("app")
    package.__path__ = [str(repo / "app")]
    sys.modules["app"] = package
    tool_package = types.ModuleType("app.tool")
    tool_package.__path__ = [str(repo / "app" / "tool")]
    sys.modules["app.tool"] = tool_package
    for name in ("app.logger", "app.utils.logger"):
        stub: Any = types.ModuleType(name)
        stub.logger = NullLogger()
        sys.modules[name] = stub
    config: Any = types.ModuleType("app.config")
    config.LLMSettings = object
    config.config = types.SimpleNamespace()
    sys.modules["app.config"] = config
    bedrock: Any = types.ModuleType("app.bedrock")
    bedrock.BedrockClient = object
    sys.modules["app.bedrock"] = bedrock
    return {
        "repo": repo,
        "base": importlib.import_module("app.tool.base"),
        "collection": importlib.import_module("app.tool.tool_collection"),
        "mcp": importlib.import_module("app.tool.mcp"),
        "llm": importlib.import_module("app.llm"),
        "schema": importlib.import_module("app.schema"),
        "prompt": importlib.import_module("app.prompt.manus"),
    }


class FakeSession(ClientSession):
    """The two public tool schemas match upstream test_browser_use_mcp.py."""

    def __init__(self, reverse: bool) -> None:
        self.reverse = reverse

    async def initialize(self) -> Any:
        return types.SimpleNamespace(instructions="")

    async def list_tools(self, *_args: Any, **_kwargs: Any) -> ListToolsResult:
        tools = [
            Tool(
                name="browser_exec",
                description="Execute Browser Use CLI 3.0 code",
                inputSchema={"type": "object"},
            ),
            Tool(
                name="browser_screenshot",
                description="Capture the current page",
                inputSchema={"type": "object"},
            ),
        ]
        return ListToolsResult(tools=list(reversed(tools)) if self.reverse else tools)


async def discovered_tools(upstream: dict[str, Any], reverse: bool) -> Any:
    clients = upstream["mcp"].MCPClients()
    clients.sessions["browser_use"] = FakeSession(reverse)
    await clients._initialize_and_list_tools("browser_use", tool_name_prefix=False)
    return clients


def public_core_tools(upstream: dict[str, Any]) -> list[Any]:
    """Read exact public literal schemas without importing tool executors."""

    # The base is the class loaded from the pinned external source at runtime.
    class SchemaOnlyTool(upstream["base"].BaseTool):  # type: ignore[misc]
        async def execute(self, **_kwargs: Any) -> Any:
            raise AssertionError("Benchmark must never execute a user tool")

    result = []
    for filename, classname in (
        ("python_execute.py", "PythonExecute"),
        ("str_replace_editor.py", "StrReplaceEditor"),
        ("ask_human.py", "AskHuman"),
        ("terminate.py", "Terminate"),
    ):
        module = ast.parse((upstream["repo"] / "app" / "tool" / filename).read_text())
        constants: dict[str, Any] = {}
        for node in module.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                target = node.targets[0]
                if isinstance(target, ast.Name):
                    try:
                        constants[target.id] = ast.literal_eval(node.value)
                    except (ValueError, TypeError):
                        pass
        cls = next(
            node
            for node in module.body
            if isinstance(node, ast.ClassDef) and node.name == classname
        )
        values = {}
        for node in cls.body:
            if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                if node.target.id in {"name", "description", "parameters"}:
                    if node.value is None:
                        raise ValueError("Expected upstream schema literal value")
                    values[node.target.id] = (
                        constants[node.value.id]
                        if isinstance(node.value, ast.Name)
                        else ast.literal_eval(node.value)
                    )
        result.append(SchemaOnlyTool(**values))
    return result


async def capture(upstream: dict[str, Any], reverse: bool, task: str) -> dict[str, Any]:
    """Capture bytes actually produced by OpenAI SDK, without a network socket."""
    requests: list[bytes] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request.content)
        return httpx.Response(
            200,
            json={
                "id": "offline-only",
                "object": "chat.completion",
                "created": 0,
                "model": "offline-request-boundary",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {
                            "role": "assistant",
                            "content": "NOT_AN_ANSWER_QUALITY_EVALUATION",
                        },
                    }
                ],
                "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            },
        )

    discovered = await discovered_tools(upstream, reverse)
    tools = upstream["collection"].ToolCollection(*public_core_tools(upstream), *discovered.tools)
    raw_tools = copy.deepcopy([tool.to_param() for tool in tools.tools])
    parameters = tools.to_params()
    sdk = AsyncOpenAI(
        api_key="offline-public-benchmark-sentinel",
        organization="offline",
        project="offline",
        max_retries=0,
        base_url="https://offline.invalid/v1",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler), trust_env=False),
    )
    llm = object.__new__(upstream["llm"].LLM)
    llm.model = "offline-request-boundary"
    llm.client = sdk
    llm.max_tokens = 16
    llm.temperature = 0
    llm.max_input_tokens = None
    llm.total_input_tokens = 0
    llm.total_completion_tokens = 0
    # Validation bookkeeping is unrelated to request formatting; no token metric
    # is derived from these stubs or the fake provider usage response.
    llm.count_message_tokens = lambda _messages: 1
    llm.count_tokens = lambda _text: 1
    system = upstream["prompt"].SYSTEM_PROMPT.format(directory="/public/example/workspace")
    messages = [{"role": "user", "content": task}]
    original_messages = copy.deepcopy(messages)
    await llm.ask_tool(
        messages=messages,
        system_msgs=[{"role": "system", "content": system}],
        tools=parameters,
        tool_choice="auto",
    )
    await sdk.close()
    if len(requests) != 1:
        raise AssertionError(f"Expected one local SDK boundary call, got {len(requests)}")
    payload = json.loads(requests[0])
    # This framing is an exact local projection of the provider-visible fields.
    # It is not the provider's undocumented internal token/cache serialization.
    prefix = json.dumps(
        {"tools": payload["tools"], "system": payload["messages"][0]},
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode()
    return {
        "wire": requests[0],
        "payload": payload,
        "prefix": prefix,
        "raw_tools": raw_tools,
        "collection": tools,
        "original_messages": original_messages,
        "messages": messages,
        "system": system,
    }


def run_capture(upstream: dict[str, Any], reverse: bool, task: str) -> dict[str, Any]:
    return asyncio.run(capture(upstream, reverse, task))
