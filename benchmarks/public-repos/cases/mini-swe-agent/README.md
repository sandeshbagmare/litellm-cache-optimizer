# mini-swe-agent: Python-binding cache policy and stable tool-result representation

As of **2026-11-29**. Upstream: [SWE-agent/mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent), MIT license, pinned commit **04d809ceab9df28f9adaed044884180159172930**. See `UPSTREAM_LICENSE.txt`.

This is an **agent-assisted source optimization**, not an automatic cacheopt CLI transformation. The main `mini.py` CLI already uses the existing `get_model` factory. Its small `hello_world.main` Python-binding example directly constructs `LitellmModel`, bypassing the factory's Anthropic cache policy. The candidate uses that factory, then preserves the string representation of tool-result content while applying the existing message-level cache marker. It removes the now-redundant trailing tool branch. No prompt wording, tool definitions, task, action sequence, or output text is changed.

## What was measured

The actual upstream `hello_world.main`, `DefaultAgent`, `LocalEnvironment`, `LitellmModel.query`, and installed LiteLLM **1.111.1** Anthropic adapter run in both variants. Only the final HTTP transport is mocked. The transport supplies three canned tool actions: two harmless echo commands and submission. Sockets are blocked while the agent runs. Model account credentials are excluded from child environments; dummy keys and an explicit loopback endpoint are used.

| Offline construction measurement | Baseline | Candidate |
| --- | ---: | ---: |
| Actual agent-loop requests | 3 | 3 |
| Requests with an explicit marker in the final provider JSON | 0 | 3 |
| Message-text UTF-8 bytes through those final markers, summed across calls | 0 | 8,822 |
| Text bytes in requests 1 / 2 / 3 | 2,878 / 2,941 / 3,003 | 2,878 / 2,941 / 3,003 |

All **3/3** paired final provider JSON bodies are identical after recursively removing **only** `cache_control`. The comparator preserves dictionary order, list order, all other fields, all text, tool schema, tool arguments, role order and model settings. Each marker is asserted to be on the final content block of the final provider message. Public results contain hashes and marker paths; full prompt/request traces remain in ignored artifacts.

**These are not cached tokens, cache hits, cost savings, or latency improvements.** The small official hello-world prompt was not padded, and its provider minimum eligibility remains unmeasured. No real provider call was made. Model answer-quality change is also unmeasured: canned tool replies cannot establish learned-model quality. The mocked `completion_cost=0.001` exists only to let upstream loop bookkeeping run and is never used as a price or saving.

## Tests and limitations

- Baseline: 17 existing model/cache tests passed. The missing-marker guard failed while the non-Anthropic control passed; the new tool-content-shape guard separately failed against the original helper.
- Candidate: **20 unique tests passed**, consisting of the same 17 upstream tests and 3 added regression cases. The standalone candidate guard rerun is the same 3 tests and must not be added again to that count.
- Coverage in the existing pytest-cov format: `hello_world.py` **17/18 statements, 94.44%**; `cache_control.py` **30/37 statements, 81.08%**. No new coverage threshold was imposed.
- The original upstream hello-world fixture test was run explicitly on both variants: **1 failed on each**. That test replaces all of `os.environ` with only `MSWEA_MODEL_NAME`; on this Windows runner the shell reports that neither `%ComSpec%` nor `%SystemRoot%` is set, then the deterministic response fixture exhausts with `IndexError`. Its expected output was not changed.
- The actual `cacheopt audit` scanned 120 Python files and found 3 dynamic call sites with 3 unresolved “Request cannot be fully reconstructed” findings. The audited baseline included the newly added guard file before optimization edits. Agent source inspection and runtime capture supplied the missing context; the audit did not automatically discover or apply this patch.
- No service cache creation/read, expiry, routing, streaming, multimodal behavior, tenant sharing, or end-to-end generated-answer quality was measured. The optimization remains **unverified for live cache improvement and quality change**.

## Reproduce from a fresh clone

From the optimizer repository root in PowerShell, choose fresh paths. Do not reuse a previously modified checkout as a baseline.

```powershell
$case = (Resolve-Path benchmarks/public-repos/cases/mini-swe-agent).Path
$run = Join-Path (Get-Location) artifacts/public-repo-benchmarks/mini-swe-agent-rerun
New-Item -ItemType Directory -Force $run | Out-Null
git clone https://github.com/SWE-agent/mini-swe-agent.git "$run/repo"
git -C "$run/repo" checkout --detach 04d809ceab9df28f9adaed044884180159172930
python -m venv --system-site-packages "$run/venv"
$py = "$run/venv/Scripts/python.exe"
& $py -m pip install "litellm==1.111.1" "libcst==1.9.0" "typer==0.29.3" pytest pytest-cov pydantic pyyaml jinja2 rich python-dotenv platformdirs tenacity requests
Copy-Item "$case/test_hello_world_cache_boundary.py" "$run/repo/tests/run/test_hello_world_cache_boundary.py"
python "$case/run.py" --repo "$run/repo" --python $py --variant baseline --output-dir $run
& $py "$case/apply_candidate.py" "$run/repo"
python "$case/run.py" --repo "$run/repo" --python $py --variant candidate --output-dir $run
python "$case/verify.py" --baseline "$run/baseline.json" --candidate "$run/candidate.json" --output "$run/comparison.json"
```

`run.py` deliberately accepts only the two identified baseline guard failures, checks JUnit records for those failures, clears the current trace path before replay, and rejects unexpected errors. It may fetch public tokenizer assets before the model-request network lock. It never calls a real model. The candidate applies via LibCST, preserves formatting and is idempotent. `candidate.patch` contains the same source changes and guard tests for review; do not apply that full patch after manually copying the guard, because the new test file already exists.

Results: `report.json` and `comparison.json` (the latter is generated into your ignored output directory). Raw traces, subprocess logs, JUnit and coverage JSON stay outside the public case directory.

## Primary source provenance

All retrieved **2026-11-29**, high confidence for code behavior only:

- [Original hello-world construction](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/run/hello_world.py)
- [Direct model defaults and LiteLLM boundary](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/models/litellm_model.py)
- [Existing factory cache-policy selection](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/models/__init__.py)
- [Original tool-result marker helper](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/models/utils/cache_control.py)
- [Main CLI already uses the factory](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/run/mini.py)
- [Upstream license](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/LICENSE.md)

