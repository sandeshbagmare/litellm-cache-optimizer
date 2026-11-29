# R30 ? Offline-build packaging decision

Owner /root/packaging. Claimed and researched 2026-11-29; state in review. Research only. No product code or manifest created. Gate remained closed when checked. Lead serializes coordination.

## Observed environment

A local importlib availability probe confirmed pip and build are installed; setuptools, hatchling, flit_core and wheel are not importable. Lead reports network downloads blocked. This observation is local, not a general Python property. Importing a build frontend does not establish a usable backend.

## Recommendation

For this restricted environment, a small, project-specific, standard-library in-tree PEP 517 backend is a legitimate clean option, provided it supports only this package and passes actual isolated wheel/source-install and archive-inventory tests. Prefer it over reaching into pip's private vendored modules or maintaining a standard hatchling configuration plus a second unrelated manual wheel builder: the latter gives two paths that can drift, and source installs remain untested here.

This is an explicit environment-driven design tradeoff, not a recommendation that every project write a backend. Keep one small module, fixed package allowlist, static metadata from pyproject.toml, no general-purpose discovery/plugin machinery, no pip-private imports. When downloads work again, reassess migration to a standard maintained backend; do not silently expand this one into a framework. A source checkout and wheel must have identical package data, CLI metadata and dependencies. Do not claim editable installs unless PEP 660 is implemented/tested; ordinary pip install of local source or wheel satisfies distribution need.

If a standard backend is selected instead, record local source-build verification as blocked and distribute only the validated wheel through a clearly documented temporary artifact path; do not claim standard source installation was tested. Reaching into pip._vendor is not a supported backend contract and is unnecessary.

## Primary sources (retrieved 2026-11-29; high confidence within stated scope)

- B01 https://peps.python.org/pep-0517/ ? in-tree backend-path is standardized. Paths resolve within source tree and backend code must load from one of them. Required hooks build_wheel and build_sdist return created archive basenames. Optional extra-requirements hooks default empty; prepare_metadata optional, but if supplied its metadata must agree with wheel. Supports project-specific backends; does not waive wheel/sdist conformance.
- B02 https://packaging.python.org/en/latest/specifications/pyproject-toml/ ? build-system requires declares Python-level build dependencies. An explicit empty list is a list with no third-party requirements; backend-path/build-backend supply the in-tree implementation via PEP 517. Omitting build-system instead triggers default setuptools semantics, so do not omit it as an offline workaround.
- B03 https://packaging.python.org/en/latest/specifications/binary-distribution-format/ ? wheel is a named ZIP with .dist-info METADATA/WHEEL/RECORD; each included file except RECORD needs SHA-256-or-better hash. Pure-Python root uses Root-Is-Purelib true. License files declared under metadata 2.4+ live under .dist-info/licenses. No .pyc/build caches in wheel.
- B04 https://packaging.python.org/en/latest/specifications/source-distribution-format/ ? sdist name matches normalized distribution/version, single top directory, pyproject.toml and PKG-INFO required; metadata at least 2.2. Declared 2.4+ license files included at source-root-relative paths. Sdist must contain backend and all data necessary to rebuild.
- B05 https://packaging.python.org/en/latest/specifications/core-metadata/ ? METADATA/PKG-INFO field requirements and versions; choose an explicitly supported version and implement its license/dependency fields correctly, not whichever version happens to be newest.
- B06 https://packaging.python.org/en/latest/specifications/entry-points/ ? console scripts are entry point metadata consumed by installers; write entry_points.txt instead of manufacturing platform wrappers.
- B07 https://pip.pypa.io/en/stable/reference/build-system/ ? pip is a frontend, prepares isolated build requirements and asks the configured backend to build. This is the relevant public contract; do not treat pip vendored internals as a substitute backend.

## Exact smallest contract proposal (not product code)

Use `[build-system] requires = []`, `build-backend = "_build_backend"`, `backend-path = ["."]`. Put `_build_backend.py` at source root and include it in sdist, not installed runtime package. This syntax is a design instance of B01/B02.

Implement build_wheel(wheel_directory, config_settings=None, metadata_directory=None) and build_sdist(sdist_directory, config_settings=None). For minimality omit optional metadata and requirement hooks initially; frontend defaults are defined by B01. If implementing prepare_metadata, share one metadata writer and preserve identical metadata. Reject unsupported build settings clearly instead of silently inventing semantics.

Only package allowlisted `src/<import_package>/` sources/resources and explicit dist-info files in wheel. Emit py3-none-any only while package is pure Python. Include static metadata, Requires-Python, declared runtime/optional dependencies, console entry point and license. Use proper CSV RECORD, unpadded urlsafe base64 SHA-256, byte sizes, and empty self-hash/size for RECORD. Never include local reports, secrets, maintainer files, tests or agent plugin manifests in Python wheel unless explicitly needed as runtime data. Plugin archive is a separate allowlist.

Sdist includes pyproject.toml, backend, package sources/data, README/LICENSE and intentionally chosen tests/docs; excludes credentials, local traces, environments and caches. Use PAX tar/gzip, deterministic sorted members, safe relative paths, no external symlinks. Static read-only builds should not mutate source. Avoid import of runtime package during build to discover version: read pyproject with stdlib tomllib, requiring the project's supported Python floor to include it. Package metadata name/version must be validated or kept static constrained values; no ad hoc broad version-normalization algorithm.

## Required validation before claiming installability

1. Build wheel through installed frontend with isolation and no index/dependency downloads. Build sdist then wheel from extracted sdist; compare archive contents/metadata (and deterministic bytes if promised).
2. Inspect wheel zip file inventory, METADATA, WHEEL, entry_points, license placement and RECORD hashes/sizes with an independent test implementation. Reject duplicate/absolute/traversal member paths.
3. Install wheel into a clean temporary virtualenv using pip --no-index --no-deps, run python -m package --help and generated CLI --help from outside checkout; inspect import location so cwd cannot mask missing files.
4. Install source via pip --no-index --no-deps in another clean env. Source build isolation must succeed without hatchling/setuptools/wheel. Then uninstall and assert installed entry point removal.
5. Assert JSON/capability/generated runtime resources actually load after install; test wheel on supported Python matrix when available. Do not advertise unavailable versions as tested.
6. Keep external LiteLLM integration optional if its dependency is unavailable; this only makes standalone core installable, not real LiteLLM/provider integration verified.

No builds/install experiments were executed in this research task; those await gate and implementation. Main unresolved limitation is maintenance responsibility for custom metadata/archive correctness; tests above are required, not optional polish.
