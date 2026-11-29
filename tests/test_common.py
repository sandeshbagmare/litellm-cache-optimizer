from pathlib import Path

import pytest

from cacheopt.common import digest, fingerprint, read_json, safe_path, write_json


def test_fingerprints_are_scoped_keyed_and_stable():
    assert fingerprint(b"prefix", b"one") == fingerprint(b"prefix", b"one")
    assert fingerprint(b"prefix", b"one") != fingerprint(b"prefix", b"two")
    assert fingerprint(b"prefix", b"one", "a") != fingerprint(b"prefix", b"one", "b")
    assert digest(b"a") != digest(b"b")


def test_path_rejects_traversal_and_absolute(tmp_path: Path):
    for path in ("../evil", str(tmp_path.parent / "evil"), "a/../../evil"):
        with pytest.raises(ValueError):
            safe_path(tmp_path, path)
    assert safe_path(tmp_path, "ok/file.py") == tmp_path / "ok/file.py"


def test_atomic_json_roundtrip(tmp_path: Path):
    path = tmp_path / "out.json"
    write_json(path, {"observed": None, "count": 0})
    assert read_json(path) == {"observed": None, "count": 0}


def test_scope_encoding_has_unambiguous_framing():
    assert fingerprint(b"b\x00c", b"key", "a") != fingerprint(b"c", b"key", "a\x00b")


def test_path_checks_target_link(tmp_path: Path):
    outside = tmp_path.parent / "outside"
    outside.write_text("outside")
    link = tmp_path / "linked"
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("OS does not permit unprivileged symlinks")
    with pytest.raises(ValueError):
        safe_path(tmp_path, "linked")
