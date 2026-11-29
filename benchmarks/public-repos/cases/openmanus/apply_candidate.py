"""Make one AST-targeted, idempotent upstream-clone change."""

from __future__ import annotations

import argparse
import ast
from pathlib import Path


def apply(repo: Path) -> bool:
    path = repo / "app" / "tool" / "tool_collection.py"
    original = path.read_bytes()
    text = original.decode("utf-8")
    module = ast.parse(text)
    cls = next(
        node
        for node in module.body
        if isinstance(node, ast.ClassDef) and node.name == "ToolCollection"
    )
    method = next(
        node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == "to_params"
    )
    statement = next(node for node in method.body if isinstance(node, ast.Return))
    replacement = (
        "return [tool.to_param() for tool in sorted(self.tools, key=lambda tool: tool.name)]"
    )
    current = ast.get_source_segment(text, statement)
    if current == replacement:
        return False
    if current != "return [tool.to_param() for tool in self.tools]":
        raise ValueError("Pinned target changed; inspect before applying")
    if statement.end_lineno is None or statement.end_col_offset is None:
        raise ValueError("Parser did not return exact source span")
    lines = original.splitlines(keepends=True)
    start = sum(map(len, lines[: statement.lineno - 1])) + statement.col_offset
    end = sum(map(len, lines[: statement.end_lineno - 1])) + statement.end_col_offset
    candidate = original[:start] + replacement.encode() + original[end:]
    ast.parse(candidate)
    path.write_bytes(candidate)
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    print({"changed": apply(parser.parse_args().repo)})
