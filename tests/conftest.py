"""Per-run deterministic test evidence; no provider metrics fabricated."""

import json
import subprocess
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

_COUNTS = {"passed": 0, "failed": 0, "skipped": 0, "errors": 0}
_RUN = uuid.uuid4().hex
_ROOT = Path(__file__).resolve().parents[1]


def pytest_configure(config: pytest.Config) -> None:
    (_ROOT / ".test-tmp").mkdir(exist_ok=True)
    if config.option.basetemp is None:
        config.option.basetemp = str(_ROOT / ".test-tmp" / _RUN)


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    if report.when == "call":
        _COUNTS[report.outcome] += 1
    elif report.failed:
        _COUNTS["errors"] += 1
    elif report.skipped:
        _COUNTS["skipped"] += 1


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=_ROOT, capture_output=True, text=True)
    directory = _ROOT / "artifacts" / "test-runs"
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "run_id": _RUN,
        "created_at": datetime.now(UTC).isoformat(),
        "commit": result.stdout.strip() or None,
        "exit_status": int(exitstatus),
        "counts": _COUNTS,
        "coverage": None,
        "cache_hit_rate": None,
        "cached_tokens": None,
        "estimated_cost": None,
        "quality_score": None,
        "evidence_kind": "deterministic tests; provider metrics unavailable unless separately benchmarked",
    }
    (directory / (_RUN + ".json")).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("\ncacheopt test evidence:", json.dumps(_COUNTS), "provider metrics=unavailable")
