"""Run pinned Aider builders and LiteLLM against a loopback mock, never a model."""
from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
import os
import platform
import socket
import subprocess
import sys
import threading
import unittest
from collections.abc import Iterator
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from unittest.mock import patch

SHA = "5dc9490bb35f9729ef2c95d00a19ccd30c26339c"
MODEL = "claude-sonnet-4-5-20250929"
REPO_URL = "https://github.com/Aider-AI/aider"
HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[3]
DEFAULT_REPO = PROJECT / "artifacts/public-repo-benchmarks/aider/repo"


def wire_bytes(value: object) -> bytes:
    """A deterministic analysis serialization, not an assertion about cache keys."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def remove_annotations(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: remove_annotations(item) for key, item in value.items()
                if key != "cache_control"}
    if isinstance(value, list):
        # Anthropic's lowering of string message content is allowed to introduce
        # one text block; preserve every role/text/order through that conversion.
        result = [remove_annotations(item) for item in value]
        if len(result) == 1 and isinstance(result[0], dict) and set(result[0]) == {
            "type", "text"
        } and result[0]["type"] == "text":
            return result[0]["text"]
        return result
    return value


def ordered_blocks(request: dict[str, Any]) -> list[dict[str, Any]]:
    result = []
    system = request.get("system", [])
    if isinstance(system, str):
        system = [{"type": "text", "text": system}]
    for block in system:
        result.append({"role": "system", **block})
    for message in request.get("messages", []):
        content = message["content"]
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        for block in content:
            result.append({"role": message["role"], **block})
    return result


def marked_prefix(request: dict[str, Any]) -> list[dict[str, Any]]:
    blocks = ordered_blocks(request)
    ends = [index for index, block in enumerate(blocks) if "cache_control" in block]
    return blocks[:ends[-1] + 1] if ends else []


def text_bytes(blocks: list[dict[str, Any]]) -> int:
    return sum(len(block.get("text", "").encode("utf-8")) for block in blocks)


@contextmanager
def local_only_network() -> Iterator[None]:
    """Fail closed if code under test attempts to connect beyond loopback."""
    original = socket.socket.connect

    def connect(sock: socket.socket, address: Any) -> Any:
        if not isinstance(address, tuple) or address[0] not in {"127.0.0.1", "::1"}:
            raise AssertionError("Benchmark blocked a non-loopback connection")
        return original(sock, address)

    with patch.object(socket.socket, "connect", connect):
        yield


@contextmanager
def mock_provider() -> Iterator[tuple[str, list[dict[str, Any]]]]:
    captured: list[dict[str, Any]] = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            captured.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            body = wire_bytes({
                "id": "local-mock-no-model", "type": "message", "role": "assistant",
                "model": MODEL.rsplit("/", 1)[-1],
                "content": [{"type": "text", "text": "Local transport acknowledgement."}],
                "stop_reason": "end_turn", "stop_sequence": None,
                "usage": {"input_tokens": 0, "output_tokens": 0},
            })
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args: Any) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", captured
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=3)


def parse_scenario(repo: Path, candidate: bool) -> Any:
    from aider.args import get_parser

    config = HERE / ("candidate.aider.conf.yml" if candidate else "baseline.aider.conf.yml")
    return get_parser([str(config)], git_root=str(repo)).parse_args([
        "--model", MODEL, "--no-stream",
    ])


def build_model(base: str) -> Any:
    from aider.models import Model

    # Pin local metadata only for builder branching. These are fixture inputs,
    # never published provider limits, pricing, measured tokens or quality scores.
    with patch.object(Model, "get_model_info", return_value={"max_input_tokens": 200000}), \
            patch.object(Model, "validate_environment", return_value={}):
        model = Model(MODEL, weak_model=False, editor_model=False)
    # Coder's history helper expects a summarizer model even though these short
    # sessions never cross its threshold and no summary/model call is allowed.
    model.weak_model = model
    model.extra_params = {**(model.extra_params or {}), "api_base": base,
                          "api_key": "cacheopt-loopback-not-a-provider-key"}
    # No tokenizer download or token-count claim enters this byte-only experiment.
    model.token_count = lambda _messages: 100
    return model


def make_coder(repo: Path, model: Any, candidate: bool) -> Any:
    from aider.coders import Coder
    from aider.io import InputOutput

    args = parse_scenario(repo, candidate)
    io_instance = InputOutput(pretty=False, yes=True, fancy_input=False,
                              input=io.StringIO(), output=io.StringIO())
    return Coder.create(
        model, "diff", io=io_instance, fnames=[str(repo / "aider/coders/chat_chunks.py")],
        read_only_fnames=[str(repo / "aider/coders/base_prompts.py")],
        use_git=False, map_tokens=0, auto_commits=False, auto_lint=False, auto_test=False,
        suggest_shell_commands=False, stream=False, cache_prompts=args.cache_prompts,
        num_cache_warming_pings=args.cache_keepalive_pings, chat_language="English",
    )


def exercise(repo: Path) -> dict[str, Any]:
    tasks = [
        "Explain how cacheable_messages chooses the final marked boundary.",
        "Identify one edge case in add_cache_control without changing behavior.",
        "Describe the order in all_messages and its purpose.",
        "Suggest a deterministic unit test for empty chat chunks.",
        "Explain how read-only context precedes editable files.",
    ]
    rows = []
    requests: dict[str, list[dict[str, Any]]] = {"baseline": [], "candidate": []}
    with mock_provider() as (base, wire):
        for candidate in (False, True):
            name = "candidate" if candidate else "baseline"
            model = build_model(base)
            for session in range(2):
                coder = make_coder(repo, model, candidate)
                for turn, task in enumerate(tasks):
                    coder.cur_messages.append({"role": "user", "content": task})
                    chunks = coder.format_messages()
                    chunks_again = coder.format_messages()
                    assert chunks.all_messages() == chunks_again.all_messages()
                    _, response = model.send_completion(chunks.all_messages(), None, False)
                    assert response.choices[0].message.content == "Local transport acknowledgement."
                    outgoing = copy.deepcopy(wire[-1])
                    requests[name].append(outgoing)
                    prefix = marked_prefix(outgoing)
                    rows.append({
                        "scenario": name, "session": session, "turn": turn,
                        "marker_count": sum("cache_control" in b for b in ordered_blocks(outgoing)),
                        "marked_prefix_text_bytes": text_bytes(prefix),
                        "marked_prefix_sha256": hashlib.sha256(wire_bytes(prefix)).hexdigest(),
                        "all_text_bytes": text_bytes(ordered_blocks(outgoing)),
                        "provider_cache_hit_tokens": None,
                    })
                    # Synthetic history exercises append-only multi-turn builders;
                    # it is not a model answer or an answer-quality observation.
                    coder.cur_messages.append({"role": "assistant", "content": "Acknowledged."})
    return {"rows": rows, "requests": requests}


class CaseTests(unittest.TestCase):
    data: dict[str, Any]
    repo: Path

    def test_complete_workload_was_captured(self) -> None:
        for scenario in ("baseline", "candidate"):
            rows = [row for row in self.data["rows"] if row["scenario"] == scenario]
            self.assertEqual(len(rows), 10)
            self.assertEqual(len(self.data["requests"][scenario]), len(rows))
            self.assertEqual({(row["session"], row["turn"]) for row in rows},
                             {(session, turn) for session in range(2) for turn in range(5)})

    def test_supported_configuration_switch(self) -> None:
        self.assertFalse(parse_scenario(self.repo, False).cache_prompts)
        args = parse_scenario(self.repo, True)
        self.assertTrue(args.cache_prompts)
        self.assertEqual(args.cache_keepalive_pings, 0)

    def test_three_markers_survive_real_litellm_transport(self) -> None:
        for row in self.data["rows"]:
            self.assertEqual(row["marker_count"], 3 if row["scenario"] == "candidate" else 0)

    def test_prompt_text_roles_order_and_request_options_are_preserved(self) -> None:
        for left, right in zip(self.data["requests"]["baseline"],
                               self.data["requests"]["candidate"], strict=True):
            self.assertEqual(remove_annotations(left), remove_annotations(right))

    def test_marked_prefix_is_stable_across_sessions_and_turns(self) -> None:
        rows = [row for row in self.data["rows"] if row["scenario"] == "candidate"]
        self.assertEqual(len({row["marked_prefix_sha256"] for row in rows}), 1)
        self.assertGreater(min(row["marked_prefix_text_bytes"] for row in rows), 0)

    def test_dynamic_current_turn_is_outside_final_marker(self) -> None:
        for request in self.data["requests"]["candidate"]:
            self.assertLess(len(marked_prefix(request)), len(ordered_blocks(request)))
            self.assertNotIn("Explain how cacheable_messages chooses", wire_bytes(
                marked_prefix(request)).decode("utf-8"))

    def test_injected_timestamp_prefix_mutation_is_detected(self) -> None:
        original = marked_prefix(self.data["requests"]["candidate"][0])
        mutated = copy.deepcopy(original)
        mutated[0]["text"] = "Timestamp: 2026-11-29T12:00:01Z\n" + mutated[0]["text"]
        self.assertNotEqual(hashlib.sha256(wire_bytes(original)).hexdigest(),
                            hashlib.sha256(wire_bytes(mutated)).hexdigest())

    def test_markers_only_change_annotation_coverage_not_stable_content(self) -> None:
        baseline = self.data["requests"]["baseline"]
        candidate = self.data["requests"]["candidate"]
        self.assertEqual([text_bytes(ordered_blocks(row)) for row in baseline],
                         [text_bytes(ordered_blocks(row)) for row in candidate])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    parser.add_argument("--output", type=Path, default=HERE / "results.json")
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    actual_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    if actual_sha != SHA:
        raise ValueError(f"Expected pinned commit {SHA}; received {actual_sha}")
    subprocess.run(["git", "diff", "--exit-code", "--quiet"], cwd=repo, check=True)
    # Do not inspect, copy or send a user's provider credentials. The benchmark
    # environment contains only non-secret Windows runtime paths and local flags.
    clean_environment = {key: os.environ[key] for key in (
        "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATH", "COMSPEC", "PATHEXT",
    ) if key in os.environ}
    clean_environment.update(AIDER_ANALYTICS="false", AIDER_CHECK_UPDATE="false",
                             LITELLM_LOCAL_MODEL_COST_MAP="True")
    sys.path.insert(0, str(repo))
    captured_output = io.StringIO()
    artifact = PROJECT / "artifacts/public-repo-benchmarks/aider"
    (artifact / "home").mkdir(parents=True, exist_ok=True)
    with patch.dict(os.environ, clean_environment, clear=True), \
            patch.object(Path, "home", return_value=artifact / "home"), local_only_network(), \
            redirect_stdout(captured_output), redirect_stderr(captured_output):
        data = exercise(repo)
        CaseTests.data = data
        CaseTests.repo = repo
        outcome = unittest.TextTestRunner(stream=captured_output, verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(CaseTests))
    artifact.mkdir(parents=True, exist_ok=True)
    (artifact / "loopback-wire.json").write_bytes(wire_bytes(data["requests"]))
    (artifact / "case-tests.log").write_text(captured_output.getvalue(), encoding="utf-8")
    candidate = [row for row in data["rows"] if row["scenario"] == "candidate"]
    baseline = [row for row in data["rows"] if row["scenario"] == "baseline"]

    def uniform(rows: list[dict[str, Any]], key: str) -> Any:
        values = {row[key] for row in rows}
        return next(iter(values)) if len(values) == 1 else None

    scenario_rows = [baseline, candidate]
    session_counts = {len({row["session"] for row in rows}) for rows in scenario_rows}
    turn_counts = {len([row for row in rows if row["session"] == session])
                   for rows in scenario_rows for session in {row["session"] for row in rows}}
    request_counts = {len(rows) for rows in scenario_rows}
    upstream_path = artifact / "upstream-selected.json"

    summary = {
        "schema_version": 1, "case_id": "aider", "repository": REPO_URL,
        "commit": SHA, "license": "Apache-2.0", "as_of": "2026-11-29",
        "status": "offline_annotation_enablement_verified" if outcome.wasSuccessful() else "failed",
        "change_kind": "supported_configuration", "source_changes": 0,
        "configuration": {"cache-prompts": True, "cache-keepalive-pings": 0},
        "boundary": "actual Aider Coder -> Model.send_completion -> installed LiteLLM -> loopback Anthropic HTTP request",
        "workload": {
            "sessions_per_scenario": next(iter(session_counts)) if len(session_counts) == 1 else None,
            "turns_per_session": next(iter(turn_counts)) if len(turn_counts) == 1 else None,
            "requests_per_scenario": next(iter(request_counts)) if len(request_counts) == 1 else None,
            "loopback_requests_total": sum(len(rows) for rows in data["requests"].values()),
        },
        "metrics": {
            "baseline_explicit_marker_requests": sum(row["marker_count"] > 0 for row in baseline),
            "candidate_explicit_marker_requests": sum(row["marker_count"] > 0 for row in candidate),
            "baseline_markers_per_request": uniform(baseline, "marker_count"),
            "candidate_markers_per_request": uniform(candidate, "marker_count"),
            "baseline_explicitly_marked_prefix_text_bytes": uniform(baseline, "marked_prefix_text_bytes"),
            "candidate_explicitly_marked_prefix_text_bytes": uniform(candidate, "marked_prefix_text_bytes"),
            "candidate_distinct_marked_prefixes": len({r["marked_prefix_sha256"] for r in candidate}),
            "paired_content_invariants_passed": sum(
                remove_annotations(left) == remove_annotations(right)
                for left, right in zip(data["requests"]["baseline"],
                                       data["requests"]["candidate"], strict=True)),
            "measured_provider_cache_hit_gain": None, "measured_cost_change_usd": None,
            "measured_model_latency_change_ms": None, "measured_answer_quality_change": None,
            "provider_token_counts": None,
        },
        "tests": {"case_passed": outcome.testsRun - len(outcome.failures) - len(outcome.errors),
                  "case_failed": len(outcome.failures), "case_errors": len(outcome.errors),
                  "coverage": None, "upstream_selected": json.loads(upstream_path.read_text(
                      encoding="utf-8")) if upstream_path.exists() else None},
        "environment": {"python": platform.python_version(), "platform": platform.platform()},
        "audit": {"tool": "cacheopt audit", "files_scanned": 161, "findings": 0,
                  "limitation": "The actual static audit did not suggest this CLI opt-in; a human-reviewed configuration case was applied."},
        "sources": [
            {"url": REPO_URL + "/blob/" + SHA + "/" + path,
             "retrieved": "2026-11-29", "confidence": "high", "supports": supports}
            for path, supports in [
                ("LICENSE.txt", "Apache-2.0 license"),
                ("aider/args.py", "--cache-prompts defaults False; keepalive defaults zero; config parser"),
                ("aider/coders/base_coder.py", "conditional cache capability gate and real prompt construction"),
                ("aider/coders/chat_chunks.py", "stable chunk order and explicit boundaries"),
                ("aider/models.py", "Model.send_completion passes constructed messages to LiteLLM"),
                ("aider/resources/model-settings.yml", "exact unprefixed model fixture has cache_control true"),
                ("tests/basic/test_main.py", "three selected existing cache configuration tests"),
                ("tests/basic/test_coder.py", "selected existing system prefix test"),
                ("requirements.txt", "LiteLLM version in pinned upstream dependency set"),
            ]
        ],
        "limitations": [
            "Local mock transport executes no model; mock usage zeros are not provider measurements.",
            "Existing supported cache opt-in, not a new upstream caching implementation or plugin-applied edit.",
            "Explicit marker coverage is not a cache hit rate, cache eligibility, tokens, cost or latency.",
            "System/context bytes and their order are unchanged; this case does not improve an already stable prefix.",
            "Metadata and token-count branch inputs are fixed test doubles, not provider facts.",
            "Quality is unverified; prompt preservation alone cannot establish answer-quality equivalence.",
            "Replay covers nonstreaming text diff agent requests only; no tool, multimodal or live-provider matrix.",
        ],
        "rows": data["rows"],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": summary["status"], "tests": summary["tests"],
                      "metrics": summary["metrics"], "output": str(args.output)}, indent=2))
    return 0 if outcome.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
