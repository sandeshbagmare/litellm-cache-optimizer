"""Reproduce this pinned-source offline benchmark in an isolated interpreter."""
from __future__ import annotations

import argparse
import os
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--python", type=Path, required=True)
    parser.add_argument("--variant", choices=("baseline", "candidate"), required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    repo = args.repo.resolve()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    project = Path(__file__).resolve().parents[4]
    environment = {name: os.environ[name] for name in (
        "PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "COMSPEC", "PATHEXT",
        "PROCESSOR_ARCHITECTURE", "PROCESSOR_IDENTIFIER", "NUMBER_OF_PROCESSORS",
    ) if name in os.environ}
    environment.update({
        "MSWEA_GLOBAL_CONFIG_DIR": str(output / "empty-config"),
        "MSWEA_SILENT_STARTUP": "1", "LITELLM_LOCAL_MODEL_COST_MAP": "True",
        "MSWEA_MODEL_RETRY_STOP_AFTER_ATTEMPT": "1",
        "TIKTOKEN_CACHE_DIR": str(output / "public-tokenizer-cache"),
        "CUSTOM_TIKTOKEN_CACHE_DIR": str(output / "public-tokenizer-cache"),
        "ANTHROPIC_API_KEY": "benchmark-dummy-not-a-secret",
        "OPENAI_API_KEY": "benchmark-dummy-not-a-secret",
        "ANTHROPIC_API_BASE": "http://127.0.0.1:9",
        "OPENAI_API_BASE": "http://127.0.0.1:9",
        "PYTHONPATH": str(repo / "src"), "PYTHONIOENCODING": "utf-8",
    })
    # Download only public tokenizer assets before the model-request network lock.
    tokenizer = subprocess.run([str(args.python.resolve()), "-c",
                               "import tiktoken; tiktoken.get_encoding('cl100k_base'); tiktoken.get_encoding('o200k_base')"],
                              cwd=repo, env=environment, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=120)
    (output / "tokenizer-setup.log").write_text(tokenizer.stdout + tokenizer.stderr, encoding="utf-8")
    if tokenizer.returncode:
        raise SystemExit("Public tokenizer setup failed; see tokenizer-setup.log")
    (output / f"{args.variant}.json").unlink(missing_ok=True)
    tasks = [
        ("guard", ["-m", "pytest", "tests/run/test_hello_world_cache_boundary.py", "-q", "-p", "no:cacheprovider",
                   "--junitxml", str(output / f"{args.variant}-guard.xml")]),
        ("probe", [str(Path(__file__).with_name("probe.py")), "--repo", str(repo), "--variant", args.variant,
                   "--output", str(output / f"{args.variant}.json")]),
    ]
    if args.variant == "candidate":
        tasks.append(("upstream", ["-m", "pytest", "tests/models/test_cache_control.py",
                                   "tests/models/test_anthropic_model_integration.py", "tests/models/test_litellm_model.py",
                                   "tests/run/test_hello_world_cache_boundary.py", "-q", "-p", "no:cacheprovider",
                                   "--cov", "minisweagent.run.hello_world", "--cov", "minisweagent.models.utils.cache_control",
                                   "--cov-report", "json:" + str(output / "candidate-coverage.json"),
                                   "--junitxml", str(output / "candidate-upstream.xml")]))
    failures = []
    for name, command in tasks:
        result = subprocess.run([str(args.python.resolve()), *command], cwd=repo, env=environment,
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        (output / f"{args.variant}-{name}.log").write_text(result.stdout + result.stderr, encoding="utf-8")
        print(f"{args.variant} {name}: exit {result.returncode}")
        if name == "guard" and args.variant == "baseline":
            cases = ET.parse(output / "baseline-guard.xml").findall(".//testcase")
            failed = [case for case in cases if case.find("failure") is not None]
            assert result.returncode == 1 and len(cases) == 3 and len(failed) == 2
            anthropic = next(case for case in failed if "anthropic" in case.attrib["name"])
            assert "assert 0 == 1" in (anthropic.find("failure").text or "")
            assert any("tool_cache_marker" in case.attrib["name"] for case in failed)
            assert not any(case.find("error") is not None for case in cases)
        if result.returncode and not (name == "guard" and args.variant == "baseline"):
            failures.append(name)
    if args.variant == "baseline":
        environment["PYTHONPATH"] = str(project / "src")
        result = subprocess.run([str(args.python.resolve()), "-m", "cacheopt", "audit", str(repo),
                                 "--output", str(output / "cacheopt-audit.json")], cwd=project,
                                env=environment, capture_output=True, text=True, encoding="utf-8", errors="replace")
        (output / "cacheopt-audit.log").write_text(result.stdout + result.stderr, encoding="utf-8")
        print(f"cacheopt baseline audit: exit {result.returncode}")
        if result.returncode:
            failures.append("audit")
    if failures:
        raise SystemExit("Failed stages: " + ", ".join(failures))


if __name__ == "__main__":
    main()
