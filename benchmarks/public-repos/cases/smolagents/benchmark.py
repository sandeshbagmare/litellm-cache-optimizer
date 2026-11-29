"""Exercise real smolagents and LiteLLM against a strictly local HTTP fixture.

Measures wire checkpoint coverage and byte stability, never provider cache hits.
Run with the pinned case environment; outputs use only public template content.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import threading
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

# Keep LiteLLM's cost-map initialization local. The HTTP fixture, not a model
# service, supplies all completions and all usage values are explicitly fake.
os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
os.environ["LITELLM_TELEMETRY"] = "False"

from configured_model import build_model  # noqa: E402
from smolagents import CodeAgent  # noqa: E402
from smolagents.models import REMOVE_PARAMETER  # noqa: E402

SHA = "474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2"
TASKS = (
    "Return the exact word amber using final_answer.",
    "Return the exact word cobalt using final_answer.",
    "Return the exact word jade using final_answer.",
)


def json_bytes(value: Any) -> bytes:
    """Define this benchmark's projection, not the provider's tokenizer."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def without_markers(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: without_markers(item) for key, item in value.items() if key != "cache_control"}
    if isinstance(value, list):
        return [without_markers(item) for item in value]
    return value


def prefix(body: dict[str, Any]) -> bytes:
    """Public tools+system projection, in provider-documented prefix order."""
    return json_bytes(
        {"tools": body.get("tools", []), "system": without_markers(body.get("system", []))}
    )


def checkpoint_count(value: Any) -> int:
    if isinstance(value, dict):
        return int("cache_control" in value) + sum(
            checkpoint_count(item) for item in value.values()
        )
    if isinstance(value, list):
        return sum(checkpoint_count(item) for item in value)
    return 0


def _metrics(requests: list[dict[str, Any]]) -> dict[str, Any]:
    prefixes = [prefix(row["body"]) for row in requests]
    marked = [bool(checkpoint_count(row["body"].get("system", []))) for row in requests]
    text_bytes = [
        sum(len(block.get("text", "").encode("utf-8")) for block in row["body"].get("system", []))
        for row in requests
    ]
    return {
        "http_requests": len(requests),
        "checkpoints_per_request": [checkpoint_count(row["body"]) for row in requests],
        "projected_tools_system_prefix_bytes": [len(item) for item in prefixes],
        "projected_prefix_sha256": [hashlib.sha256(item).hexdigest() for item in prefixes],
        "unique_projected_prefixes": len(set(prefixes)),
        "requests_with_explicit_system_checkpoint": sum(marked),
        "explicit_checkpoint_coverage_fraction": sum(marked) / len(requests),
        "marker_covered_system_text_utf8_bytes_per_request": [
            size if mark else 0 for size, mark in zip(text_bytes, marked, strict=True)
        ],
        "provider_cache_hit_rate": None,
        "provider_cached_tokens": None,
        "provider_cache_write_tokens": None,
        "provider_uncached_tokens": None,
        "provider_cost_usd": None,
        "provider_savings_usd": None,
        "provider_latency_ms": None,
        "answer_quality_score": None,
    }


def run_case(output: Path | None = None) -> dict[str, Any]:
    """Run baseline, candidate, and a deliberate stripped-parameter fault."""
    requests: list[dict[str, Any]] = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append({"path": self.path, "body": body})
            text = json.dumps(body.get("messages", []))
            answer = next(word for word in ("amber", "cobalt", "jade") if word in text)
            response = {
                "id": "msg_offline_fixture",
                "type": "message",
                "role": "assistant",
                "model": body["model"],
                "content": [
                    {
                        "type": "text",
                        "text": f'Thought: Return the requested word.\n```python\nfinal_answer("{answer}")\n```',
                    }
                ],
                "stop_reason": "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 1, "output_tokens": 1},
            }
            payload = json_bytes(response)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *_args: Any) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    groups: dict[str, list[dict[str, Any]]] = {}
    answers: dict[str, list[Any]] = {}
    try:
        api_base = f"http://127.0.0.1:{server.server_port}"
        for mode in ("baseline", "candidate", "stripped_parameter_fault"):
            start = len(requests)
            answers[mode] = []
            model = build_model(api_base, cache_system=mode != "baseline")
            if mode == "stripped_parameter_fault":
                model.kwargs["cache_control_injection_points"] = REMOVE_PARAMETER
            for _repetition in range(2):
                for task in TASKS:
                    agent = CodeAgent(tools=[], model=model, max_steps=1, verbosity_level=-1)
                    answers[mode].append(agent.run(task))
            groups[mode] = deepcopy(requests[start:])
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    baseline = groups["baseline"]
    candidate = groups["candidate"]
    stripped = groups["stripped_parameter_fault"]
    semantic_equal = [
        without_markers(left["body"]) == without_markers(right["body"])
        for left, right in zip(baseline, candidate, strict=True)
    ]
    result = {
        "schema_version": 1,
        "case": "smolagents",
        "repo": "https://github.com/huggingface/smolagents",
        "commit": SHA,
        "retrieved_at": "2026-11-29",
        "license": "Apache-2.0",
        "measurement_kind": "offline_real_agent_and_sdk_loopback_http_wire",
        "configuration_only": True,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "smolagents": importlib.metadata.version("smolagents"),
            "litellm": importlib.metadata.version("litellm"),
        },
        "baseline": _metrics(baseline),
        "candidate": _metrics(candidate),
        "fault": _metrics(stripped),
        "invariants": {
            "same_request_count": len(baseline) == len(candidate) == 6,
            "all_body_fields_equal_except_cache_control": all(semantic_equal),
            "all_projected_prefix_bytes_equal": all(
                prefix(left["body"]) == prefix(right["body"])
                for left, right in zip(baseline, candidate, strict=True)
            ),
            "stub_tool_execution_answers_equal": answers["baseline"]
            == answers["candidate"]
            == ["amber", "cobalt", "jade"] * 2,
            "each_candidate_has_one_system_checkpoint": all(
                checkpoint_count(row["body"].get("system", [])) == 1 for row in candidate
            ),
            "candidate_has_no_message_checkpoints": all(
                checkpoint_count(row["body"].get("messages", [])) == 0 for row in candidate
            ),
            "stripped_parameter_fault_detected": all(
                checkpoint_count(row["body"]) == 0 for row in stripped
            ),
            "all_http_paths_are_anthropic_messages": all(
                row["path"].startswith("/v1/messages") for row in requests
            ),
        },
        "raw_usage_provenance": "Synthetic local fixture only: input_tokens=1 and output_tokens=1 are not measurements and are excluded from all provider metrics.",
        "paid_provider_calls": 0,
        "provider_measurement_unavailable_reason": "No external provider account/API key supplied; loopback fixture usage is synthetic and excluded.",
        "quality_status": "unverified: deterministic fixture proves tool lifecycle/invariants only, not model answer quality",
        "limits": [
            "No external provider account or API key was supplied; no provider calls made.",
            "Projected prefix byte counts are benchmark-defined UTF-8 JSON, not provider input bytes/tokens.",
            "No token-minimum eligibility, actual cache hit rate, latency, cost, or answer-quality improvement was measured.",
            "CodeAgent's unmodified native system prompt with its built-in final_answer execution, 3 tasks repeated twice; not the full smolagents suite or all models/routes.",
            "Anthropic-only configuration case; other providers require their own capability check.",
        ],
    }
    if output is not None:
        output.mkdir(parents=True, exist_ok=True)
        (output / "wire.json").write_text(json.dumps(groups, indent=2), encoding="utf-8")
        (output / "results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    import smolagents

    checkout = Path(smolagents.__file__).resolve().parents[2]
    actual = subprocess.check_output(
        ["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != SHA:
        raise SystemExit(
            f"Expected upstream {SHA}, found {actual}; benchmark requires pinned source."
        )
    result = run_case(args.output)
    print(json.dumps(result, indent=2))
    if not all(result["invariants"].values()):
        raise SystemExit("A benchmark invariant failed; inspect results before reporting.")


if __name__ == "__main__":
    main()
