"""Adversarial tests of the public evidence gate; no upstream dependencies."""
from __future__ import annotations

import copy
import hashlib
import json
import runpy
from pathlib import Path

MODULE = runpy.run_path(str(Path(__file__).with_name("validate.py")))


def record(root: Path) -> dict:
    evidence = root / "evidence.json"
    evidence.write_text(json.dumps({"baseline": 0, "candidate": 1}), encoding="utf-8")
    digest = hashlib.sha256(evidence.read_bytes()).hexdigest()
    review = root / "review.md"
    review.write_text("Independent scoped offline review", encoding="utf-8")
    review_digest = hashlib.sha256(review.read_bytes()).hexdigest()
    row = {
        "commit": "a" * 40, "license": "MIT", "sources": ["https://github.com/example"],
        "automatic_cli_application": False,
        "source_result_path": "evidence.json",
        "metrics": [{"name": "marker-covered text", "unit": "UTF-8 bytes",
                     "method": "exact final request text blocks", "baseline": 0, "candidate": 1,
                     "source_paths": {"baseline": ["baseline"], "candidate": ["candidate"]}}],
        "unmeasured": dict.fromkeys(MODULE["UNMEASURED"]),
        "final_test_runs": [{"role": "independent", "command": "pytest selected_test.py",
                             "scope": "request boundary", "passed": 1, "failed": 0,
                             "errors": 0, "skipped": 0}],
        "independent_review": {"offline_checks_passed": True},
        "public_evidence": [{"path": "evidence.json", "sha256": digest},
                            {"path": "review.md", "sha256": review_digest}],
    }
    return {"external_provider_calls": 0,
            "cases": [dict(copy.deepcopy(row), id=name) for name in sorted(MODULE["CASE_IDS"])]}


def test_valid_offline_record(tmp_path: Path) -> None:
    assert MODULE["validate"](record(tmp_path), tmp_path) == []


def test_invented_provider_metric_rejected(tmp_path: Path) -> None:
    data = record(tmp_path)
    data["cases"][0]["unmeasured"]["cache_hit_rate"] = 1.0
    assert any("must be null" in error for error in MODULE["validate"](data, tmp_path))


def test_changed_evidence_rejected(tmp_path: Path) -> None:
    data = record(tmp_path)
    (tmp_path / "evidence.json").write_text("changed", encoding="utf-8")
    assert any("digest changed" in error for error in MODULE["validate"](data, tmp_path))


def test_missing_independent_execution_rejected(tmp_path: Path) -> None:
    data = record(tmp_path)
    data["cases"][0]["final_test_runs"][0]["role"] = "implementer"
    assert any("independently executed" in error for error in MODULE["validate"](data, tmp_path))


def test_failed_final_checks_rejected(tmp_path: Path) -> None:
    data = record(tmp_path)
    data["cases"][0]["final_test_runs"][0]["failed"] = 1
    assert any("final accepted checks" in error for error in MODULE["validate"](data, tmp_path))


def test_nonfinite_measure_rejected(tmp_path: Path) -> None:
    data = record(tmp_path)
    data["cases"][0]["metrics"][0]["candidate"] = float("nan")
    assert any("finite" in error for error in MODULE["validate"](data, tmp_path))


def test_invented_offline_measure_rejected(tmp_path: Path) -> None:
    data = record(tmp_path)
    data["cases"][0]["metrics"][0]["candidate"] = 20
    assert any("differs from source" in error for error in MODULE["validate"](data, tmp_path))


def test_broken_source_pointer_rejected(tmp_path: Path) -> None:
    data = record(tmp_path)
    data["cases"][0]["metrics"][0]["source_paths"]["candidate"] = ["missing"]
    assert any("does not resolve" in error for error in MODULE["validate"](data, tmp_path))


def test_duplicate_evidence_path_rejected(tmp_path: Path) -> None:
    data = record(tmp_path)
    data["cases"][0]["public_evidence"] *= 0
    assert any("review digests required" in error for error in MODULE["validate"](data, tmp_path))
