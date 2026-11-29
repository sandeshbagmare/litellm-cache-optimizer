# Fresh corrected release installation checks

Status: **PASSED**.

Real UTC check window: `2026-11-29T08:43:53.376406+00:00` through `2026-11-29T08:44:07.980041+00:00`.

Cases: **22 passed, 0 failed, 0 skipped**. All 18 subprocess commands exited 0.

Exact commands, full literal `-c` probe programs, actual working directories, UTC start/end timestamps, exit codes, and hashed stdout/stderr logs are retained in `INSTALL-CHECKS.json`.

## Exact artifact identity

- `dist/litellm_cache_optimizer-0.1.0-py3-none-any.whl`: SHA-256 `5cf03d438b48c378909eac1b6d51ea3c97dc6453a5d4dd339f6297a788dd8285` (115528 bytes).
- `dist/litellm_cache_optimizer-0.1.0.tar.gz`: SHA-256 `7136cae6500211eef2dc2f8437118249758741131345f2575390c932aad30555` (107424 bytes).

Canonical registry SHA-256: `1f3a42c02c03068ee26ff7ae03c5d1aeb804e7ea8c129cab0a760d840b74ee41`; **58 claims / 28 techniques**.

## Observed checks

- Exact wheel and sdist inventories each contained 24 regular-file members. No unexpected source/resource/maintainer/plugin/test/cache content, duplicate paths, absolute paths, traversal, backslashes, symlinks or special members passed validation.
- All 24 wheel RECORD rows were checked independently: 23 URL-safe unpadded SHA-256 hashes and byte sizes, plus the blank hash/size self-entry. Metadata, pure `py3-none-any` tag, MIT license and console entry point passed.
- The sdist package bytes matched the wheel; PKG-INFO matched METADATA. Required root backend, pyproject, README and LICENSE were present. Both packaged registry copies exactly matched canonical bytes.
- Two new virtual environments had only pip before installation. Each used no system or user site packages; PYTHONPATH/PYTHONHOME were removed. Python probes used `-I -B`, and imports resolved inside the new environment.
- The wheel and actual `.tar.gz` sdist were separately installed using `--no-index --no-deps --no-build-isolation`. The sdist log proves a fresh wheel build; its SHA-256 exactly matched the release wheel. pip stored that newly built wheel in the ordinary user cache; no global package was installed.
- All 15 core modules imported while optional SDK imports were blocked. Eight optional SDK roots were absent and none was attempted: anthropic, azure, boto3, botocore, cohere, google, litellm and openai.
- Installed resource bytes matched canonical SHA-256, and the knowledge API plus installed CLI returned 58 claims / 28 techniques. Azure scope remained `Azure Standard PAYG GPT-5.6+ versus PTU-M GPT-6+; exact API and deployment eligibility`. The PTU-M GPT-6+ breakpoint threshold and warning against inferring PTU-M monetary prices from Standard PAYG examples were checked literally.
- Both `python -I -B -m cacheopt --help` and each generated `cacheopt.exe --help` returned complete help successfully.
- Actual pip uninstallation was followed by isolated probes showing absent imports, removed package directory/distribution metadata, and no remaining cacheopt console commands.
- Both release artifact hashes and the canonical registry hash were unchanged at the end.

## Reproduce and inspect

Verifier: `artifacts/followup/isolated-installs/verify_current_artifacts.py`.
Scratch and command logs: `artifacts/followup/isolated-installs/20261129T084353Z-624b88164125`.

The following list shows the actual non-probe subprocess commands. The JSON report includes the complete exact arguments for all commands, including the long inline probe programs.

```text
C:\Users\bagma\Documents\litellm-cache-optimizer\.venv\Scripts\python.exe -I -B -m venv C:\Users\bagma\Documents\litellm-cache-optimizer\artifacts\followup\isolated-installs\20261129T084353Z-624b88164125\venv-wheel
```
Exit 0; UTC `2026-11-29T08:43:53.391075+00:00` to `2026-11-29T08:43:58.292042+00:00`.

```text
C:\Users\bagma\Documents\litellm-cache-optimizer\artifacts\followup\isolated-installs\20261129T084353Z-624b88164125\venv-wheel\Scripts\python.exe -I -B -m pip --isolated install --no-index --no-deps --no-build-isolation --disable-pip-version-check C:\Users\bagma\Documents\litellm-cache-optimizer\dist\litellm_cache_optimizer-0.1.0-py3-none-any.whl
```
Exit 0; UTC `2026-11-29T08:43:58.415233+00:00` to `2026-11-29T08:43:59.165413+00:00`.

```text
C:\Users\bagma\Documents\litellm-cache-optimizer\artifacts\followup\isolated-installs\20261129T084353Z-624b88164125\venv-wheel\Scripts\python.exe -I -B -m cacheopt --help
```
Exit 0; UTC `2026-11-29T08:43:59.403633+00:00` to `2026-11-29T08:43:59.582225+00:00`.

```text
C:\Users\bagma\Documents\litellm-cache-optimizer\artifacts\followup\isolated-installs\20261129T084353Z-624b88164125\venv-wheel\Scripts\cacheopt.exe --help
```
Exit 0; UTC `2026-11-29T08:43:59.582469+00:00` to `2026-11-29T08:43:59.784543+00:00`.

```text
C:\Users\bagma\Documents\litellm-cache-optimizer\artifacts\followup\isolated-installs\20261129T084353Z-624b88164125\venv-wheel\Scripts\python.exe -I -B -m cacheopt capabilities
```
Exit 0; UTC `2026-11-29T08:43:59.784766+00:00` to `2026-11-29T08:43:59.957293+00:00`.

```text
C:\Users\bagma\Documents\litellm-cache-optimizer\artifacts\followup\isolated-installs\20261129T084353Z-624b88164125\venv-wheel\Scripts\python.exe -I -B -m pip --isolated uninstall -y --disable-pip-version-check litellm-cache-optimizer
```
Exit 0; UTC `2026-11-29T08:43:59.958095+00:00` to `2026-11-29T08:44:00.497178+00:00`.

```text
C:\Users\bagma\Documents\litellm-cache-optimizer\.venv\Scripts\python.exe -I -B -m venv C:\Users\bagma\Documents\litellm-cache-optimizer\artifacts\followup\isolated-installs\20261129T084353Z-624b88164125\venv-sdist
```
Exit 0; UTC `2026-11-29T08:44:00.629508+00:00` to `2026-11-29T08:44:04.983526+00:00`.

```text
C:\Users\bagma\Documents\litellm-cache-optimizer\artifacts\followup\isolated-installs\20261129T084353Z-624b88164125\venv-sdist\Scripts\python.exe -I -B -m pip --isolated install --no-index --no-deps --no-build-isolation --disable-pip-version-check C:\Users\bagma\Documents\litellm-cache-optimizer\dist\litellm_cache_optimizer-0.1.0.tar.gz
```
Exit 0; UTC `2026-11-29T08:44:05.108039+00:00` to `2026-11-29T08:44:06.520365+00:00`.

```text
C:\Users\bagma\Documents\litellm-cache-optimizer\artifacts\followup\isolated-installs\20261129T084353Z-624b88164125\venv-sdist\Scripts\python.exe -I -B -m cacheopt --help
```
Exit 0; UTC `2026-11-29T08:44:06.743879+00:00` to `2026-11-29T08:44:06.912362+00:00`.

```text
C:\Users\bagma\Documents\litellm-cache-optimizer\artifacts\followup\isolated-installs\20261129T084353Z-624b88164125\venv-sdist\Scripts\cacheopt.exe --help
```
Exit 0; UTC `2026-11-29T08:44:06.912724+00:00` to `2026-11-29T08:44:07.127854+00:00`.

```text
C:\Users\bagma\Documents\litellm-cache-optimizer\artifacts\followup\isolated-installs\20261129T084353Z-624b88164125\venv-sdist\Scripts\python.exe -I -B -m cacheopt capabilities
```
Exit 0; UTC `2026-11-29T08:44:07.128094+00:00` to `2026-11-29T08:44:07.310704+00:00`.

```text
C:\Users\bagma\Documents\litellm-cache-optimizer\artifacts\followup\isolated-installs\20261129T084353Z-624b88164125\venv-sdist\Scripts\python.exe -I -B -m pip --isolated uninstall -y --disable-pip-version-check litellm-cache-optimizer
```
Exit 0; UTC `2026-11-29T08:44:07.311475+00:00` to `2026-11-29T08:44:07.862775+00:00`.

## Limits

Only the available Windows/Python 3.14 runtime was executed. Azure scope parity verifies shipped documentary text and is not a provider experiment. No optional SDK integration compatibility, provider calls or paid calls were tested. No source, knowledge, generated output or configuration was changed; no broad tests or global package installations were run. The ordinary pip user cache received the newly built sdist wheel, as disclosed above.
