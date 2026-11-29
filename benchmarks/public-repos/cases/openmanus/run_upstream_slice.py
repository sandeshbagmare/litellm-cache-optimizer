"""Execute two unmodified upstream MCP tests with import-side-effect isolation.

The complete upstream file imports the full agent/browser/sandbox stack. This
explicitly limited slice executes original test/class AST nodes, not rewrites.
"""

from __future__ import annotations

import argparse
import ast
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

from harness import load_upstream
from mcp import ClientSession
from mcp.types import ImageContent, ListToolsResult, TextContent, Tool


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    upstream = load_upstream(args.repo)
    source = args.repo / "tests" / "tools" / "test_browser_use_mcp.py"
    names = {
        "FakeSession",
        "test_mcp_preserves_server_instructions_and_native_tool_names",
        "test_mcp_forwards_text_and_screenshot_content",
    }
    original = ast.parse(source.read_text())
    nodes = [
        node
        for node in original.body
        if isinstance(node, (ast.ClassDef, ast.AsyncFunctionDef)) and node.name in names
    ]
    if len(nodes) != 3:
        raise ValueError("Pinned upstream tests changed")
    for node in nodes:
        if isinstance(node, ast.AsyncFunctionDef):
            node.decorator_list = []
    namespace = {
        "ClientSession": ClientSession,
        "SimpleNamespace": SimpleNamespace,
        "ListToolsResult": ListToolsResult,
        "Tool": Tool,
        "ImageContent": ImageContent,
        "TextContent": TextContent,
        "MCPClients": upstream["mcp"].MCPClients,
        "MCPClientTool": upstream["mcp"].MCPClientTool,
    }
    body: list[ast.stmt] = list(nodes)
    exec(compile(ast.Module(body=body, type_ignores=[]), str(source), "exec"), namespace)
    results = []
    for name in sorted(names - {"FakeSession"}):
        asyncio.run(namespace[name]())
        results.append({"test": name, "passed": True})
    report = {
        "scope": "two original upstream test bodies; isolated support imports",
        "passed": 2,
        "failed": 0,
        "tests": results,
    }
    args.output.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
