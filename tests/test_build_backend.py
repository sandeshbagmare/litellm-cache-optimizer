"""Distribution boundary tests for the dependency-free in-tree backend."""

from __future__ import annotations

import base64
import csv
import hashlib
import importlib.util
import io
import os
import shutil
import subprocess
import tarfile
import zipfile
from collections.abc import Iterator
from email.parser import BytesParser
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import Any

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_PROJECT = '''[build-system]
requires = []
build-backend = "_build_backend"
backend-path = ["."]
[project]
name = "litellm-cache-optimizer"
version = "0.1.0"
description = "Offline package fixture"
readme = "README.md"
requires-python = ">=3.11"
license = "MIT"
authors = [{name = "Package contributors"}]
dependencies = []
[project.optional-dependencies]
litellm = ["litellm"]
dev = ["pytest", "build"]
[project.scripts]
cacheopt = "cacheopt.cli:main"
'''
_DIST_INFO = "litellm_cache_optimizer-0.1.0.dist-info"


def _load_backend(source: Path, *, copy: bool = True) -> ModuleType:
    backend_path = _ROOT / "_build_backend.py"
    assert backend_path.is_file(), "The source-install build backend has not been implemented"
    target = source / "_build_backend.py"
    if copy:
        shutil.copyfile(backend_path, target)
    spec = importlib.util.spec_from_file_location("fixture_build_backend", target)
    assert spec is not None and spec.loader is not None
    backend = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(backend)
    return backend


@pytest.fixture
def source(tmp_path: Path) -> Path:
    root = tmp_path / "source"
    package = root / "src" / "cacheopt"
    (package / "data").mkdir(parents=True)
    (package / "integrations").mkdir()
    (root / "pyproject.toml").write_text(_PROJECT, encoding="utf-8")
    (root / "README.md").write_text("# Fixture\n\nInstalled description.\n", encoding="utf-8")
    (root / "LICENSE").write_text("MIT fixture license\n", encoding="utf-8")
    (package / "__init__.py").write_text('__version__ = "0.1.0"\n', encoding="utf-8")
    (package / "cli.py").write_text("def main():\n    return 0\n", encoding="utf-8")
    (package / "integrations" / "litellm.py").write_text("# optional\n", encoding="utf-8")
    (package / "py.typed").touch()
    (package / "data" / "knowledge.json").write_text('{"schema_version": 1}\n', encoding="utf-8")
    return root


def _files(archive: zipfile.ZipFile) -> dict[str, bytes]:
    names = archive.namelist()
    assert len(names) == len(set(names)), "Duplicate wheel members"
    for name in names:
        path = PurePosixPath(name)
        assert not path.is_absolute() and ".." not in path.parts and "\\" not in name
    return {name: archive.read(name) for name in names}


def test_wheel_inventory_metadata_and_independent_record_validation(source: Path) -> None:
    backend = _load_backend(source)
    (source / ".env").write_text("SECRET_CANARY", encoding="utf-8")
    (source / "maintainer").mkdir()
    (source / "maintainer" / "private.py").write_text("SECRET_CANARY", encoding="utf-8")
    package = source / "src" / "cacheopt"
    (package / "private.env").write_text("SECRET_CANARY", encoding="utf-8")
    (package / "data" / "private.json").write_text("SECRET_CANARY", encoding="utf-8")
    (package / "__pycache__").mkdir()
    (package / "__pycache__" / "private.py").write_text("SECRET_CANARY", encoding="utf-8")
    wheel_name = backend.build_wheel(str(source / "dist"))
    assert wheel_name == "litellm_cache_optimizer-0.1.0-py3-none-any.whl"
    with zipfile.ZipFile(source / "dist" / wheel_name) as archive:
        files = _files(archive)
    assert set(files) == {
        "cacheopt/__init__.py", "cacheopt/cli.py", "cacheopt/integrations/litellm.py",
        "cacheopt/py.typed", "cacheopt/data/knowledge.json",
        f"{_DIST_INFO}/METADATA", f"{_DIST_INFO}/WHEEL", f"{_DIST_INFO}/entry_points.txt",
        f"{_DIST_INFO}/licenses/LICENSE", f"{_DIST_INFO}/RECORD",
    }
    assert all(b"SECRET_CANARY" not in data for data in files.values())
    metadata = BytesParser().parsebytes(files[f"{_DIST_INFO}/METADATA"])
    assert metadata["Metadata-Version"] == "2.4"
    assert metadata["Name"] == "litellm-cache-optimizer"
    assert metadata["Version"] == "0.1.0"
    assert metadata["Requires-Python"] == ">=3.11"
    assert metadata["License-Expression"] == "MIT"
    assert metadata["License-File"] == "LICENSE"
    assert set(metadata.get_all("Provides-Extra", [])) == {"litellm", "dev"}
    assert set(metadata.get_all("Requires-Dist", [])) == {
        'litellm; extra == "litellm"', 'pytest; extra == "dev"', 'build; extra == "dev"',
    }
    assert "Installed description." in metadata.get_payload()
    assert b"Root-Is-Purelib: true" in files[f"{_DIST_INFO}/WHEEL"]
    assert b"Tag: py3-none-any" in files[f"{_DIST_INFO}/WHEEL"]
    assert files[f"{_DIST_INFO}/entry_points.txt"] == b"[console_scripts]\ncacheopt = cacheopt.cli:main\n"
    rows = list(csv.reader(io.StringIO(files[f"{_DIST_INFO}/RECORD"].decode())))
    assert len(rows) == len(files)
    assert {row[0] for row in rows} == set(files)
    for name, digest, size in rows:
        if name.endswith("/RECORD"):
            assert (digest, size) == ("", "")
        else:
            expected = base64.urlsafe_b64encode(hashlib.sha256(files[name]).digest()).rstrip(b"=")
            assert digest == "sha256=" + expected.decode("ascii")
            assert int(size) == len(files[name])


def test_sdist_reconstructs_the_same_wheel_and_excludes_repository_tools(source: Path) -> None:
    backend = _load_backend(source)
    (source / "tests").mkdir()
    (source / "tests" / "test_private.py").write_text("SECRET_CANARY", encoding="utf-8")
    (source / "docs").mkdir()
    (source / "docs" / "owner.md").write_text("SECRET_CANARY", encoding="utf-8")
    wheel = backend.build_wheel(str(source / "dist"))
    archive_name = backend.build_sdist(str(source / "dist"))
    assert archive_name == "litellm_cache_optimizer-0.1.0.tar.gz"
    extract = source.parent / "extracted"
    extract.mkdir()
    prefix = "litellm_cache_optimizer-0.1.0/"
    with tarfile.open(source / "dist" / archive_name) as archive:
        members = archive.getmembers()
        assert len(members) == len({member.name for member in members})
        assert all(member.isfile() for member in members)
        for member in members:
            assert member.name.startswith(prefix)
            assert ".." not in PurePosixPath(member.name).parts
            stream = archive.extractfile(member)
            assert stream is not None
            target = extract / member.name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(stream.read())
        names = {member.name.removeprefix(prefix) for member in members}
    assert names == {
        "pyproject.toml", "_build_backend.py", "README.md", "LICENSE", "PKG-INFO",
        "src/cacheopt/__init__.py", "src/cacheopt/cli.py", "src/cacheopt/integrations/litellm.py",
        "src/cacheopt/py.typed", "src/cacheopt/data/knowledge.json",
    }
    reconstructed = extract / prefix
    rebuilt_backend = _load_backend(reconstructed, copy=False)
    rebuilt = rebuilt_backend.build_wheel(str(reconstructed / "dist"))
    with zipfile.ZipFile(source / "dist" / wheel) as original:
        original_files = _files(original)
    with zipfile.ZipFile(reconstructed / "dist" / rebuilt) as original:
        assert _files(original) == original_files
    assert (reconstructed / "PKG-INFO").read_bytes() == original_files[f"{_DIST_INFO}/METADATA"]


def test_prepared_metadata_is_the_installed_wheel_metadata(source: Path) -> None:
    backend = _load_backend(source)
    directory = source / "prepared"
    name = backend.prepare_metadata_for_build_wheel(str(directory))
    assert name == _DIST_INFO
    assert backend.get_requires_for_build_wheel() == []
    assert backend.get_requires_for_build_sdist() == []
    wheel = backend.build_wheel(str(source / "dist"), metadata_directory=str(directory / name))
    with zipfile.ZipFile(source / "dist" / wheel) as archive:
        for path in (directory / name).rglob("*"):
            if path.is_file():
                assert archive.read(f"{name}/{path.relative_to(directory / name).as_posix()}") == path.read_bytes()


@pytest.mark.parametrize("hook", ["build_wheel", "build_sdist"])
def test_missing_runtime_resource_fails_instead_of_shipping_incomplete_package(source: Path, hook: str) -> None:
    backend = _load_backend(source)
    (source / "src" / "cacheopt" / "data" / "knowledge.json").unlink()
    with pytest.raises((ValueError, FileNotFoundError), match="knowledge.json"):
        getattr(backend, hook)(str(source / "dist"))


@pytest.mark.parametrize("field, value", [("name", "../escape"), ("version", "../escape")])
def test_metadata_cannot_escape_archive_paths(source: Path, field: str, value: str) -> None:
    backend = _load_backend(source)
    path = source / "pyproject.toml"
    old = 'name = "litellm-cache-optimizer"' if field == "name" else 'version = "0.1.0"'
    path.write_text(path.read_text(encoding="utf-8").replace(old, f'{field} = "{value}"'), encoding="utf-8")
    with pytest.raises(ValueError, match=field):
        backend.build_wheel(str(source / "dist"))
    assert not (source / "dist").exists()


def test_unsupported_build_settings_are_explicit(source: Path) -> None:
    backend = _load_backend(source)
    with pytest.raises(ValueError, match="config_settings"):
        backend.build_wheel(str(source / "dist"), {"editable": "true"})


@pytest.fixture
def symlink(source: Path) -> Iterator[Path]:
    external = source.parent / "outside.py"
    external.write_text("SECRET_CANARY", encoding="utf-8")
    link = source / "src" / "cacheopt" / "outside.py"
    try:
        link.symlink_to(external)
    except OSError:
        pytest.skip("Creating symlinks requires unavailable Windows permission")
    yield link


def test_package_symlink_is_rejected(source: Path, symlink: Path) -> None:
    backend = _load_backend(source)
    assert symlink.is_symlink()
    with pytest.raises(ValueError, match="[Ss]ymlink|[Uu]nsafe|[Jj]unction"):
        backend.build_wheel(str(source / "dist"))


@pytest.mark.skipif(os.name != "nt", reason="Windows junction boundary")
@pytest.mark.parametrize("hook", ["build_wheel", "build_sdist"])
def test_package_junction_is_rejected(source: Path, hook: str) -> None:
    backend = _load_backend(source)
    outside = source.parent / "outside"
    outside.mkdir()
    (outside / "private.py").write_text("SECRET_CANARY", encoding="utf-8")
    junction = source / "src" / "cacheopt" / "external"
    completed = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(junction), str(outside)],
        check=False, capture_output=True, text=True,
    )
    assert completed.returncode == 0, completed.stderr
    try:
        with pytest.raises(ValueError, match="[Ss]ymlink|[Uu]nsafe|[Jj]unction"):
            getattr(backend, hook)(str(source / "dist"))
        assert not (source / "dist").exists()
    finally:
        junction.rmdir()


def test_optional_dependency_marker_remains_conditional(source: Path) -> None:
    backend = _load_backend(source)
    path = source / "pyproject.toml"
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            'dev = ["pytest", "build"]',
            '''dev = ["pytest; python_version >= '3.11'"]''',
        ),
        encoding="utf-8",
    )
    wheel = backend.build_wheel(str(source / "dist"))
    with zipfile.ZipFile(source / "dist" / wheel) as archive:
        metadata = BytesParser().parsebytes(archive.read(f"{_DIST_INFO}/METADATA"))
    assert 'pytest; (python_version >= \'3.11\') and extra == "dev"' in metadata.get_all("Requires-Dist", [])


def test_header_injection_is_rejected_before_writing_an_archive(source: Path) -> None:
    backend = _load_backend(source)
    path = source / "pyproject.toml"
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "Offline package fixture", "bad\\nRequires-Dist: private-package",
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="description"):
        backend.build_wheel(str(source / "dist"))
    assert not (source / "dist").exists()


def test_changed_prepared_metadata_cannot_be_silently_replaced(source: Path) -> None:
    backend = _load_backend(source)
    directory = source / "prepared"
    name = backend.prepare_metadata_for_build_wheel(str(directory))
    (directory / name / "METADATA").write_text("Name: changed", encoding="utf-8")
    with pytest.raises(ValueError, match="Prepared metadata"):
        backend.build_wheel(str(source / "dist"), metadata_directory=str(directory / name))


@pytest.mark.parametrize("hook", ["build_wheel", "build_sdist"])
def test_unreadable_package_directory_aborts_the_build(
    source: Path, monkeypatch: pytest.MonkeyPatch, hook: str,
) -> None:
    backend = _load_backend(source)
    scan = os.scandir
    denied = source / "src" / "cacheopt" / "integrations"

    def guarded_scan(path: str) -> Any:
        if Path(path) == denied:
            raise PermissionError("fixture unreadable package directory")
        return scan(path)

    with monkeypatch.context() as context:
        context.setattr(os, "scandir", guarded_scan)
        with pytest.raises(PermissionError, match="unreadable package directory"):
            getattr(backend, hook)(str(source / "dist"))
    assert not (source / "dist").exists()
