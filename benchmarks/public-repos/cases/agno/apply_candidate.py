"""Apply one supported Agno configuration option using an AST-located call."""

from __future__ import annotations

import argparse
import ast
from pathlib import Path

SOURCE = Path("cookbook/90_models/anthropic/tool_use.py")


def apply(repo: Path) -> bool:
    path = repo / SOURCE
    raw = path.read_bytes()
    source = raw.decode("utf-8")
    calls = [
        node
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "Claude"
    ]
    if len(calls) != 1:
        raise ValueError("Expected one Claude model constructor in the pinned example")
    call = calls[0]
    for keyword in call.keywords:
        if keyword.arg == "request_params":
            if ast.literal_eval(keyword.value) != {"cache_control": {"type": "ephemeral"}}:
                raise ValueError("Existing request_params requires manual review")
            return False
    lines = source.splitlines(keepends=True)
    offset = (
        sum(len(line.encode("utf-8")) for line in lines[: call.end_lineno - 1])
        + call.end_col_offset
        - 1
    )
    insert = b', request_params={"cache_control": {"type": "ephemeral"}}'
    changed = raw[:offset] + insert + raw[offset:]
    ast.parse(changed.decode("utf-8"))
    path.write_bytes(changed)
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    print({"changed": apply(parser.parse_args().repo)})
