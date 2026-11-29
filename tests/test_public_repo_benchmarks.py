"""Keep published repository experiments tied to reviewed, reproducible evidence."""
from __future__ import annotations

import json
import runpy
from pathlib import Path


def test_public_repository_benchmark_evidence_is_complete_and_hash_bound() -> None:
    root = Path(__file__).resolve().parents[1]
    directory = root / "benchmarks/public-repos"
    namespace = runpy.run_path(str(directory / "validate.py"))
    report = directory / "REPORT.md"
    data_path = directory / "results.json"
    if not report.exists() and not data_path.exists():
        return  # Source runs intentionally omit unreviewed optional evidence.
    assert report.is_file() and data_path.is_file()
    data = json.loads(data_path.read_text(encoding="utf-8"))
    assert namespace["validate"](data, root) == []
