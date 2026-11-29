# smolagents independent native-agent review

Reviewer: `/root/public_repo_benchmarks/smolagents_independent`  
Reviewed: 2026-11-29  
Scope: independent source inspection, local execution, request checks, and final publication parity. No product or upstream source edits.

**What this change does:** The case enables an existing LiteLLM configuration option through the pinned smolagents `LiteLLMModel`. The real `CodeAgent` and installed adapter deliver one system checkpoint to an actual loopback HTTP receiver. This establishes configuration propagation and preserved request content; provider cache improvement and model answer quality remain unmeasured.

**Verdict: Ship as a bounded offline configuration benchmark.** No unresolved defect was found in the inspected configuration/request path. This is not approval of a provider-performance or answer-quality claim.

## Source and execution boundary

- Upstream is `huggingface/smolagents`, origin `https://github.com/huggingface/smolagents`, at full commit `474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2`. The checkout's `LICENSE` is Apache-2.0. `git status --porcelain=v1 --untracked-files=all` was empty and `git diff --exit-code --stat` returned 0, including the final read-back.
- Runtime was Python 3.14.8 on Windows 11, smolagents 1.27.0.dev0 and LiteLLM 1.111.1. Runtime module inspection and the editable installation metadata point to the inspected checkout's `src/smolagents`; the adapter is the real installed LiteLLM package.
- Native path inspected: `CodeAgent.run` / `_run_stream` / `_step_stream` in `src/smolagents/agents.py`, then `Model._prepare_completion_kwargs` and `LiteLLMModel.generate` in `src/smolagents/models.py`. The latter calls `self.retryer(self.client.completion, **completion_kwargs)`. LiteLLM's installed injection hook copies and marks the system message; its Anthropic transformation preserves that marker and its synchronous handler performs the HTTP POST.
- There is no AST-extracted request builder, substitute `CodeAgent`, mocked `LiteLLMModel`, or mocked `litellm.completion` in this case. The substitution is the deterministic response returned by the loopback server after the request reaches the final HTTP boundary. Socket guarding in the independent runner restricts destinations; it does not replace request construction or HTTP transport.
- The candidate is exactly `cache_control_injection_points=[{"location":"message","role":"system"}]`. Both arms otherwise use the same model identifier, generation settings, native template, and tasks. No upstream patch, prompt padding, or source transformation is applied. The third arm deliberately removes the option with upstream `REMOVE_PARAMETER`.

Primary source identifiers, inspected on 2026-11-29 with high confidence for this installed and executed path:

| Source | Primary URL | Inspected portion |
| --- | --- | --- |
| Native model | https://github.com/huggingface/smolagents/blob/474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2/src/smolagents/models.py | Lines 518–567 and 1271–1336: kwargs preparation, removal sentinel, installed client, real completion call |
| Native agent | https://github.com/huggingface/smolagents/blob/474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2/src/smolagents/agents.py | Native run/memory path and lines 1640–1766: generation, parsing, Python execution, final answer |
| Adapter injection | https://github.com/BerriAI/litellm/blob/v1.111.1/litellm/integrations/anthropic_cache_control_hook.py | Installed package implementation: copied messages, system-role selection, ephemeral marker |
| Adapter HTTP boundary | https://github.com/BerriAI/litellm/blob/v1.111.1/litellm/llms/anthropic/chat/handler.py | Installed package lines 609–666: transformation and synchronous HTTP POST |
| Upstream license | https://github.com/huggingface/smolagents/blob/474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2/LICENSE | Preserved Apache License 2.0 |

The installed files and pinned checkout are the decisive source evidence. No provider service was contacted to verify its acceptance, minimum length, cache reuse, or pricing.

## Independent execution and observations

From the optimizer repository root, the actual independent command was:

```powershell
& artifacts/public-repo-benchmarks/smolagents/venv/Scripts/python.exe artifacts/public-repo-benchmarks/smolagents/independent-review/review_runner.py
```

The ignored runner invoked pytest in process for `benchmarks/public-repos/cases/smolagents/test_case.py` with `-q -p no:cacheprovider -p no:cov` and an independent JUnit output. Result: **7 passed, 0 failed, 0 errors, 0 skipped** in 9.92 seconds. It then ran `benchmark.py` through its actual CLI entry point with output under `independent-review/run/`, including the pinned-import SHA check. Neither timing is a provider latency measurement.

Each execution made six baseline, six candidate, and six stripped-parameter-fault requests. The test execution and separate capture together produced **36 loopback socket connections and zero non-loopback connection attempts** under a guard blocking all non-loopback destinations. Paid/provider model calls: **0**. The independent capture contains **18** final parsed HTTP request bodies, each delivered to `/v1/messages`.

The reviewer independently checked 13 predicates in `verification.json` and four additional post-capture predicates in `extra-verification.json`; all 17 passed. They include:

- Equal request counts and exact paired parsed-body equality after removing only `cache_control`, with generation parameters and model route fixed.
- Exactly one `{"type":"ephemeral"}` checkpoint on the candidate's final system block, none on dynamic messages, and no markers in baseline or fault requests.
- Fault requests equal baseline requests including all marker fields; removing the option therefore removes the delivered checkpoint.
- Three distinct dynamic task-message bodies, each repeated twice, with every declared task preserved once and in order in each arm. Each run starts fresh agent memory.
- Recomputed UTF-8 prefix sizes/hashes and system-text sizes match the reported metrics. Adding a timestamp to the system prefix deliberately changes the exact projection and is rejected by the equality check.
- No HTTP `tools` array is present in this workload. No model answer, token count, or synthetic fixture usage is converted into provider evidence.

| Offline observation | Baseline | Candidate | Stripped fault |
| --- | ---: | ---: | ---: |
| Captured HTTP requests | 6 | 6 | 6 |
| System checkpoints per request | 0 | 1 | 0 |
| Requests with a system checkpoint | 0/6 | 6/6 | 0/6 |
| Marker-covered system text, UTF-8 bytes/request | 0 | 8,480 | 0 |
| Marker-stripped tools/system JSON projection, bytes/request | 8,759 | 8,759 | 8,759 |
| Unique projection fingerprints | 1 | 1 | 1 |

The projection is `json.dumps({"tools": body.get("tools", []), "system": system_without_cache_control}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")`, preserving existing list order and dictionary insertion order. Recursive stripping removes only the `cache_control` keys. Its SHA-256 is `930eca86efcb3350169d2a8adf6cdb218a2ed48d0fb51d1412be98cd1b431bec`. The separate 8,480-byte measure sums actual UTF-8 `system[*].text` behind the final system checkpoint in these captured requests. Neither measure is provider serialization, token eligibility, cached content, or cache reuse. Prefix stability was already equal; it did not improve.

## Final publication checks and resolved findings

The reviewer requested three reporting corrections: exact upstream test selectors, explicit absent provider write/uncached/savings measurements, and a clear statement that no nonempty HTTP tool schema was exercised. All three are now present in the [case report](../cases/smolagents/REPORT.md), [result record](../cases/smolagents/results.json), and relevant null-field assertions.

The fresh independent seven-test run preceded this final metadata-only addition. The final changes add null measurement fields/reason and assertions for those fields; they do not change the agent, tasks, request construction, or projection. After the change, the reviewer evaluated the current `_metrics` against the saved independent wire bodies with **all network disabled** and checked the final published JSON: **11/11 metadata/parity predicates passed**, including unchanged prior metrics, explicit nulls, the reason, and final source hashes. No unchanged upstream stage was rerun. The owner's later final wire file is byte-identical to the independent capture. The owner's final seven-test log and JUnit were inspected separately: **7 passed**, including the added null assertions.

A publication-parity check made while the owner was refreshing the report correctly rejected temporarily stale JSON/hashes. That state is retained in ignored `metadata-verification-before-publication.json`; the final `metadata-verification.json` passes all 11 checks. No stale record is approved here.

Final inspected Python file SHA-256 values:

| Case file | SHA-256 |
| --- | --- |
| `benchmark.py` | `3b4420720749fe7f776b3bc410988e7e8e140ee9ddbeffa75fd9d9104ee32d66` |
| `configured_model.py` | `6a513cb1fe08f19525a5e9270a41b0b455f7205bfc70d7846df9408ef5d95345` |
| `test_case.py` | `75d6f52a7ca5451435fe94cfd80ea467d04c437a487ae97f0105435278f6f7d4` |

The final result record hash is `abec9c8b10337dcea194e395b3fc15035e5e03d4d166ddf27bf13ad74c4b4d22`. The independent and final owner wire-file hash is `f509d006dce90cacd1c61cc3f4595a7fd095392c4adff60f32246e244783aced`. The original independent result hash is `643a29de34504a51619e92367654a262640fd47bd05a680c74a2cca601d788a1`; it intentionally predates the additional null metadata.

## Upstream tests and coverage limits

Upstream logs/JUnit were inspected, not independently rerun by this reviewer. The exact commands are preserved below so their scope cannot be mistaken for the whole upstream module or suite. Both used `LITELLM_LOCAL_MODEL_COST_MAP=True` and `LITELLM_TELEMETRY=False`.

Initial broader selection, working directory `artifacts/public-repo-benchmarks/smolagents`:

```powershell
& venv/Scripts/python.exe -m pytest repo/tests/test_models.py::TestModel repo/tests/test_models.py::TestLiteLLMModel::test_passing_flatten_messages -q -p no:cacheprovider --junitxml=upstream-junit.xml
```

Observed: **27 passed, 2 skipped, 1 failed, 1 setup error**. The failure is the absent optional local Transformers dependencies (first missing import: `torch`); the error is missing `shared_datadir` from the optional test fixture dependency. These are retained, not converted into passes.

Subsequent focused selection, working directory optimizer repository root:

```powershell
& artifacts/public-repo-benchmarks/smolagents/venv/Scripts/python.exe -m pytest artifacts/public-repo-benchmarks/smolagents/repo/tests/test_models.py::TestModel artifacts/public-repo-benchmarks/smolagents/repo/tests/test_models.py::TestLiteLLMModel::test_passing_flatten_messages -k 'not transformers' -q -p no:cacheprovider --junitxml=artifacts/public-repo-benchmarks/smolagents/upstream-scoped-junit.xml
```

Observed: **27 passed, 2 skipped, 2 deselected**. The skipped MLX cases require macOS; the two deselected cases are local Transformers paths. Other test classes, other modules, optional integrations, live models, and the upstream full suite are not covered by these commands.

The final owner coverage JSON was read: configuration helper **7/7 statements**; benchmark harness **89/105**; case-directory total **133/149 (89.26%)**, including test statements. This reviewer did not independently measure coverage. Those figures are not upstream coverage. The reviewed static audit has **82 inventoried files, 0 resolved call sites, 0 findings**; it did not automatically discover or apply the configuration. No product change was made to hide that limitation.

## Evidence storage and unavailable measurements

Only this review file was written to tracked output by this reviewer. Raw prompts/request bodies, execution logs, reviewer runner, dependency freeze, JUnit, and intermediate checks remain under ignored artifacts. Relevant root-relative paths:

- `artifacts/public-repo-benchmarks/smolagents/independent-review/review_runner.py`
- `artifacts/public-repo-benchmarks/smolagents/independent-review/case-tests.log` and `case-junit.xml`
- `artifacts/public-repo-benchmarks/smolagents/independent-review/run/wire.json` and `run/results.json`
- `artifacts/public-repo-benchmarks/smolagents/independent-review/verification.json`, `extra-verification.json`, and `metadata-verification.json`
- `artifacts/public-repo-benchmarks/smolagents/requirements-lock.txt`, `final-coverage.json`, and the two upstream JUnit/log pairs

`CodeAgent(tools=[])` exercises the real Python/final-answer lifecycle, with the built-in final-answer function described in its native prompt. It does **not** establish preservation or ordering of a nonempty API tool-schema list, multi-step tool behavior, streaming, errors, other providers, or other models. The same configured model is reused across the workload without accumulating duplicate markers, but no source transformation/idempotence claim is needed for a configuration-only candidate. Fresh per-task agents isolate memory; arbitrary caller-owned input mutation is not independently tested.

```json
{
  "paid_provider_calls": 0,
  "provider_cached_tokens": null,
  "provider_cache_write_tokens": null,
  "provider_uncached_tokens": null,
  "provider_cache_hit_rate": null,
  "provider_cost_usd": null,
  "provider_savings_usd": null,
  "provider_latency_ms": null,
  "model_answer_quality_change": null,
  "unavailable_reason": "Only deterministic loopback responses were used; no provider account, real provider usage, or target-model answer evaluation was available."
}
```

**Not checked:** real provider cache reads/writes/hits, token minima, costs/savings, latency, expiry, provider request acceptance, or model answer quality. Native-agent review and canned final-answer equality do not measure those outcomes.
