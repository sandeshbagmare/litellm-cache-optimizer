"""Accepted-only fixed insertions, source-free journals and verified rollback.

Trusted local workspace only: path/hash rechecks do not defeat hostile concurrent
filesystem mutation. Journals retain paths and equality-revealing source hashes,
but never source backups, prompt literals or arbitrary replacement strings.
"""

from __future__ import annotations

import ast
import ctypes
import io
import os
import stat
import tempfile
import tokenize
import uuid
from pathlib import Path
from typing import Any, cast

from .common import digest, read_json, safe_path, utc_now, write_json
from .scanner import audit as scan
from .scanner import proposals_for_source

_INSERT = b", sort_keys=True"
_LIMIT = 2_000_000
_LIMITATIONS = [
    "Syntax/structural guards only; model quality and provider cache gain are unmeasured.",
    "Per-file atomic replacement; a multi-file apply is not a transaction.",
    "Trusted local workspace: hostile concurrent path changes are unsupported.",
    "Source-free journals retain paths/hashes; Windows source ACLs and POSIX modes are preserved.",
    "POSIX ACLs/ownership, extended attributes and alternate streams are not preserved or verified.",
    "Journals/hashes do not authenticate a reviewer; local workspace access remains trusted.",
]


def _result(status: str, **extra: Any) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "status": status,
        "verification_status": "unverified",
        "cache_delta": None,
        "quality_delta": None,
        "coverage_or_null": None,
        "limitations": list(_LIMITATIONS),
        **extra,
    }


def _path(root: Path, relative: str, *, exists: bool = True) -> Path:
    if (
        not relative
        or "\\" in relative
        or ":" in relative
        or any(part in {"", ".", ".."} for part in relative.split("/"))
    ):
        raise ValueError("Expected a canonical repository-relative path.")
    target = safe_path(root, relative)
    for part in (root, *target.relative_to(root).parents, target):
        check = part if part.is_absolute() else root / part
        if check.exists() and getattr(check.lstat(), "st_file_attributes", 0) & 0x400:
            raise ValueError("Reparse paths are not editable targets.")
    if exists and (not target.is_file() or not stat.S_ISREG(target.stat().st_mode)):
        raise ValueError("Expected a regular repository file.")
    return target


def _source(path: Path) -> bytes:
    if path.stat().st_size > _LIMIT:
        raise ValueError("Source exceeds the supported transformation size.")
    return path.read_bytes()


def _parse(data: bytes) -> tuple[ast.Module, bytes, int]:
    try:
        encoding, _ = tokenize.detect_encoding(io.BytesIO(data).readline)
        if encoding not in {"utf-8", "utf-8-sig"}:
            raise ValueError("Only UTF-8 Python source is supported.")
        bom = 3 if data.startswith(b"\xef\xbb\xbf") else 0
        body = data[bom:]
        text = body.decode("utf-8")
        tree = ast.parse(text)
        compile(tree, "<reviewed-source>", "exec")
        return tree, body, bom
    except (
        SyntaxError,
        UnicodeError,
        RecursionError,
        ValueError,
        LookupError,
        MemoryError,
    ) as error:
        raise ValueError("Unsupported encoding or invalid Python source.") from error


def _offset(body: bytes, line: int, column: int) -> int:
    return sum(len(row) for row in body.splitlines(keepends=True)[: line - 1]) + column


def _insertion(data: bytes, proposal: dict[str, Any]) -> int:
    if set(proposal) != {"operation", "line", "column"}:
        raise ValueError("Unsupported transformation descriptor.")
    if (
        proposal["operation"] != "json_sort_keys"
        or type(proposal["line"]) is not int
        or type(proposal["column"]) is not int
    ):
        raise ValueError("Unsupported transformation descriptor.")
    tree, body, bom = _parse(data)
    calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and (node.lineno, node.col_offset) == (proposal["line"], proposal["column"])
    ]
    if len(calls) != 1:
        raise ValueError("Transformation target is not a unique call.")
    call = calls[0]
    if (
        len(call.args) != 1
        or isinstance(call.args[0], ast.Starred)
        or any(key.arg in {None, "sort_keys"} for key in call.keywords)
    ):
        raise ValueError("Unpacked or existing keyword arguments are not supported.")
    start = _offset(body, call.lineno, call.col_offset)
    end = _offset(body, call.end_lineno or 0, call.end_col_offset or 0)
    tokens = []
    for token in tokenize.tokenize(io.BytesIO(data).readline):
        token_offset = _offset(
            body, token.start[0], len(token.line[: token.start[1]].encode("utf-8"))
        )
        if token.type == tokenize.COMMENT:
            if start <= token_offset < end:
                raise ValueError("Comment-sensitive calls require manual review.")
        if start <= token_offset < end and token.type not in {
            tokenize.ENCODING,
            tokenize.NEWLINE,
            tokenize.NL,
            tokenize.INDENT,
            tokenize.DEDENT,
            tokenize.ENDMARKER,
        }:
            tokens.append((token, token_offset))
    if len(tokens) < 3 or tokens[-1][0].string != ")":
        raise ValueError("Unresolved call punctuation.")
    last, offset = tokens[-2]
    return bom + offset + (0 if last.string == "," else len(last.string.encode("utf-8")))


def _acl(path: Path) -> bytes | None:
    if os.name != "nt":
        return None
    api = cast(Any, ctypes).WinDLL("advapi32", use_last_error=True)
    get = api.GetFileSecurityW
    get.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_ulong,
        ctypes.c_void_p,
        ctypes.c_ulong,
        ctypes.POINTER(ctypes.c_ulong),
    ]
    get.restype = ctypes.c_int
    needed = ctypes.c_ulong()
    get(str(path), 7, None, 0, ctypes.byref(needed))
    if not needed.value:
        raise OSError("Source security descriptor is unavailable.")
    buffer = ctypes.create_string_buffer(needed.value)
    if not get(str(path), 7, buffer, needed.value, ctypes.byref(needed)):
        raise OSError("Source security descriptor is unavailable.")
    return buffer.raw


def _copy_acl(descriptor: bytes | None, path: Path) -> None:
    if descriptor is None:
        return
    api = cast(Any, ctypes).WinDLL("advapi32", use_last_error=True)
    buffer = ctypes.create_string_buffer(descriptor)
    control = ctypes.c_ushort()
    revision = ctypes.c_ulong()
    api.GetSecurityDescriptorControl.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_ushort),
        ctypes.POINTER(ctypes.c_ulong),
    ]
    if not api.GetSecurityDescriptorControl(buffer, ctypes.byref(control), ctypes.byref(revision)):
        raise OSError("Source security descriptor control is unavailable.")
    setter = api.SetFileSecurityW
    setter.argtypes = [ctypes.c_wchar_p, ctypes.c_ulong, ctypes.c_void_p]
    setter.restype = ctypes.c_int
    protection = 0x80000000 if control.value & 0x1000 else 0x20000000
    if not setter(str(path), 7 | protection, buffer) or _acl(path) != descriptor:
        raise OSError("Staged source security descriptor could not be preserved.")


def _install(root: Path, relative: str, data: bytes, expected: str | None) -> None:
    path = _path(root, relative, exists=expected is not None)
    if (expected is None and path.exists()) or (
        expected is not None and digest(_source(path)) != expected
    ):
        raise ValueError("File changed before installation.")
    security = _acl(path) if expected is not None else None
    mode = stat.S_IMODE(path.stat().st_mode) if expected is not None else 0o600
    descriptor, name = tempfile.mkstemp(prefix=".cacheopt-", dir=path.parent)
    temporary = Path(name)
    try:
        # Set access controls before writing any potentially sensitive source bytes.
        os.chmod(temporary, mode)
        _copy_acl(security, temporary)
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        _path(root, relative, exists=expected is not None)
        if (expected is None and path.exists()) or (
            expected is not None and digest(_source(path)) != expected
        ):
            raise ValueError("File changed before replacement.")
        os.replace(temporary, path)
        if digest(_source(path)) != digest(data) or (
            security is not None and _acl(path) != security
        ):
            raise OSError("Installed source verification failed.")
    finally:
        if descriptor != -1:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)


def _accepted(
    report: dict[str, Any], decisions: dict[str, Any], root: Path
) -> list[dict[str, Any]]:
    if (
        type(report.get("schema_version")) is not int
        or report["schema_version"] != 1
        or type(decisions.get("schema_version")) is not int
        or decisions["schema_version"] != 1
        or decisions.get("audit_id") != report.get("audit_id")
        or set(decisions) != {"schema_version", "audit_id", "decisions"}
    ):
        raise ValueError("Decisions do not match the audited repository and schema.")
    rows = report.get("findings")
    choices = decisions.get("decisions")
    if not isinstance(rows, list) or not isinstance(choices, list):
        raise ValueError("Expected findings and decision lists.")
    by_id: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or row["id"] in by_id:
            raise ValueError("Invalid or duplicated finding identity.")
        by_id[row["id"]] = row
    accepted: list[dict[str, Any]] = []
    seen: set[str] = set()
    for choice in choices:
        if (
            not isinstance(choice, dict)
            or set(choice) - {"id", "decision", "question"}
            or not isinstance(choice.get("id"), str)
            or choice["id"] not in by_id
            or choice["id"] in seen
            or not isinstance(choice.get("decision"), str)
            or choice["decision"] not in {"accept", "reject", "question"}
            or ("question" in choice and not isinstance(choice["question"], str))
        ):
            raise ValueError("Unknown, duplicated or unsupported decision.")
        seen.add(choice["id"])
        if choice["decision"] == "accept":
            accepted.append(by_id[choice["id"]])
    return accepted


def _guard_data(
    relative: str, framework: str, plans: list[dict[str, Any]], after: dict[str, bytes]
) -> bytes:
    assertions: list[tuple[str, list[int]]] = []
    for plan in plans:
        tree, body, bom = _parse(after[plan["path"]])
        offsets = plan["offsets"]
        positions = {offset + index * len(_INSERT) for index, offset in enumerate(offsets)}
        indexes = []
        calls = sorted(
            (node for node in ast.walk(tree) if isinstance(node, ast.Call)),
            key=lambda node: (node.lineno, node.col_offset),
        )
        for index, call in enumerate(calls):
            for key in call.keywords:
                if (
                    key.arg == "sort_keys"
                    and bom + _offset(body, key.lineno, key.col_offset) - 2 in positions
                ):
                    indexes.append(index)
        if len(indexes) != len(offsets):
            raise ValueError("Could not bind every accepted call to its generated guard.")
        assertions.append((plan["path"], indexes))
    depth = len(Path(relative).parent.parts)
    prefix = (
        '"""Generated structural guard; cache and model quality remain unmeasured."""\n'
        "import ast\nfrom pathlib import Path\n"
    )
    body_code = (
        f"root = Path(__file__).resolve().parents[{depth}]\n"
        f"for relative, indexes in {assertions!r}:\n"
        "    tree = ast.parse((root / relative).read_bytes())\n"
        "    calls = sorted((n for n in ast.walk(tree) if isinstance(n, ast.Call)),\n"
        "                   key=lambda n: (n.lineno, n.col_offset))\n"
        "    for index in indexes:\n"
        "        keys = [k for k in calls[index].keywords if k.arg == 'sort_keys']\n"
        "        if len(keys) != 1 or not isinstance(keys[0].value, ast.Constant) or keys[0].value.value is not True:\n"
        "            raise AssertionError('Accepted JSON ordering guard changed')\n"
    )
    if framework == "pytest":
        code = (
            prefix
            + "\ndef test_accepted_json_ordering():\n"
            + "".join("    " + line + "\n" for line in body_code.splitlines())
        )
    else:
        code = (
            prefix
            + "import unittest\n\nclass AcceptedJsonOrdering(unittest.TestCase):\n    def test_accepted_json_ordering(self):\n"
            + "".join("        " + line + "\n" for line in body_code.splitlines())
        )
    return code.encode("utf-8")


def _guard(
    root: Path,
    fresh: dict[str, Any],
    plans: list[dict[str, Any]],
    after: dict[str, bytes],
    token: str,
) -> tuple[str, bytes] | None:
    conventions = fresh.get("test_conventions", {})
    frameworks = conventions.get("frameworks", [])
    framework = next((name for name in ("pytest", "unittest") if name in frameworks), None)
    if framework is None:
        return None
    tests = conventions.get("test_files", [])
    directory = Path(str(tests[0])).parent if tests else Path(".")
    relative = (directory / f"test_cacheopt_{token}.py").as_posix()
    _path(root, relative, exists=False)
    return relative, _guard_data(relative, framework, plans, after)


def apply(audit: dict[str, Any], decisions: dict[str, Any], root: Path) -> dict[str, Any]:
    """Apply only current, accepted scanner operations; never execute target code."""
    root = root.absolute()
    accepted = _accepted(audit, decisions, root)
    if not accepted:
        return _result("no_changes", applied=[])
    fresh = scan(root)
    if audit.get("audit_id") != fresh["audit_id"]:
        raise ValueError("Audit identity is stale or differs from current analysis.")
    current = {row["id"]: row for row in fresh["findings"]}
    fields = ("id", "rule_id", "path", "line", "column", "file_sha256", "proposal")
    before: dict[str, bytes] = {}
    edits: dict[str, list[int]] = {}
    for row in accepted:
        checked = current.get(row["id"])
        if checked is None or any(row.get(key) != checked.get(key) for key in fields):
            raise ValueError("Accepted proposal is stale or differs from current analysis.")
        relative = row["path"]
        path = _path(root, relative)
        data = before.setdefault(relative, _source(path))
        if digest(data) != row["file_sha256"] or not isinstance(row.get("proposal"), dict):
            raise ValueError("Accepted source hash or operation is invalid.")
        edits.setdefault(relative, []).append(_insertion(data, row["proposal"]))
    after: dict[str, bytes] = {}
    plans: list[dict[str, Any]] = []
    for relative, offsets in sorted(edits.items()):
        offsets.sort()
        if len(offsets) != len(set(offsets)):
            raise ValueError("Overlapping transformation targets.")
        data = before[relative]
        for offset in reversed(offsets):
            data = data[:offset] + _INSERT + data[offset:]
        if len(data) > _LIMIT:
            raise ValueError("Candidate exceeds the supported transformation size.")
        _parse(data)
        after[relative] = data
        plans.append(
            {
                "path": relative,
                "before_sha256": digest(before[relative]),
                "after_sha256": digest(data),
                "offsets": offsets,
                "kind": "source",
            }
        )
    token = uuid.uuid4().hex
    guard = _guard(root, fresh, plans, after, token)
    if guard is None:
        return _result(
            "blocked",
            reason="No existing pytest/unittest convention; add a reviewed guard manually.",
        )
    relative, data = guard
    if len(data) > _LIMIT:
        raise ValueError("Generated guard exceeds the supported transformation size.")
    after[relative] = data
    plans.append(
        {
            "path": relative,
            "before_sha256": None,
            "after_sha256": digest(data),
            "offsets": [],
            "kind": "guard",
        }
    )
    journal_path = _path(root, f".cacheopt/journals/{token}.json", exists=False)
    journal = {
        "schema_version": 1,
        "operation": "json_sort_keys",
        "root": str(root),
        "audit_id": audit["audit_id"],
        "created_at": utc_now(),
        "status": "prepared",
        "files": plans,
    }
    write_json(journal_path, journal)
    try:
        for plan in plans:
            _install(root, plan["path"], after[plan["path"]], plan["before_sha256"])
        journal["status"] = "applied"
        write_json(journal_path, journal)
    except (OSError, ValueError):
        restoration = _restore(root, plans, before)
        journal["status"] = "apply_failed"
        journal["restoration"] = restoration
        write_json(journal_path, journal)
        return _result("apply_failed", journal_path=str(journal_path), restoration=restoration)
    return _result(
        "applied",
        journal_path=str(journal_path),
        applied=[row["id"] for row in accepted],
        guard_tests=[relative],
    )


def _restore(
    root: Path, plans: list[dict[str, Any]], originals: dict[str, bytes]
) -> list[dict[str, str]]:
    outcomes = []
    for plan in reversed(plans):
        relative = plan["path"]
        try:
            path = _path(root, relative, exists=False)
            if plan["before_sha256"] is None and not path.exists():
                status = "unchanged"
            elif path.exists() and digest(_source(path)) == plan["before_sha256"]:
                status = "unchanged"
            elif path.exists() and digest(_source(path)) == plan["after_sha256"]:
                if plan["kind"] == "guard":
                    path.unlink()
                else:
                    _install(root, relative, originals[relative], plan["after_sha256"])
                status = "restored"
            else:
                status = "conflict"
        except (OSError, ValueError):
            status = "failed"
        outcomes.append({"path": relative, "status": status})
    return outcomes


def rollback(journal_path: Path, root: Path) -> dict[str, Any]:
    """Remove only the fixed inserted bytes after validating every current hash."""
    root = root.absolute()
    try:
        relative = journal_path.absolute().relative_to(root).as_posix()
    except ValueError as error:
        raise ValueError("Journal must be inside the repository.") from error
    path = _path(root, relative)
    if not relative.startswith(".cacheopt/journals/") or path.stat().st_size > _LIMIT:
        raise ValueError("Unsupported rollback journal location or size.")
    journal = read_json(path)
    if (
        not isinstance(journal, dict)
        or type(journal.get("schema_version")) is not int
        or journal["schema_version"] != 1
        or journal.get("root") != str(root)
        or journal.get("operation") != "json_sort_keys"
        or not isinstance(journal.get("files"), list)
        or not journal["files"]
    ):
        raise ValueError("Invalid rollback journal.")
    plans = journal["files"]
    if len(plans) < 2 or len(plans) > 10_000:
        raise ValueError("Invalid rollback file count.")
    originals: dict[str, bytes] = {}
    after: dict[str, bytes] = {}
    seen: set[str] = set()
    guards = []
    for plan in plans:
        if (
            not isinstance(plan, dict)
            or set(plan) != {"path", "kind", "before_sha256", "after_sha256", "offsets"}
            or not isinstance(plan["path"], str)
        ):
            raise ValueError("Invalid or duplicate rollback target.")
        target = _path(root, plan["path"], exists=False)
        normalized = os.path.normcase(str(target))
        if normalized in seen:
            raise ValueError("Duplicated rollback target.")
        seen.add(normalized)
        if not isinstance(plan["kind"], str) or plan["kind"] not in {"source", "guard"}:
            raise ValueError("Unsupported rollback operation.")
        after_hash = plan["after_sha256"]
        if (
            not isinstance(after_hash, str)
            or len(after_hash) != 64
            or any(char not in "0123456789abcdef" for char in after_hash)
        ):
            raise ValueError("Invalid rollback digest.")
        if plan["kind"] == "guard":
            if (
                plan["before_sha256"] is not None
                or plan["offsets"] != []
                or target.name != f"test_cacheopt_{path.stem}.py"
            ):
                raise ValueError("Invalid generated guard target.")
            guards.append(plan)
            continue
        before_hash = plan["before_sha256"]
        if (
            not isinstance(before_hash, str)
            or len(before_hash) != 64
            or any(char not in "0123456789abcdef" for char in before_hash)
            or target.suffix != ".py"
        ):
            raise ValueError("Invalid source rollback target.")
        offsets = plan["offsets"]
        if (
            not isinstance(offsets, list)
            or not offsets
            or any(type(offset) is not int or offset < 0 for offset in offsets)
            or offsets != sorted(set(offsets))
        ):
            raise ValueError("Invalid rollback insertion offsets.")
        if not target.exists():
            raise ValueError("Rollback source is missing.")
        data = _source(target)
        if digest(data) == before_hash:
            original = data
            for offset in reversed(offsets):
                if offset > len(data):
                    raise ValueError("Rollback insertion offset is out of bounds.")
                data = data[:offset] + _INSERT + data[offset:]
            if digest(data) != after_hash:
                raise ValueError("Rollback forward reconstruction differs.")
        elif digest(data) == after_hash:
            original = data
            for index, offset in reversed(list(enumerate(offsets))):
                start = offset + index * len(_INSERT)
                if original[start : start + len(_INSERT)] != _INSERT:
                    raise ValueError("Rollback insertion bytes differ.")
                original = original[:start] + original[start + len(_INSERT) :]
        else:
            raise ValueError("Rollback refuses subsequent changes; no files were restored.")
        if digest(original) != before_hash:
            raise ValueError("Rollback reconstruction hash differs.")
        _parse(original)
        _parse(data)
        eligible = set()
        for proposal in proposals_for_source(plan["path"], original):
            try:
                eligible.add(_insertion(original, proposal))
            except ValueError:
                # Unselected advisory siblings may need manual comment/encoding review.
                continue
        if not set(offsets).issubset(eligible):
            raise ValueError("Rollback target is not an eligible JSON ordering operation.")
        originals[plan["path"]] = original
        after[plan["path"]] = data
    if len(guards) != 1 or len(originals) != len(plans) - 1:
        raise ValueError("Journal must contain source operations and one generated guard.")
    guard = guards[0]
    guard_path = _path(root, guard["path"], exists=False)
    if guard_path.exists():
        content = _source(guard_path)
        if digest(content) != guard["after_sha256"] or not any(
            content
            == _guard_data(
                guard["path"], framework, [row for row in plans if row["kind"] == "source"], after
            )
            for framework in ("pytest", "unittest")
        ):
            raise ValueError("Generated guard differs from the approved operations.")
    outcomes = _restore(root, plans, originals)
    success = all(row["status"] in {"unchanged", "restored"} for row in outcomes)
    journal["status"] = "rolled_back" if success else "rollback_incomplete"
    journal["restoration"] = outcomes
    write_json(path, journal)
    return _result(journal["status"], journal_path=str(path), restoration=outcomes)
