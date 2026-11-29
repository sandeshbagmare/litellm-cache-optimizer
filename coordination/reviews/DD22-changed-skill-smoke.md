# DD22 changed generated guidance smoke

Public path redaction: absolute local directory prefixes below are rendered as `[repository root]` and `[temporary smoke directory]`. Argument suffixes, flags, evidence digests and recorded outcomes are unchanged. This redaction is not a new execution.

Checked at: `2026-11-29T21:07:10.346720+00:00`.

## Scope and outcome

Fresh, scoped execution of the optional adjacent-request analyzer in `plugin/skills/cacheopt-regression/SKILL.md` procedure step 2, plus source inspection of the authorized-runner handoff in both generated auditor adapters. This is not a rerun of the earlier ten-skill host stage.

**Observed result:** all four analyzer invocations matched the documented exit semantics: passing share exited 0, below threshold exited 1, missing counts exited 2, and zero prompt tokens exited 2. Six synthetic value/private-label/path/request-label canaries were absent from every analyzer stdout and stderr. All five files in the disposable fixture target retained their original SHA-256 digest; no files were added there.

The two auditor adapter source checks passed. Native client loading, native role/tool enforcement, execution of `cacheopt audit`, and live source review are **not_run**. Inspecting generated frontmatter and prose does not establish native host execution.

## Execution environment and exact invocations

Repository/cwd: `[repository root]`.

Python: `[repository root]\.venv\Scripts\python.exe`; `3.14.8 (tags/v3.14.8:8e6e75d, Sep 30 2026, 18:19:33) [MSC v.1944 64 bit (AMD64)]`.

The existing `.venv` interpreter was used. The only new repository artifact produced by this smoke work is this review file. Synthetic inputs and captured outputs are outside the repository, with outputs outside the fixture target:

- Fixture target: `[temporary smoke directory]\fixture-target`.
- Output directory: `[temporary smoke directory]\run`.
- Execution evidence: `[temporary smoke directory]\run\execution-evidence.json`.
- Execution-evidence SHA-256: `46562c2e344b2dc3a64d9d59ef5b5308bac485e106488b4c83135313fc826117`.

The analyzer processes were launched with Python `subprocess.run` using separate argv elements, `cwd` set to the repository, `capture_output=True`, UTF-8 text decoding, and a 30-second per-process timeout. The following PowerShell forms reproduce the exact executable and argv (stdout was captured by the harness, not redirected by the shell):

```powershell
Set-Location -LiteralPath '[repository root]'
$env:PYTHONPATH='src'
$env:PYTHONDONTWRITEBYTECODE='1'
& '[repository root]\.venv\Scripts\python.exe' -m cacheopt prefix analyze '[temporary smoke directory]\fixture-target\passing.json' --minimum-stable-token-share 0.75
& '[repository root]\.venv\Scripts\python.exe' -m cacheopt prefix analyze '[temporary smoke directory]\fixture-target\below-threshold.json' --minimum-stable-token-share 0.75
& '[repository root]\.venv\Scripts\python.exe' -m cacheopt prefix analyze '[temporary smoke directory]\fixture-target\missing-counts.json' --minimum-stable-token-share 0.75
& '[repository root]\.venv\Scripts\python.exe' -m cacheopt prefix analyze '[temporary smoke directory]\fixture-target\zero-tokens.json' --minimum-stable-token-share 0.75
```

## Synthetic fixture construction

Each input is a two-record JSON array. Each record contains a `segments` array: an identical `system` segment at `/system`, followed by a segment with a nonallowlisted synthetic private name/path and a value that differs between the two records. A private top-level request label is also supplied. Stable and dynamic values contain distinct synthetic canaries; the stable value also contains a Unicode character. JSON was written as UTF-8 without BOM, using `ensure_ascii=False`, sorted keys, compact separators, and one final newline.

Canary literal strings are intentionally omitted from this report and the sanitized execution evidence. They remain only in disposable input files. Before/after digests identify the exact tested bytes.

| Case | Declared current stable/dynamic tokens | Threshold | Observed current total | Observed share | Observed status / process exit |
| --- | --- | --- | --- | --- | --- |
| passing | 80 / 20 | 0.75 | `100` | `0.8` | `pass` / `0` |
| below-threshold | 60 / 40 | 0.75 | `100` | `0.6` | `fail` / `1` |
| missing-counts | 80 / omitted | 0.75 | `null` | `null` | `inconclusive` / `2` |
| zero-tokens | 0 / 0 | 0.75 | `0` | `null` | `inconclusive` / `2` |

The missing-counts case omits `token_count` only from the second record's dynamic segment; it reports `token_counts_not_supplied_for_required_segments`. The zero-tokens case supplies explicit zero counts for both segments in both records; it reports `zero_prompt_tokens`. Both report `cacheable_token_share: null` and `passed: false`, rather than treating unknown/zero denominators as a passing share.

Every result had one adjacent comparison, one common segment, `first_divergent_segment: {"index": 1, "label": "segment"}` with no private structural path, 97 stable-segment projection bytes, and 199 longest-common-prefix projection bytes. These are deterministic JSON projection measurements, not wire bytes or provider-token measurements. All stderr captures were empty.

## Content digests and immutability

All digests below are SHA-256 over file bytes. The reviewed guidance and supporting implementation files were hashed immediately before and after the four invocations; all six hashes remained equal during this run.

| Reviewed/supporting file | SHA-256 before = after |
| --- | --- |
| `plugin/skills/cacheopt-regression/SKILL.md` | `f8c3dabc2ea325bd0c6b9a1e3d8da73dd165c57b85c649e4a7e2681a19e27c13` |
| `plugin/agents/cacheopt-auditor.md` | `dcdaf16b114ca29ba36dc7db90043f5174dc74135dff9147a1882da947a8b105` |
| `plugin/com.github.copilot/agents/cacheopt-auditor.agent.md` | `a6b71c31873548e3e784e7551699d4770c27a321db9012858d595e2fd6acc718` |
| `src/cacheopt/prefix.py` | `047f3bace572228e23a45d616271519d7fc5d7148527894aa5eb3e7f91124075` |
| `src/cacheopt/cli.py` | `eb1797090272af152e3904e41da8c554745c5552091b4153e34dd1297c4a0f1c` |
| `tests/test_prefix.py` | `cf0e57875eeaea5cde7261c4f3866b755cd77445657f4d8d7da30aa24bb2d13e` |

| Fixture target file | SHA-256 before = after |
| --- | --- |
| `below-threshold.json` | `a8ff86f08dc5e56e36dddf2db42c178002fb74b704d520e8101bb751cdaf8c38` |
| `missing-counts.json` | `d4b1edf8c500e1c6f425fd7f9a7a2f99863e070e2937f46ead4d47dd92033777` |
| `passing.json` | `6d6335becf282fdaa8cc5076d19c3ee331aea231fd73dbc88262e5fba514e94a` |
| `README.txt` | `c65f218b2baa08ef30232a6c0ccfee1884bce06579195f5431900dc8961a051c` |
| `zero-tokens.json` | `591830b178772e242645ac545fd6657fda6de2ae1881d75683202c00c1546877` |

| Captured analyzer report | SHA-256 |
| --- | --- |
| `passing.report.json` | `2e167d4f923eff35dbcaacb53a95d4e3f87d85aadb999a71fccaca318987b514` |
| `below-threshold.report.json` | `b64a3c0f0af15f7e3babddfb1aabe28345cf5455c64029412eae7de85f9868ad` |
| `missing-counts.report.json` | `e68fc86ae40390ee001bdd167039f84c07ccfcbaff2dd5d5d8cb3d2843747a6d` |
| `zero-tokens.report.json` | `7c7988e696ce792192d07ef6b7e0fa8d64519bf364e9e100d0ab45caf47d6a7a` |

All four empty stderr files have SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

## Fresh checks performed

- 56 analyzer assertions passed across the four fresh subprocesses: actual exit; report/process exit agreement; aggregate status and `passed`; comparison count/status; common-segment count; exact share/status/counts; sanitized divergence; no canary in stdout/stderr; empty stderr.
- Complete recursive fixture-target file-name/digest manifests were equal before and after, including the inert marker file. Inputs were not overwritten and the target gained no files.
- All six reviewed/supporting file digests were unchanged during the smoke run.
- 16 generated auditor source assertions passed across the two adapters.

## Auditor restricted-role handoff

| Adapter | Exact declared tools | Source result | Native host execution |
| --- | --- | --- | --- |
| `plugin/agents/cacheopt-auditor.md` | `tools: "Read, Grep, Glob, WebFetch, WebSearch"` | pass | not_run |
| `plugin/com.github.copilot/agents/cacheopt-auditor.agent.md` | `tools: ["read", "search", "web"]` | pass | not_run |

Both generated procedures explicitly say not to import or execute target code; require an authorized runner to execute `cacheopt audit ./target --output ./run/audit.json` with output outside target; require the exact command and paths to be handed off when execution tools are unavailable; and require `not_run` until actual artifacts return. Both forbid inferring execution from a proposed command. Their verification sections distinguish source/structural checks from native client loading and live source review. Both also state that shell-capable roles can write and prose/tool labels are not a security sandbox.

Concrete handoff for this disposable target (recorded only, **not executed**):

```powershell
Set-Location -LiteralPath '[repository root]'
$env:PYTHONPATH='src'
& '[repository root]\.venv\Scripts\python.exe' -m cacheopt audit '[temporary smoke directory]\fixture-target' --output '[temporary smoke directory]\run\audit.json'
```

Expected artifact: `[temporary smoke directory]\run\audit.json`. Current audit-execution status: `not_run`; no audit artifact was fabricated. A later authorized runner must return the actual artifact and exit code before this status changes. The declared restricted-role tool lists contain no shell/terminal execution tool, but no native client was launched here to validate whether a host loads or enforces those declarations.

## Limits and omitted operations

- Scope is the changed optional prefix-analyzer instruction and auditor handoff wording only. This is synthetic local CLI execution plus generated-source inspection; it is not native host integration evidence.
- No snapshot/key generation, baseline creation/approval, automatic approval, provider call, paid/live benchmark, network source verification, new dependency, root code edit, generated-file edit, or commit was performed by this smoke work.
- No live provider/public claim was selected or relied on. This run does not provide provider eligibility, provider cache-hit/write, wire-prefix, cost, latency, source-freshness, or application-quality evidence. Any later provider-specific use must perform its applicable source verification.
- The full test suite and old ten-skill host stage were not rerun; the four listed CLI processes are the fresh execution evidence for this scoped request. No target application code was imported or executed.
- Temporary inputs/outputs are disposable local artifacts and may be cleaned later. This report preserves exact invocations, fixture construction, sanitized results, and content digests; it does not embed synthetic private canary literals.
