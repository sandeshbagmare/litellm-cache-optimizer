"""Project-specific, dependency-free PEP 517 backend; no editable-install hooks.

Keep this deliberately small. Reassess a maintained backend when the offline
build constraint changes rather than expanding this into a packaging framework.
"""

from __future__ import annotations

import base64
import csv
import gzip
import hashlib
import io
import os
import re
import stat
import tarfile
import tomllib
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

_NAME = "litellm-cache-optimizer"
_NORMALIZED_NAME = "litellm_cache_optimizer"
_RESOURCES = ("py.typed", "data/knowledge.json")
_SOURCE_FILES = ("pyproject.toml", "_build_backend.py", "README.md", "LICENSE")
_PROJECT_KEYS = {
    "name", "version", "description", "readme", "requires-python", "license",
    "authors", "dependencies", "optional-dependencies", "scripts", "dynamic",
}
_ConfigSettings = dict[str, str | list[str]] | None


def _settings(config_settings: _ConfigSettings) -> None:
    if config_settings:
        raise ValueError("This project backend does not support config_settings")


def _member(name: str) -> str:
    path = PurePosixPath(name)
    if (
        path.is_absolute() or ".." in path.parts or "\\" in name
        or ":" in name or any(ord(character) < 32 for character in name)
    ):
        raise ValueError(f"Unsafe archive member: {name!r}")
    return name


def _checked(root: Path, path: Path) -> Path:
    """Reject links/reparse points before reading source, including ancestors."""
    relative = path.relative_to(root)
    current = root
    for part in relative.parts:
        current = current / part
        info = current.lstat()
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError(f"Unsafe symlink or junction in source: {relative}")
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"Unsafe source path: {relative}")
    return path


def _read(root: Path, relative: str) -> bytes:
    path = _checked(root, root / _member(relative))
    if not path.is_file():
        raise ValueError(f"Source must be a regular file: {relative}")
    return path.read_bytes()


def _text(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or any(
        ord(character) < 32 for character in value
    ):
        raise ValueError(f"Invalid static project {field}")
    return value


def _project(root: Path) -> dict[str, Any]:
    project: dict[str, Any] = tomllib.loads(_read(root, "pyproject.toml").decode("utf-8"))["project"]
    if set(project) - _PROJECT_KEYS or project.get("dynamic"):
        raise ValueError("Only the explicitly supported static project metadata can be built")
    if project.get("name") != _NAME:
        raise ValueError(f"project.name must be {_NAME!r}")
    version = _text(project.get("version"), "version")
    if re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", version) is None:
        raise ValueError("project.version must be a canonical major.minor.patch release")
    if project.get("readme") != "README.md" or project.get("license") != "MIT":
        raise ValueError("This project backend requires README.md and the MIT license")
    return project


def _dependencies(value: object, extra: str | None = None) -> list[str]:
    if not isinstance(value, list):
        raise ValueError("project dependencies must be a list")
    result: list[str] = []
    for item in value:
        requirement = _text(item, "dependency")
        if extra is not None:
            dependency, separator, marker = requirement.partition(";")
            requirement = (
                f'{dependency.strip()}; ({marker.strip()}) and extra == "{extra}"'
                if separator else f'{requirement}; extra == "{extra}"'
            )
        result.append(f"Requires-Dist: {requirement}")
    return result


def _metadata(root: Path, project: dict[str, Any]) -> dict[str, bytes]:
    headers = [
        "Metadata-Version: 2.4", f"Name: {_NAME}", f"Version: {project['version']}",
        "Summary: " + _text(project.get("description"), "description"),
        "Requires-Python: " + _text(project.get("requires-python"), "requires-python"),
        "License-Expression: MIT", "License-File: LICENSE", "Description-Content-Type: text/markdown",
    ]
    authors = project.get("authors", [])
    if not isinstance(authors, list):
        raise ValueError("project.authors must be a list")
    if authors:
        names: list[str] = []
        for author in authors:
            if not isinstance(author, dict) or set(author) != {"name"}:
                raise ValueError("This project backend supports author names only")
            names.append(_text(author["name"], "author name"))
        headers.append("Author: " + ", ".join(names))
    headers.extend(_dependencies(project.get("dependencies", [])))
    extras = project.get("optional-dependencies", {})
    if not isinstance(extras, dict):
        raise ValueError("project.optional-dependencies must be a table")
    for extra, dependencies in sorted(extras.items()):
        if re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", extra) is None:
            raise ValueError("Extra names must be normalized lowercase names")
        headers.append(f"Provides-Extra: {extra}")
        headers.extend(_dependencies(dependencies, extra))
    metadata = ("\n".join(headers) + "\n\n").encode("utf-8") + _read(root, "README.md")
    files = {
        "METADATA": metadata,
        "WHEEL": b"Wheel-Version: 1.0\nGenerator: cacheopt-in-tree\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
        "licenses/LICENSE": _read(root, "LICENSE"),
    }
    scripts = project.get("scripts", {})
    if not isinstance(scripts, dict):
        raise ValueError("project.scripts must be a table")
    if scripts:
        lines = ["[console_scripts]"]
        for name, target in sorted(scripts.items()):
            if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name) is None:
                raise ValueError("Invalid console script name")
            target = _text(target, "script target")
            if re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*:[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*", target) is None:
                raise ValueError("Invalid console script target")
            lines.append(f"{name} = {target}")
        files["entry_points.txt"] = ("\n".join(lines) + "\n").encode("utf-8")
    return files


def _walk_error(error: OSError) -> None:
    raise error


def _package(root: Path) -> dict[str, bytes]:
    package = _checked(root, root / "src" / "cacheopt")
    files = {f"cacheopt/{name}": _read(root, f"src/cacheopt/{name}") for name in _RESOURCES}
    _read(root, "src/cacheopt/__init__.py")
    for current, directories, filenames in os.walk(package, followlinks=False, onerror=_walk_error):
        directory = Path(current)
        for name in directories + filenames:
            _checked(root, directory / name)
        directories[:] = sorted(name for name in directories if not name.startswith(".") and name != "__pycache__")
        for name in sorted(filenames):
            if name.endswith(".py") and not name.startswith("."):
                path = directory / name
                relative = path.relative_to(root).as_posix()
                member = _member(path.relative_to(root / "src").as_posix())
                files[member] = _read(root, relative)
    return files


def _root() -> Path:
    return Path(__file__).resolve().parent


def get_requires_for_build_wheel(config_settings: _ConfigSettings = None) -> list[str]:
    _settings(config_settings)
    return []


def get_requires_for_build_sdist(config_settings: _ConfigSettings = None) -> list[str]:
    _settings(config_settings)
    return []


def prepare_metadata_for_build_wheel(
    metadata_directory: str, config_settings: _ConfigSettings = None,
) -> str:
    _settings(config_settings)
    root = _root()
    project = _project(root)
    files = _metadata(root, project)
    name = f"{_NORMALIZED_NAME}-{project['version']}.dist-info"
    for relative, content in files.items():
        target = Path(metadata_directory) / name / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    return name


def build_wheel(
    wheel_directory: str, config_settings: _ConfigSettings = None,
    metadata_directory: str | None = None,
) -> str:
    _settings(config_settings)
    root = _root()
    project = _project(root)
    name = f"{_NORMALIZED_NAME}-{project['version']}"
    dist_info = f"{name}.dist-info"
    metadata = _metadata(root, project)
    if metadata_directory is not None:
        prepared = Path(metadata_directory).resolve()
        actual = {
            path.relative_to(prepared).as_posix(): _read(prepared, path.relative_to(prepared).as_posix())
            for path in prepared.rglob("*") if path.is_file()
        }
        if actual != metadata:
            raise ValueError("Prepared metadata does not match the current static project metadata")
    files = _package(root)
    files.update({f"{dist_info}/{relative}": data for relative, data in metadata.items()})
    record = io.StringIO(newline="")
    writer = csv.writer(record, lineterminator="\n")
    for relative, content in sorted(files.items()):
        digest = base64.urlsafe_b64encode(hashlib.sha256(content).digest()).rstrip(b"=").decode("ascii")
        writer.writerow([relative, f"sha256={digest}", str(len(content))])
    writer.writerow([f"{dist_info}/RECORD", "", ""])
    files[f"{dist_info}/RECORD"] = record.getvalue().encode("utf-8")
    filename = f"{name}-py3-none-any.whl"
    destination = Path(wheel_directory)
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination / filename, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relative, content in sorted(files.items()):
            info = zipfile.ZipInfo(_member(relative), date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content)
    return filename


def build_sdist(sdist_directory: str, config_settings: _ConfigSettings = None) -> str:
    _settings(config_settings)
    root = _root()
    project = _project(root)
    name = f"{_NORMALIZED_NAME}-{project['version']}"
    files = {f"src/{relative}": data for relative, data in _package(root).items()}
    files.update({relative: _read(root, relative) for relative in _SOURCE_FILES})
    files["PKG-INFO"] = _metadata(root, project)["METADATA"]
    filename = f"{name}.tar.gz"
    destination = Path(sdist_directory)
    destination.mkdir(parents=True, exist_ok=True)
    with (destination / filename).open("wb") as output:
        with gzip.GzipFile(fileobj=output, mode="wb", mtime=0, filename="") as compressed:
            with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive:
                for relative, content in sorted(files.items()):
                    info = tarfile.TarInfo(_member(f"{name}/{relative}"))
                    info.size = len(content)
                    info.mode = 0o644
                    archive.addfile(info, io.BytesIO(content))
    return filename
