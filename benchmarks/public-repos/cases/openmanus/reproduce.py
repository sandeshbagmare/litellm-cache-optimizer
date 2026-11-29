"""One-command offline baseline/candidate replay in a new dedicated checkout."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from apply_candidate import apply

REVISION = "3309bf4e416fb1c74b008f3e86494439a31bad53"
URL = "https://github.com/FoundationAgents/OpenManus"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", type=Path, required=True)
    args = parser.parse_args()
    output = args.work_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    repo = output / "repo"
    subprocess.run(["git", "clone", "--depth", "1", URL, str(repo)], check=True)
    actual = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != REVISION:
        subprocess.run(
            ["git", "-C", str(repo), "fetch", "--depth", "1", "origin", REVISION], check=True
        )
        subprocess.run(["git", "-C", str(repo), "checkout", "--detach", REVISION], check=True)
    here = Path(__file__).resolve().parent
    env = os.environ.copy()
    env["OPENMANUS_BENCHMARK_REPO"] = str(repo)
    env["COVERAGE_FILE"] = str(output / ".coverage")
    for stage in ("baseline", "candidate"):
        if stage == "candidate":
            if not apply(repo) or apply(repo):
                raise AssertionError("Candidate change must apply exactly once")
        command = [sys.executable]
        if stage == "candidate":
            command.extend(["-m", "coverage", "run", "--include=*/app/tool/tool_collection.py"])
        command.extend(
            [
                "-m",
                "pytest",
                str(here / "test_case.py"),
                "-q",
                "-p",
                "no:cacheprovider",
                f"--junitxml={output / (stage + '-tests.xml')}",
            ]
        )
        with (output / f"{stage}-tests.log").open("w") as log:
            result = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT)
        if result.returncode != (1 if stage == "baseline" else 0):
            raise RuntimeError(f"Unexpected {stage} test exit; inspect {stage}-tests.log")
        tests = ET.parse(output / f"{stage}-tests.xml").getroot()
        failures = [
            test.attrib["name"]
            for test in tests.iter("testcase")
            if test.find("failure") is not None
        ]
        expected = (
            ["test_tool_prefix_stable_across_mcp_discovery_order"] if (stage == "baseline") else []
        )
        if (
            failures != expected
            or len(list(tests.iter("testcase"))) != 6
            or list(tests.iter("error"))
            or list(tests.iter("skipped"))
        ):
            raise AssertionError(f"Unexpected {stage} test outcomes; inspect JUnit report")
        subprocess.run(
            [sys.executable, str(here / "measure.py"), str(repo), str(output), "--stage", stage],
            env=env,
            check=True,
        )
    subprocess.run(
        [sys.executable, "-m", "coverage", "json", "-o", str(output / "coverage.json")],
        env=env,
        check=True,
    )
    subprocess.run(
        [
            sys.executable,
            str(here / "run_upstream_slice.py"),
            str(repo),
            "--output",
            str(output / "upstream-slice.json"),
        ],
        env=env,
        check=True,
    )
    baseline = json.loads((output / "baseline-raw.json").read_text())
    candidate = json.loads((output / "candidate-raw.json").read_text())
    for before, after in zip(baseline, candidate, strict=True):
        before_payload, after_payload = (
            json.loads(before["sdk_wire_utf8"]),
            json.loads(after["sdk_wire_utf8"]),
        )
        before_tools = before_payload.pop("tools")
        after_tools = after_payload.pop("tools")
        assert before_payload == after_payload, "Non-tool request field changed"
        assert {tool["function"]["name"]: tool for tool in before_tools} == {
            tool["function"]["name"]: tool for tool in after_tools
        }, "Tool schema changed"
    patch = subprocess.check_output(
        ["git", "-C", str(repo), "diff", "--", "app/tool/tool_collection.py"]
    )
    (output / "candidate.patch").write_bytes(patch)
    subprocess.run(["git", "-C", str(repo), "diff", "--check"], check=True)
    print(
        json.dumps(
            {
                "status": "offline_replay_complete",
                "artifact_directory": str(output),
                "provider_calls": 0,
                "provider_cache_improvement": None,
                "answer_quality_change": None,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
