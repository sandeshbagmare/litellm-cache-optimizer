"""Run the pinned upstream fork payload tests and capture a no-op control.

Only loopback socket connections are permitted. Provider calls use upstream
httpx.MockTransport fixtures with their explicit test credentials.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import socket
import subprocess
import sys
import warnings
from pathlib import Path


def encoded(value: object) -> bytes:
    """Serialize the observed component, not a provider's internal token stream."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    expected = "d4841f3eac26eeff83b33068653601f292196ab1"
    observed = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    if observed != expected:
        raise ValueError(f"Expected upstream {expected}; found {observed}")
    if subprocess.check_output(["git", "diff", "--name-only"], cwd=repo, text=True).strip():
        raise ValueError("This negative control requires unchanged upstream source")
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    os.environ["OTEL_SDK_DISABLED"] = "true"
    output = args.output.resolve()
    os.chdir(repo / "libs" / "deepagents")
    sys.path.insert(0, str(Path.cwd()))
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    denied: list[str] = []

    def guarded_connect(sock: socket.socket, address: object) -> None:
        if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1", "localhost"}:
            return original_connect(sock, address)
        denied.append("non-loopback socket connection")
        raise RuntimeError("Offline control denied a non-loopback network connection")

    def guarded_connect_ex(sock: socket.socket, address: object) -> int:
        if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1", "localhost"}:
            return original_connect_ex(sock, address)
        denied.append("non-loopback socket connection")
        raise RuntimeError("Offline control denied a non-loopback network connection")

    socket.socket.connect = guarded_connect
    socket.socket.connect_ex = guarded_connect_ex
    import pytest
    output.mkdir(parents=True, exist_ok=True)
    test_code = pytest.main([
        "tests/unit_tests/middleware/test_fork_payload.py", "-q", "-o", "addopts=",
        "-o", "pythonpath=.", f"--junitxml={output / 'upstream-fork-tests.xml'}",
    ])
    from deepagents.graph import create_deep_agent
    from langchain_core.messages import HumanMessage
    from tests.unit_tests.middleware.skill_tools_support import call, stub_anthropic, stub_openai

    records: list[dict[str, object]] = []
    for provider in ("anthropic", "openai"):
        with pytest.MonkeyPatch.context() as patch, warnings.catch_warnings():
            warnings.simplefilter("ignore", category=DeprecationWarning)
            turns = [[call("task", "call_1", description="CONTROL_TASK", subagent_type="worker")], "worker done", "parent done"]
            model, stub = stub_anthropic(patch, turns) if provider == "anthropic" else stub_openai(turns)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                agent = create_deep_agent(
                    model=model, system_prompt="CONTROL_BASE",
                    subagents=[{"name": "worker", "description": "Continues with context.", "mode": "fork"}],
                )
                agent.invoke({"messages": [HumanMessage(content="CONTROL_REQUEST")]}, {"recursion_limit": 25})
            parent, fork = stub.bodies[:2]
            components = {
                "tools": (parent["tools"], fork["tools"]),
                "system" if provider == "anthropic" else "input_prefix": (
                    parent["system"] if provider == "anthropic" else parent["input"],
                    fork["system"] if provider == "anthropic" else fork["input"][:-1],
                ),
            }
            checks = {}
            for name, (before, after) in components.items():
                assert before == after, f"{provider} {name} changed across parent/fork"
                data = encoded(before)
                checks[name] = {"equal": True, "utf8_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            records.append({"provider_adapter": provider, "captured_requests": len(stub.requests), "components": checks})
            (output / f"{provider}-requests.json").write_text(json.dumps(stub.bodies, indent=2), encoding="utf-8")
    result = {
        "schema_version": 1, "status": "already_optimized_control", "repo_sha": observed,
        "candidate_changes": 0, "wire_observations": records,
        "upstream_test_exit_code": test_code, "denied_external_connect_attempts": len(denied),
        "model_api_calls": 0, "cache_hit_rate": None, "cached_tokens": None,
        "cost_change_usd": None, "latency_change_ms": None, "quality_change": None,
        "environment": {"python": sys.version.split()[0], **{
            package: importlib.metadata.version(package) for package in
            ("deepagents", "langchain", "langchain-core", "langchain-anthropic", "langchain-openai", "langgraph", "anthropic", "httpx", "pytest")
        }},
        "method": "Real upstream agent graph and provider adapters; scripted upstream HTTP responses. Serialized component bytes are not provider tokens or cache hits.",
    }
    (output / "control-result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return int(test_code != 0 or bool(denied))


if __name__ == "__main__":
    raise SystemExit(main())
