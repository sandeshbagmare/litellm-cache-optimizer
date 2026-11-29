"""Validate published offline benchmark evidence without cloning upstream code."""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

CASE_IDS = {"smolagents", "aider", "openmanus", "agno", "mini-swe-agent"}
UNMEASURED = {
    "cache_hit_rate", "cached_tokens", "cache_write_tokens", "cost_change_usd",
    "latency_change_ms", "model_answer_quality_change",
}


def validate(data: dict[str, Any], root: Path) -> list[str]:
    """Reject unsourced records, missing reviews, or invented provider measures."""
    errors: list[str] = []
    cases = data.get("cases", [])
    if not isinstance(cases, list):
        return ["cases must be a list"]
    if len(cases) != 5 or {row.get("id") for row in cases} != CASE_IDS:
        errors.append("exactly five distinct selected repository cases are required")
    if data.get("external_provider_calls") != 0:
        errors.append("this offline benchmark must record zero external provider calls")
    for case in cases:
        name = case.get("id", "unknown")
        source: Any = None
        source_path = (root / case.get("source_result_path", "")).resolve()
        if not source_path.is_relative_to(root.resolve()) or not source_path.is_file():
            errors.append(f"{name}: local source result required")
        else:
            try:
                source = json.loads(source_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                errors.append(f"{name}: source result must be readable JSON")
        if not re.fullmatch(r"[0-9a-f]{40}", str(case.get("commit", ""))):
            errors.append(f"{name}: immutable upstream commit missing")
        if not case.get("license") or not case.get("sources"):
            errors.append(f"{name}: license and primary sources required")
        if case.get("automatic_cli_application") is not False:
            errors.append(f"{name}: manual/configuration workflow must be explicit")
        metrics = case.get("metrics", [])
        if not metrics:
            errors.append(f"{name}: before/after request measurements required")
        for metric in metrics:
            if not metric.get("name") or not metric.get("unit") or not metric.get("method"):
                errors.append(f"{name}: metric name, unit and method required")
            for arm in ("baseline", "candidate"):
                value = metric.get(arm)
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    errors.append(f"{name}: {arm} metric must be numeric")
                elif not math.isfinite(value) or value < 0:
                    errors.append(f"{name}: {arm} metric must be finite and nonnegative")
                pointer = metric.get("source_paths", {}).get(arm)
                if not isinstance(pointer, list) or not pointer:
                    errors.append(f"{name}: {arm} source path required")
                elif source is not None:
                    try:
                        observed = source
                        for key in pointer:
                            observed = observed[key]
                    except (KeyError, IndexError, TypeError):
                        errors.append(f"{name}: {arm} source path does not resolve")
                    else:
                        if isinstance(observed, bool) or observed != value:
                            errors.append(f"{name}: {arm} metric differs from source result")
        measures = case.get("unmeasured", {})
        if set(measures) != UNMEASURED or any(value is not None for value in measures.values()):
            errors.append(f"{name}: unavailable provider and answer-quality measures must be null")
        tests = case.get("final_test_runs", [])
        if not tests or not any(row.get("role") == "independent" for row in tests):
            errors.append(f"{name}: independently executed final checks required")
        for run in tests:
            if not run.get("command") or not run.get("scope"):
                errors.append(f"{name}: test command and scope required")
            for field in ("passed", "failed", "errors", "skipped"):
                value = run.get(field)
                if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                    errors.append(f"{name}: test count {field} must be a nonnegative integer")
            if run.get("failed") != 0 or run.get("errors") != 0:
                errors.append(f"{name}: final accepted checks must pass; history belongs separately")
        if not case.get("independent_review", {}).get("offline_checks_passed"):
            errors.append(f"{name}: independent offline review missing")
        for artifact in case.get("public_evidence", []):
            relative = artifact.get("path", "")
            path = (root / relative).resolve()
            if not path.is_relative_to(root.resolve()) or not path.is_file():
                errors.append(f"{name}: public evidence file missing: {relative}")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != artifact.get("sha256"):
                errors.append(f"{name}: public evidence digest changed: {relative}")
        if len({row.get("path") for row in case.get("public_evidence", [])}) < 2:
            errors.append(f"{name}: case result and independent review digests required")
    return errors


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    data = json.loads(Path(__file__).with_name("results.json").read_text(encoding="utf-8"))
    errors = validate(data, root)
    print(json.dumps({"passed": not errors, "selected_repositories": len(data["cases"]),
                      "external_provider_calls": data["external_provider_calls"],
                      "errors": errors}, indent=2))
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
