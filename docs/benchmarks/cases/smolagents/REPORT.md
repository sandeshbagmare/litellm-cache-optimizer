# smolagents: native system checkpoint configuration

As of **2026-11-29**. Upstream: [huggingface/smolagents](https://github.com/huggingface/smolagents), pinned to [`474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2`](https://github.com/huggingface/smolagents/tree/474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2), Apache-2.0. Installed source version: `1.27.0.dev0`; installed LiteLLM: `1.111.1`; Python `3.14.8` on Windows 11.

## What changed

This is an **opt-in configuration improvement**, not a defect claim about every smolagents deployment. Its existing `LiteLLMModel` accepts arbitrary completion kwargs and sends them through its request builder. The candidate enables the native LiteLLM option below for the Anthropic route used in this benchmark. No upstream source file, prompt wording, tool order, task, generation setting, or model identifier changed between the two arms. No patch to the upstream library was needed.

```python
cache_control_injection_points = [{"location": "message", "role": "system"}]
```

The implementation is in `configured_model.py`; remove that one option to return to the baseline. The baseline uses this same public library on the same route without the option. It is not a claim that an unrelated production deployment has identical defaults or traffic.

Evidence: pinned [`Model._prepare_completion_kwargs`](https://github.com/huggingface/smolagents/blob/474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2/src/smolagents/models.py#L518-L569), [`LiteLLMModel.generate`](https://github.com/huggingface/smolagents/blob/474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2/src/smolagents/models.py#L1293-L1336), [LiteLLM's official injection guide](https://docs.litellm.ai/docs/tutorials/prompt_caching), and its [v1.111.1 injection implementation](https://github.com/BerriAI/litellm/blob/v1.111.1/litellm/integrations/anthropic_cache_control_hook.py). Retrieved 2026-11-29. Confidence is high for this installed, executed path; provider service results are unverified.

## Method and measured result

The harness runs the actual upstream `CodeAgent`, its unchanged native system template, its local Python execution/final-answer lifecycle, actual `LiteLLMModel`, actual LiteLLM provider translation, and an actual loopback HTTP server implementing a deterministic Anthropic-shaped fixture. It does not reconstruct or reimplement the request builder. Three public test tasks run twice in each arm, with fresh agent memory each time. No artificial prompt padding is added. The fixture returns canned Python that calls the agent's final-answer function; those answers test control flow only. `CodeAgent(tools=[])` uses its built-in final-answer function in the native prompt; **no nonempty HTTP tool-schema list is tested in this case**.

| Offline wire observation | Baseline | Candidate |
| --- | ---: | ---: |
| Actual HTTP requests | 6 | 6 |
| Requests with one system checkpoint | 0/6 | 6/6 |
| Marker-covered system text, UTF-8 bytes/request | 0 | 8,480 |
| Native system text changed | 0 bytes | 0 bytes |
| Unique tools/system projection fingerprints | 1 | 1 |
| Non-marker body-field mismatches across paired arms | 0 | 0 |
| Real provider calls | 0 | 0 |
| Real cached-token, cache-hit, latency, cost, quality measurements | unavailable | unavailable |

The marker-covered byte number counts actual `system[*].text` UTF-8 content through the marked system block. It is **not** a token count or a measured eligible/cache-hit byte count. A separate compact JSON projection of `tools` followed by unmarked `system` is **8,759 bytes**, SHA-256 `930eca86efcb3350169d2a8adf6cdb218a2ed48d0fb51d1412be98cd1b431bec`. That projection defines this benchmark's fingerprint only, not the provider's serialization or tokenizer. Baseline and candidate are already equally stable. The measured change is the delivered checkpoint and its text coverage, not improved prefix stability or a measured cache-hit gain.

The provider documents prefix order as tools, system, messages in its [official caching guide](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), retrieved 2026-11-29. No provider minimum-length or pricing claim is inferred from local bytes. A real provider account was not supplied. **This optimization remains unverified for cache improvement and model quality**, because the required real cache and quality measurements are absent.

All eight request invariants passed: equal counts; exact body equality after removing only `cache_control`; exact projected prefix equality; equal canned final-answer execution; exactly one candidate system checkpoint; no checkpoint on the dynamic task; deliberately stripped parameter detected; actual Anthropic message paths observed. A third arm removes the option using upstream's existing `REMOVE_PARAMETER`; all six requests lose the marker. The guard test catches that fault.

## What the optimizer did and did not automate

The shipped `cacheopt audit` was run against the pinned checkout: **82 inventoried files, 0 resolved call sites, 0 findings**. The wrapper invokes `self.retryer(self.client.completion, **completion_kwargs)`, which this static scanner does not resolve. Source inspection and the runtime experiment discovered and verified this configuration opportunity. The CLI did not automatically detect or apply it. No product code was changed to conceal this limitation.

## Tests and validation

- Case suite: **7 passed**, including the stripped-parameter fault, marker location, byte invariants, stable prefix, unchanged task/tool lifecycle, and prevention of synthetic usage becoming provider measurements.
- Upstream focused suite: **27 passed, 2 skipped, 2 deselected**. The two deselected cases exercise optional local Transformers paths unrelated to this configuration.
- The first broader upstream attempt is retained honestly: **27 passed, 2 skipped, 1 failed, 1 setup error**. Causes were absent optional `torch`/`transformers` dependencies and the absent optional `pytest-datadir` fixture. No upstream test or source was edited to hide these results. The optional model-download cases were excluded from the subsequent focused SDK unit run.
- Ruff and format checks passed for the three benchmark Python files. Strict mypy passed for `configured_model.py` and `benchmark.py` using `--follow-imports=skip --ignore-missing-imports` because optional third-party packages are isolated in the case virtual environment. This is not a strict type-check claim about smolagents or LiteLLM.
- Candidate configuration helper coverage: **7/7 statements, 100%**. Final case-directory coverage is **133/149 statements, 89.26%**, including test statements; the harness alone is **89/105 statements, 84.76%**, with its CLI branch separately exercised by the standalone command. This is not upstream source coverage.
- The upstream checkout remained byte-unmodified. Independent reviewers rerun the actual code and publish their own reports beside this file or under `benchmarks/public-repos/reviews/`.

Exact upstream selections (these do **not** run all of `test_models.py`), with `LITELLM_LOCAL_MODEL_COST_MAP=True` and `LITELLM_TELEMETRY=False`:

```powershell
# Initial broader selection; working directory artifacts/public-repo-benchmarks/smolagents:
& venv/Scripts/python.exe -m pytest repo/tests/test_models.py::TestModel repo/tests/test_models.py::TestLiteLLMModel::test_passing_flatten_messages -q -p no:cacheprovider --junitxml=upstream-junit.xml
# Subsequent focused selection; working directory optimizer repository root:
& artifacts/public-repo-benchmarks/smolagents/venv/Scripts/python.exe -m pytest artifacts/public-repo-benchmarks/smolagents/repo/tests/test_models.py::TestModel artifacts/public-repo-benchmarks/smolagents/repo/tests/test_models.py::TestLiteLLMModel::test_passing_flatten_messages -k 'not transformers' -q -p no:cacheprovider --junitxml=artifacts/public-repo-benchmarks/smolagents/upstream-scoped-junit.xml
```

Raw wire payloads, dependency lock, JUnit, coverage, and logs remain only under ignored `artifacts/public-repo-benchmarks/smolagents/`. Tracked output publishes only metrics, hashes, configuration, sources, and limitations.

## Reproduce offline

From the optimizer repository root, in PowerShell:

```powershell
git clone https://github.com/huggingface/smolagents artifacts/public-repo-benchmarks/smolagents/repo
git -C artifacts/public-repo-benchmarks/smolagents/repo checkout 474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2
python -m venv artifacts/public-repo-benchmarks/smolagents/venv
& artifacts/public-repo-benchmarks/smolagents/venv/Scripts/python.exe -m pip install -e 'artifacts/public-repo-benchmarks/smolagents/repo[litellm]' 'litellm==1.111.1' 'pytest==9.2.0' 'pytest-cov==7.1.0' 'ruff==0.17.6'
& artifacts/public-repo-benchmarks/smolagents/venv/Scripts/python.exe benchmarks/public-repos/cases/smolagents/benchmark.py --output artifacts/public-repo-benchmarks/smolagents/reproduced
$env:COVERAGE_FILE = "$PWD/artifacts/public-repo-benchmarks/smolagents/.coverage-reproduced"
& artifacts/public-repo-benchmarks/smolagents/venv/Scripts/python.exe -m pytest benchmarks/public-repos/cases/smolagents/test_case.py -q -p no:cacheprovider --junitxml=artifacts/public-repo-benchmarks/smolagents/reproduced-junit.xml --cov=benchmarks/public-repos/cases/smolagents --cov-report=json:artifacts/public-repo-benchmarks/smolagents/reproduced-coverage.json
$env:PYTHONPATH = "$PWD/src"
python -m cacheopt audit artifacts/public-repo-benchmarks/smolagents/repo --output artifacts/public-repo-benchmarks/smolagents/reproduced-audit.json
```

The harness fails if the imported smolagents checkout has another commit. The requests use only the loopback fixture and a clearly fake local key; do not replace the fixture address with a real endpoint and assume it remains an offline test. Transitive dependencies can drift; the exact initial freeze is retained in ignored artifacts. Upstream pinned license: [Apache-2.0](https://github.com/huggingface/smolagents/blob/474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2/LICENSE).

## Live follow-up, deliberately not executed

Use the same native system text without padding, an explicitly supplied user-owned Anthropic account, a currently supported model, its exact minimum from live official docs or token counting, and a declared spend limit. Pair baseline and candidate requests with identical content/settings, record original usage and provider timing, distinguish write from read tokens, separate cold from warm calls, and account for every request. Run the user's real task/expected-behavior set before and after; canned fixture answers cannot serve as model-quality evidence. Include warm-up, expiry, and cache-write cost before claiming savings. No live benefit is promised by this report.
