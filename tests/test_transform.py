"""Accepted edits must be bounded, reversible and independently guarded."""

from __future__ import annotations

import importlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest


def _transform() -> Any:
    assert importlib.util.find_spec("cacheopt.transform") is not None, "transform not implemented"
    return importlib.import_module("cacheopt.transform")


def _project(root: Path, source: bytes | None = None, framework: str = "pytest") -> Path:
    root.mkdir(exist_ok=True)
    (root / "tests").mkdir(exist_ok=True)
    if framework == "pytest":
        (root / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n", encoding="utf-8")
        test = "def test_existing():\n    assert 1 + 1 == 2\n"
    elif framework == "unittest":
        test = "import unittest\nclass Existing(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n"
    else:
        test = "# No identifiable test framework\n"
    (root / "tests" / "test_existing.py").write_text(test, encoding="utf-8")
    path = root / "app.py"
    path.write_bytes(
        source
        or (
            b"import json\nfrom litellm import completion\n"
            b"messages = [{'role': 'system', 'content': json.dumps({'z': 1, 'a': 2})}]\n"
            b"completion(model='unknown', messages=messages)\n"
        )
    )
    return path


def _audit(root: Path) -> dict[str, Any]:
    from cacheopt.scanner import audit

    return audit(root)


def _plan(report: dict[str, Any], *choices: str) -> dict[str, Any]:
    proposals = [row for row in report["findings"] if row.get("proposal")]
    assert len(proposals) >= len(choices), "fixture needs a real scanner proposal"
    return {
        "schema_version": 1,
        "audit_id": report["audit_id"],
        "decisions": [
            {"id": finding["id"], "decision": choice}
            for finding, choice in zip(proposals, choices, strict=False)
        ],
    }


def test_accepted_change_has_executable_existing_framework_guard_and_exact_rollback(
    tmp_path: Path,
) -> None:
    transform = _transform()
    path = _project(tmp_path)
    before = path.read_bytes()
    report = _audit(tmp_path)
    result = transform.apply(report, _plan(report, "accept"), tmp_path)
    assert result["status"] == "applied"
    assert path.read_bytes() == before.replace(
        b"{'z': 1, 'a': 2})", b"{'z': 1, 'a': 2}, sort_keys=True)"
    )
    assert result["cache_delta"] is None and result["quality_delta"] is None
    assert result["verification_status"] == "unverified"
    guards = list((tmp_path / "tests").glob("test_cacheopt_*.py"))
    assert len(guards) == 1
    checked = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", str(guards[0])],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert checked.returncode == 0, checked.stdout + checked.stderr
    path.write_bytes(before)
    broken = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", str(guards[0])],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert broken.returncode != 0, "guard must detect removal of the actual accepted change"
    path.write_bytes(before.replace(b"{'z': 1, 'a': 2})", b"{'z': 1, 'a': 2}, sort_keys=True)"))
    restored = transform.rollback(Path(result["journal_path"]), tmp_path)
    assert restored["status"] == "rolled_back"
    assert path.read_bytes() == before
    assert not guards[0].exists()


@pytest.mark.parametrize("choice", ["reject", "question"])
def test_unaccepted_decisions_create_no_files(tmp_path: Path, choice: str) -> None:
    transform = _transform()
    path = _project(tmp_path)
    before = path.read_bytes()
    report = _audit(tmp_path)
    assert transform.apply(report, _plan(report, choice), tmp_path)["status"] == "no_changes"
    assert path.read_bytes() == before
    assert not (tmp_path / ".cacheopt").exists()


def test_only_accepted_subset_changes(tmp_path: Path) -> None:
    transform = _transform()
    path = _project(
        tmp_path,
        (
            b"import json\nfrom litellm import completion\n"
            b"messages = [{'role': 'system', 'content': json.dumps({'z': 1, 'a': 2})},\n"
            b"{'role': 'user', 'content': json.dumps({'z': 3, 'a': 4})},\n"
            b"{'role': 'user', 'content': json.dumps({'z': 5, 'a': 6})}]\n"
            b"completion(model='unknown', messages=messages)\n"
        ),
    )
    report = _audit(tmp_path)
    transform.apply(report, _plan(report, "accept", "reject", "question"), tmp_path)
    assert path.read_bytes().count(b"sort_keys=True") == 1
    assert b"json.dumps({'z': 3, 'a': 4})" in path.read_bytes()
    assert b"json.dumps({'z': 5, 'a': 6})" in path.read_bytes()


@pytest.mark.parametrize("damage", ["duplicate", "unknown", "audit", "decision", "replacement"])
def test_malicious_decisions_fail_before_any_write(tmp_path: Path, damage: str) -> None:
    transform = _transform()
    path = _project(tmp_path)
    before = path.read_bytes()
    report = _audit(tmp_path)
    plan = _plan(report, "accept")
    if damage == "duplicate":
        plan["decisions"].append(plan["decisions"][0].copy())
    elif damage == "unknown":
        plan["decisions"][0]["id"] = "finding-not-known"
    elif damage == "audit":
        plan["audit_id"] = "audit-stale"
    elif damage == "decision":
        plan["decisions"][0]["decision"] = "execute"
    else:
        plan["decisions"][0]["replacement"] = "MALICIOUS_SOURCE"
    with pytest.raises(ValueError):
        transform.apply(report, plan, tmp_path)
    assert path.read_bytes() == before
    assert not (tmp_path / ".cacheopt").exists()


def test_source_drift_blocks_entire_plan(tmp_path: Path) -> None:
    transform = _transform()
    path = _project(tmp_path)
    report = _audit(tmp_path)
    changed = path.read_bytes() + b"# subsequent work\n"
    path.write_bytes(changed)
    with pytest.raises(ValueError):
        transform.apply(report, _plan(report, "accept"), tmp_path)
    assert path.read_bytes() == changed


def test_forged_report_replacement_is_refused(tmp_path: Path) -> None:
    transform = _transform()
    path = _project(tmp_path)
    before = path.read_bytes()
    report = _audit(tmp_path)
    next(row for row in report["findings"] if row.get("proposal"))["proposal"]["replacement"] = (
        "bad"
    )
    with pytest.raises(ValueError):
        transform.apply(report, _plan(report, "accept"), tmp_path)
    assert path.read_bytes() == before


def test_bom_crlf_unicode_and_trailing_comma_preserve_untouched_bytes(tmp_path: Path) -> None:
    transform = _transform()
    original = (
        "\ufeffimport json\r\nfrom litellm import completion\r\n"
        "label = 'é'; messages = [{'role':'system', 'content': json.dumps({'z':'猫','a':1},)}]\r\n"
        "completion(model='unknown', messages=messages)\r\n"
    ).encode()
    path = _project(tmp_path, original)
    report = _audit(tmp_path)
    result = transform.apply(report, _plan(report, "accept"), tmp_path)
    assert path.read_bytes() == original.replace(b"1},)", b"1}, sort_keys=True,)")
    transform.rollback(Path(result["journal_path"]), tmp_path)
    assert path.read_bytes() == original


def test_no_framework_blocks_edit_even_when_report_claims_pytest(tmp_path: Path) -> None:
    transform = _transform()
    path = _project(tmp_path, framework="none")
    before = path.read_bytes()
    report = _audit(tmp_path)
    report["test_conventions"]["frameworks"] = ["pytest"]
    assert transform.apply(report, _plan(report, "accept"), tmp_path)["status"] == "blocked"
    assert path.read_bytes() == before
    assert not (tmp_path / ".cacheopt").exists()


def test_unittest_convention_produces_running_guard(tmp_path: Path) -> None:
    transform = _transform()
    _project(tmp_path, framework="unittest")
    report = _audit(tmp_path)
    result = transform.apply(report, _plan(report, "accept"), tmp_path)
    assert result["status"] == "applied"
    checked = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert checked.returncode == 0, checked.stdout + checked.stderr
    assert "Ran 2 tests" in checked.stderr


def test_journal_and_guard_contain_no_source_canary(tmp_path: Path) -> None:
    transform = _transform()
    path = _project(tmp_path)
    path.write_bytes(path.read_bytes().replace(b"'z': 1", b"'z': 'PRIVATE_PROMPT_CANARY'"))
    report = _audit(tmp_path)
    result = transform.apply(report, _plan(report, "accept"), tmp_path)
    artifacts = [Path(result["journal_path"]), *tmp_path.rglob("test_cacheopt_*.py")]
    assert all(b"PRIVATE_PROMPT_CANARY" not in file.read_bytes() for file in artifacts)
    assert "PRIVATE_PROMPT_CANARY" not in json.dumps(result)


def test_rollback_refuses_post_edit_changes_without_touching_guard(tmp_path: Path) -> None:
    transform = _transform()
    path = _project(tmp_path)
    report = _audit(tmp_path)
    result = transform.apply(report, _plan(report, "accept"), tmp_path)
    changed = path.read_bytes() + b"# user work\n"
    path.write_bytes(changed)
    with pytest.raises(ValueError):
        transform.rollback(Path(result["journal_path"]), tmp_path)
    assert path.read_bytes() == changed
    assert len(list(tmp_path.rglob("test_cacheopt_*.py"))) == 1


def test_journal_outside_root_and_traversal_are_refused(tmp_path: Path) -> None:
    transform = _transform()
    _project(tmp_path)
    report = _audit(tmp_path)
    result = transform.apply(report, _plan(report, "accept"), tmp_path)
    journal = Path(result["journal_path"])
    saved = json.loads(journal.read_text(encoding="utf-8"))
    saved["files"][0]["path"] = "../outside.py"
    journal.write_text(json.dumps(saved), encoding="utf-8")
    with pytest.raises(ValueError):
        transform.rollback(journal, tmp_path)
    with pytest.raises(ValueError):
        transform.rollback(journal, tmp_path / "tests")


def test_partial_apply_failure_restores_already_written_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    transform = _transform()
    path = _project(tmp_path)
    second = tmp_path / "other.py"
    second.write_bytes(path.read_bytes())
    before = {file: file.read_bytes() for file in (path, second)}
    report = _audit(tmp_path)
    replace = os.replace
    failed = False

    def fail_second(source: Any, destination: Any) -> None:
        nonlocal failed
        if Path(destination) == second and not failed:
            failed = True
            raise OSError("PRIVATE_ERROR_CANARY")
        replace(source, destination)

    monkeypatch.setattr(os, "replace", fail_second)
    result = transform.apply(report, _plan(report, "accept", "accept"), tmp_path)
    assert result["status"] == "apply_failed"
    assert all(file.read_bytes() == data for file, data in before.items())
    assert "PRIVATE_ERROR_CANARY" not in json.dumps(result)
    assert Path(result["journal_path"]).exists()


def test_audit_identity_must_match_fresh_scan(tmp_path: Path) -> None:
    transform = _transform()
    path = _project(tmp_path)
    before = path.read_bytes()
    report = _audit(tmp_path)
    report["audit_id"] = "audit-forged"
    with pytest.raises(ValueError):
        transform.apply(report, _plan(report, "accept"), tmp_path)
    assert path.read_bytes() == before


@pytest.mark.parametrize("argument", ["({'z': 1, 'a': 2})", "(({'z': 1, 'a': 2}))"])
def test_parenthesized_arguments_remain_valid(tmp_path: Path, argument: str) -> None:
    transform = _transform()
    path = _project(tmp_path)
    path.write_bytes(path.read_bytes().replace(b"{'z': 1, 'a': 2}", argument.encode()))
    report = _audit(tmp_path)
    result = transform.apply(report, _plan(report, "accept"), tmp_path)
    assert result["status"] == "applied"
    compile(path.read_bytes(), str(path), "exec")
    assert b"sort_keys=True" in path.read_bytes()


@pytest.mark.parametrize("change", ["non_utf8", "comment", "invalid_scope"])
def test_unsupported_source_is_refused_without_writes(tmp_path: Path, change: str) -> None:
    transform = _transform()
    path = _project(tmp_path)
    source = path.read_bytes()
    if change == "non_utf8":
        source = b"# coding: latin-1\nlabel = '\xe9'\n" + source
    elif change == "comment":
        source = source.replace(b"json.dumps({", b"json.dumps(  # preserve this comment\n{")
    else:
        source += b"return\n"
    path.write_bytes(source)
    report = _audit(tmp_path)
    with pytest.raises(ValueError):
        transform.apply(report, _plan(report, "accept"), tmp_path)
    assert path.read_bytes() == source
    assert not (tmp_path / ".cacheopt").exists()


def test_multiple_accepted_calls_on_same_line_restore_exactly(tmp_path: Path) -> None:
    transform = _transform()
    source = (
        b"import json\nfrom litellm import completion\n"
        b"messages = [{'role':'user','content':json.dumps({'z':1,'a':2})}, "
        b"{'role':'user','content':json.dumps({'z':3,'a':4})}]\n"
        b"completion(model='unknown', messages=messages)\n"
    )
    path = _project(tmp_path, source)
    report = _audit(tmp_path)
    result = transform.apply(report, _plan(report, "accept", "accept"), tmp_path)
    assert path.read_bytes().count(b"sort_keys=True") == 2
    assert transform.rollback(Path(result["journal_path"]), tmp_path)["status"] == "rolled_back"
    assert path.read_bytes() == source


def test_stale_apply_never_duplicates_an_insert(tmp_path: Path) -> None:
    transform = _transform()
    path = _project(tmp_path)
    report = _audit(tmp_path)
    plan = _plan(report, "accept")
    transform.apply(report, plan, tmp_path)
    after = path.read_bytes()
    with pytest.raises(ValueError):
        transform.apply(report, plan, tmp_path)
    assert path.read_bytes() == after


def test_rollback_refuses_tampered_guard_before_restoring_source(tmp_path: Path) -> None:
    transform = _transform()
    path = _project(tmp_path)
    report = _audit(tmp_path)
    result = transform.apply(report, _plan(report, "accept"), tmp_path)
    after = path.read_bytes()
    journal_path = Path(result["journal_path"])
    journal = json.loads(journal_path.read_text(encoding="utf-8"))
    guard = next(row for row in journal["files"] if row["kind"] == "guard")
    other = tmp_path / "test_cacheopt_important.py"
    other.write_bytes(b"# user work, never generated by cacheopt\n")
    import hashlib

    guard["path"] = other.name
    guard["after_sha256"] = hashlib.sha256(other.read_bytes()).hexdigest()
    journal_path.write_text(json.dumps(journal), encoding="utf-8")
    with pytest.raises(ValueError):
        transform.rollback(journal_path, tmp_path)
    assert other.exists()
    assert path.read_bytes() == after


def test_acl_failure_never_installs_source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    transform = _transform()
    path = _project(tmp_path)
    before = path.read_bytes()
    report = _audit(tmp_path)

    def fail_acl(descriptor: bytes | None, target: Path) -> None:
        raise OSError("PRIVATE_ACL_FAILURE")

    monkeypatch.setattr(transform, "_copy_acl", fail_acl)
    result = transform.apply(report, _plan(report, "accept"), tmp_path)
    assert result["status"] == "apply_failed"
    assert path.read_bytes() == before
    assert not list(tmp_path.glob(".cacheopt-*"))
    assert "PRIVATE_ACL_FAILURE" not in json.dumps(result)


@pytest.mark.parametrize(
    "source",
    [
        b"label = ', sort_keys=True'\n",
        b"def other(value, sort_keys=False): return value\nother({}, sort_keys=True)\n",
    ],
)
def test_forged_inverse_needs_original_eligible_json_call(tmp_path: Path, source: bytes) -> None:
    import hashlib

    transform = _transform()
    path = _project(tmp_path)
    path.write_bytes(source)
    original = source.replace(b", sort_keys=True", b"")
    token = "0" * 32
    journal = tmp_path / ".cacheopt" / "journals" / f"{token}.json"
    journal.parent.mkdir(parents=True)
    journal.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "operation": "json_sort_keys",
                "root": str(tmp_path),
                "audit_id": "forged",
                "status": "applied",
                "files": [
                    {
                        "path": "app.py",
                        "kind": "source",
                        "offsets": [source.index(b", sort_keys=True")],
                        "before_sha256": hashlib.sha256(original).hexdigest(),
                        "after_sha256": hashlib.sha256(source).hexdigest(),
                    },
                    {
                        "path": f"tests/test_cacheopt_{token}.py",
                        "kind": "guard",
                        "offsets": [],
                        "before_sha256": None,
                        "after_sha256": "0" * 64,
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        transform.rollback(journal, tmp_path)
    assert path.read_bytes() == source


@pytest.mark.parametrize("decision", [[], {}, 1, True, None])
def test_malformed_decision_types_are_rejected(tmp_path: Path, decision: object) -> None:
    transform = _transform()
    path = _project(tmp_path)
    before = path.read_bytes()
    report = _audit(tmp_path)
    plan = _plan(report, "accept")
    plan["decisions"][0]["decision"] = decision
    with pytest.raises(ValueError):
        transform.apply(report, plan, tmp_path)
    assert path.read_bytes() == before


def test_restoration_failure_is_visible_and_later_rollback_recovers(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    transform = _transform()
    path = _project(tmp_path)
    before = path.read_bytes()
    other = tmp_path / "other.py"
    other.write_bytes(before)
    report = _audit(tmp_path)
    original_install = transform._install

    def fail_after_first(root: Path, relative: str, data: bytes, expected: str | None) -> None:
        if relative == "other.py" or (relative == "app.py" and data == before):
            raise OSError("PRIVATE_FAILED_RESTORE")
        original_install(root, relative, data, expected)

    monkeypatch.setattr(transform, "_install", fail_after_first)
    result = transform.apply(report, _plan(report, "accept", "accept"), tmp_path)
    assert result["status"] == "apply_failed"
    assert {row["path"]: row["status"] for row in result["restoration"]}["app.py"] == "failed"
    assert b"sort_keys=True" in path.read_bytes()
    assert other.read_bytes() == before
    monkeypatch.setattr(transform, "_install", original_install)
    assert transform.rollback(Path(result["journal_path"]), tmp_path)["status"] == "rolled_back"
    assert path.read_bytes() == before


@pytest.mark.skipif(os.name != "nt", reason="Windows source DACL preservation")
def test_explicit_windows_source_dacl_survives_apply_and_rollback(tmp_path: Path) -> None:
    import ctypes

    transform = _transform()
    path = _project(tmp_path)
    api = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    convert = api.ConvertStringSecurityDescriptorToSecurityDescriptorW
    convert.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_ulong,
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_ulong),
    ]
    convert.restype = ctypes.c_int
    descriptor = ctypes.c_void_p()
    assert convert("D:P(A;;FA;;;OW)(A;;FA;;;SY)", 1, ctypes.byref(descriptor), None)
    setter = api.SetFileSecurityW
    setter.argtypes = [ctypes.c_wchar_p, ctypes.c_ulong, ctypes.c_void_p]
    setter.restype = ctypes.c_int
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    try:
        assert setter(str(path), 4 | 0x80000000, descriptor)
    finally:
        kernel.LocalFree(descriptor)
    security = transform._acl(path)
    report = _audit(tmp_path)
    result = transform.apply(report, _plan(report, "accept"), tmp_path)
    assert result["status"] == "applied"
    assert transform._acl(path) == security
    assert transform.rollback(Path(result["journal_path"]), tmp_path)["status"] == "rolled_back"
    assert transform._acl(path) == security


@pytest.mark.skipif(os.name != "nt", reason="Windows junction target containment")
def test_journal_cannot_restore_through_a_windows_junction(tmp_path: Path) -> None:
    transform = _transform()
    root = tmp_path / "root"
    root.mkdir()
    path = _project(root)
    report = _audit(root)
    result = transform.apply(report, _plan(report, "accept"), root)
    outside = tmp_path / "outside"
    outside.mkdir()
    private = outside / "app.py"
    private.write_bytes(path.read_bytes())
    link = root / "linked"
    created = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(outside)],
        capture_output=True,
        text=True,
        check=False,
    )
    if created.returncode:
        pytest.skip("Windows junction creation unavailable")
    try:
        journal_path = Path(result["journal_path"])
        journal = json.loads(journal_path.read_text(encoding="utf-8"))
        journal["files"][0]["path"] = "linked/app.py"
        journal_path.write_text(json.dumps(journal), encoding="utf-8")
        before = private.read_bytes()
        with pytest.raises(ValueError):
            transform.rollback(journal_path, root)
        assert private.read_bytes() == before
    finally:
        link.rmdir()


def test_rollback_ignores_rejected_comment_sensitive_sibling(tmp_path: Path) -> None:
    transform = _transform()
    source = (
        b"import json\nfrom litellm import completion\n"
        b"messages = [{'role':'user','content':json.dumps({'z':1,'a':2})},\n"
        b"{'role':'user','content':json.dumps(  # manual review\n{'z':3,'a':4})}]\n"
        b"completion(model='unknown', messages=messages)\n"
    )
    path = _project(tmp_path, source)
    report = _audit(tmp_path)
    result = transform.apply(report, _plan(report, "accept", "reject"), tmp_path)
    assert result["status"] == "applied"
    assert transform.rollback(Path(result["journal_path"]), tmp_path)["status"] == "rolled_back"
    assert path.read_bytes() == source


def test_candidate_size_limit_is_checked_before_installation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    transform = _transform()
    path = _project(tmp_path)
    original = path.read_bytes()
    report = _audit(tmp_path)
    monkeypatch.setattr(transform, "_LIMIT", len(original) + 1)
    with pytest.raises(ValueError):
        transform.apply(report, _plan(report, "accept"), tmp_path)
    assert path.read_bytes() == original
    assert not (tmp_path / ".cacheopt").exists()
