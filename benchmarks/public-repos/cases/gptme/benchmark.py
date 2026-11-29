"""Exercise pinned gptme's real prompt assembler and mocked SDK send boundary.

No provider calls are made. Bytes are UTF-8 text bytes, not provider tokens.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.metadata
import json
import os
import platform
import socket
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


def strip_cache(value: object) -> object:
    if isinstance(value, dict):
        return {key: strip_cache(item) for key, item in value.items() if key != "cache_control"}
    if isinstance(value, list):
        return [strip_cache(item) for item in value]
    return value


def text_to_markers(request: dict) -> tuple[bytes, list[int]]:
    text = b""
    markers = []
    for message in request["messages"]:
        for part in message.get("content", []):
            if part.get("type") == "text":
                text += part["text"].encode("utf-8")
            if part.get("cache_control"):
                markers.append(len(text))
    return text, markers


def run(repo: Path, output: Path, phase: str) -> dict:
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo,
                                     text=True).strip()
    assert commit == "ced41609fd486dae83e0659ef0ce8c7490015dad", "Re-audit changed upstream source"
    with tempfile.TemporaryDirectory(prefix="cacheopt-gptme-") as directory:
        work = Path(directory)
        # Keep host config, account credentials and model traffic outside this run.
        safe_env = {name: value for name, value in os.environ.items()
                    if name.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP"}}
        safe_env.update(HOME=str(work), USERPROFILE=str(work),
                        XDG_CONFIG_HOME=str(work / "config"),
                        APPDATA=str(work / "appdata"), LOCALAPPDATA=str(work / "local"))
        with patch.dict(os.environ, safe_env, clear=True), patch.object(
            socket.socket, "connect", side_effect=AssertionError("Network is forbidden in replay")
        ):
            sys.path.insert(0, str(repo))
            from gptme.config import Config, UserConfig, set_config
            from gptme.llm import llm_openai
            from gptme.llm.models import ModelMeta
            from gptme.logmanager.manager import prepare_messages
            from gptme.message import Message
            from gptme.prompts import SYSTEM_PROMPT_CACHE_BOUNDARY, get_prompt
            from gptme.tools.save import tool_save

            set_config(Config(user=UserConfig()))
            workspace = work / "workspace"
            workspace.mkdir()
            # Real, pinned project instructions, not cache-threshold padding.
            (workspace / "AGENTS.md").write_bytes((repo / "AGENTS.md").read_bytes())
            (workspace / "gptme.toml").write_text(
                '[prompt]\nfiles = ["AGENTS.md"]\n', encoding="utf-8"
            )
            model = "openrouter/anthropic/claude-sonnet-4"
            meta = ModelMeta(provider="openrouter", model="anthropic/claude-sonnet-4",
                             context=200000, supports_vision=True, default_tool_format="tool")
            sends: list[dict] = []

            def capture(**kwargs: object) -> object:
                sends.append(copy.deepcopy(kwargs))
                response = SimpleNamespace(
                    choices=[SimpleNamespace(
                        message=SimpleNamespace(content="mock-response", tool_calls=None),
                        finish_reason="stop")], usage=None, model=meta.model,
                )
                return SimpleNamespace(parse=lambda: response, headers={})

            client = Mock()
            client.chat.completions.with_raw_response.create.side_effect = capture
            raw_inputs: list[list[Message]] = []
            original_cwd = Path.cwd()
            os.chdir(workspace)
            try:
                with patch("gptme.llm.models.get_model", return_value=meta), patch(
                    "gptme.llm.models.get_default_model", return_value=meta
                ), patch(
                    "gptme.prompts.templates.get_model", return_value=meta
                ), patch.object(llm_openai, "get_client", return_value=client), patch.object(
                    llm_openai, "_record_usage", return_value=None
                ), patch.object(llm_openai, "_should_use_responses_api", return_value=False):
                    for day in range(1, 21):
                        # Actual time renderer, controlled date; no prompt rewording.
                        date = datetime(2026, 11, day, 12, 0, tzinfo=UTC)
                        with patch("gptme.prompts.templates.clock.now", return_value=date):
                            messages = get_prompt(
                                [tool_save], tool_format="tool", prompt="full",
                                interactive=False, workspace=workspace,
                                context_mode="selective", context_include=["files"],
                                include_user_context=False, model=model,
                            )
                        messages += [Message("user", "Inspect the project instructions and identify its test command.")]
                        messages = prepare_messages(messages, workspace, limit=False)
                        raw_inputs.append(copy.deepcopy(messages))
                        llm_openai.chat(messages, model, [tool_save], max_tokens=16,
                                        temperature=0)
            finally:
                os.chdir(original_cwd)

            assert len(sends) == 20
            assert all("## Testing" in request["messages"][0]["content"][0]["text"]
                       for request in sends), "Project instructions were not embedded before capture"
            assert all(request["messages"][0]["content"][-1].get("cache_control")
                       for request in sends), "Merged static prefix lacks a marker"
            texts_and_markers = [text_to_markers(request) for request in sends]
            reference_text, reference_markers = texts_and_markers[0]
            common_lengths = []
            reusable_marked_bytes = []
            for text, _ in texts_and_markers[1:]:
                common = next((i for i, (a, b) in enumerate(zip(reference_text, text, strict=False))
                               if a != b), min(len(reference_text), len(text)))
                common_lengths.append(common)
                reusable_marked_bytes.append(max((m for m in reference_markers if m <= common),
                                                default=0))
            boundary_inputs = [
                next(i for i, message in enumerate(messages)
                     if message.content == SYSTEM_PROMPT_CACHE_BOUNDARY)
                for messages in raw_inputs
            ]
            assert boundary_inputs == [1] * 20, "Static messages were not merged at the real lifecycle stage"
            # Public outputs contain metrics/hashes only, not host paths or prompts.
            sanitized = [strip_cache(request) for request in sends]
            for request in sanitized:
                for message in request["messages"]:
                    for part in message.get("content", []):
                        if "text" in part:
                            part["text"] = part["text"].replace(str(work), "<ISOLATED-HOME>")
            digest = hashlib.sha256(json.dumps(sanitized, sort_keys=True).encode()).hexdigest()
            result = {
                "schema_version": 1, "repository": "gptme/gptme", "phase": phase,
                "commit": commit,
                "provider_calls": 0, "requests_captured": len(sends),
                "boundary": "actual llm_openai.chat -> SDK with_raw_response.create mock",
                "workload": "20 separate session dates, actual get_prompt + prepare_messages, pinned AGENTS.md, native save tool, same task",
                "measured_metrics": {
                    "unit": "UTF-8 text bytes, message texts concatenated in emitted order",
                    "request_text_bytes": len(reference_text),
                    "static_boundary_message_index": boundary_inputs[0],
                    "explicit_markers_per_request": len(reference_markers),
                    "min_common_text_prefix_bytes": min(common_lengths),
                    "min_reusable_explicit_boundary_bytes": min(reusable_marked_bytes),
                    "max_reusable_explicit_boundary_bytes": max(reusable_marked_bytes),
                    "content_without_cache_metadata_sha256": digest,
                },
                "provider_cache_hit_rate": None, "provider_cached_tokens": None,
                "cost_savings_usd": None, "provider_latency_change_ms": None,
                "model_quality_change": None,
                "runtime": {"python": platform.python_version(), "platform": sys.platform,
                            "openai": importlib.metadata.version("openai")},
                "limitations": [
                    "Gateway/provider lowering beyond SDK boundary was not exercised.",
                    "Marker coverage is not a measurement of cache reads, savings, or quality.",
                    "Date variation is a controlled session fixture; no agent tools were executed.",
                    "Byte accounting omits provider serialization, role tokens and tool-schema token costs.",
                ],
            }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--phase", choices=("baseline", "control"), required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.repo.resolve(), args.output.resolve(), args.phase), indent=2))
