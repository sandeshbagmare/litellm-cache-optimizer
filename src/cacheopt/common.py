"""Small shared IO and content-free identity primitives."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path, PureWindowsPath
from typing import Any


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fingerprint(prefix: bytes, key: bytes, scope: str = "local") -> str:
    if not key:
        raise ValueError("Fingerprint key is empty; provide a workspace-specific secret key.")
    encoded_scope = scope.encode("utf-8")
    framed = b"cacheopt:v1\0" + len(encoded_scope).to_bytes(8, "big") + encoded_scope + prefix
    return "v1:" + hmac.new(key, framed, hashlib.sha256).hexdigest()


def safe_path(root: Path, relative: str) -> Path:
    candidate = Path(relative)
    if (
        candidate.is_absolute()
        or PureWindowsPath(relative).drive
        or ".." in candidate.parts
        or not relative
    ):
        raise ValueError("Path must be a nonempty relative path inside the audited repository.")
    root = root.absolute()
    target = root / candidate
    for part in [
        root,
        *(root / Path(*candidate.parts[:i]) for i in range(1, len(candidate.parts) + 1)),
    ]:
        if part.is_symlink() or bool(getattr(part, "is_junction", lambda: False)()):
            raise ValueError("Symbolic links and junctions are not editable targets.")
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError("Path escapes the audited repository.")
    return target


def read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False) + "\n"
    descriptor, temporary = tempfile.mkstemp(prefix=".cacheopt-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
