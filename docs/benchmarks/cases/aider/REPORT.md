# Aider: enable the existing explicit-cache configuration

As of **2026-11-29**. Upstream: [Aider-AI/aider](https://github.com/Aider-AI/aider), pinned to [`5dc9490bb35f9729ef2c95d00a19ccd30c26339c`](https://github.com/Aider-AI/aider/tree/5dc9490bb35f9729ef2c95d00a19ccd30c26339c), Apache-2.0. This is a supported-configuration case, with **zero upstream source changes**. It is not evidence that the optimizer automatically transforms Aider.

The actual `cacheopt audit` scanned **161 files and returned zero findings**. Inspection of Aider's source then identified an existing opt-in: `--cache-prompts` defaults to false, and the coder adds cache annotations only when that setting and the selected model's `cache_control` capability are true. We enabled that setting through Aider's real YAML configuration parser, retaining zero keepalive pings. The exact model fixture is `claude-sonnet-4-5-20250929`, whose capability is present in the pinned Aider settings. We make no claim about that model's present service availability, minimum cache size, pricing or retention. [A1, A2, A3]

## Measured result

The harness imports the unmodified Aider checkout and executes its real `Coder.create`, `Coder.format_messages`, `Model.send_completion`, and installed LiteLLM **1.82.3**. LiteLLM makes HTTP requests to a loopback mock Anthropic endpoint. The mock does not run a model. A connection guard rejects every non-loopback destination; no provider credential is loaded, copied or sent. [E1]

| Measurement | Baseline | Candidate |
|---|---:|---:|
| Real outgoing HTTP requests captured | 10 | 10 |
| Requests carrying explicit cache markers | 0 | 10 |
| Explicit markers per request | 0 | 3 |
| Prompt text covered by final explicit boundary, UTF-8 bytes per request | 0 | 9,830 |
| Distinct candidate marked-prefix fingerprints across two sessions and five turns | Not applicable | 1 |
| Paired requests preserving text, roles, ordering and all non-cache request options | — | 10/10 |

Bytes are the sum of the UTF-8 text bytes in the ordered blocks through the final marker. They exclude JSON syntax, role overhead and dynamic content beyond that marker. They are **not tokens or a provider cache key**. The baseline already has the same stable text prefix; the measured change is enabling annotations on that prefix. Provider eligibility and hit rate are unverified. [E1]

**Live cache-hit gain, cached tokens, cost change, provider latency change and answer-quality change: unmeasured (`null`).** The mock's usage zeros are test data and are excluded from those measurements. Preserving the prompt does not establish answer-quality equivalence. The case therefore remains unverified against the product's requirement for both measured cache improvement and measured quality change. [E1]

## Tests and independent reproduction

- **8/8 case tests passed**, including all 20 request captures, annotation survival through real LiteLLM lowering, byte-stable marked prefixes, dynamic turns outside the marker, and a deliberately injected timestamp changing the prefix fingerprint.
- **4/4 existing upstream tests passed**, unmodified: `test_sonnet_and_cache_options`, `test_sonnet_and_cache_prompts_options`, `test_4o_and_cache_options`, and `test_system_prompt_prefix`. Model metadata, environment validation and token counting were mocked to keep the tests offline. This is not the entire upstream suite. [A4, E2]
- An independent worker reran the eight case tests and 51 additional assertions. It observed 20 local `/v1/messages` POSTs, three ephemeral markers at flattened blocks 6, 8 and 10 in each candidate, no external connection attempts, and a decoded/re-serialized request capture matching the owner's capture. This does not assert equality of raw HTTP-body bytes. Its review is recorded separately by the benchmark coordinator. [E3]
- Ruff and strict mypy passed for the two benchmark runner files. Coverage is not measured for this case and no new coverage threshold is imposed. [E4]

## Apply and reverse the configuration

Review the selected model's current Aider capability first. In the target application's own `.aider.conf.yml`, use:

```yaml
cache-prompts: true
cache-keepalive-pings: 0
```

The equivalent opt-in is `aider --cache-prompts --cache-keepalive-pings 0`; select the actual model separately. The included `configuration.patch` documents the one-setting baseline-to-candidate change. To reverse it, restore `cache-prompts: false` or remove the override and retain the pinned default. This recipe does not assert that a provider actually accepted or reused a cache. [A1, A2, E1]

The baseline and candidate YAML files are inputs to the real Aider parser. The benchmark does not rewrite Aider source or add padding, and it does not enable warming. No pull request or other remote write was made to upstream. [E1]

## Reproduce

From the optimizer repository root, use an isolated Python 3.12 environment. Clone at the fixed location used by the runner and verify the exact revision:

```powershell
git clone https://github.com/Aider-AI/aider artifacts/public-repo-benchmarks/aider/repo
git -C artifacts/public-repo-benchmarks/aider/repo checkout --detach 5dc9490bb35f9729ef2c95d00a19ccd30c26339c
python -m venv artifacts/public-repo-benchmarks/aider/venv
artifacts/public-repo-benchmarks/aider/venv/Scripts/python.exe -m pip install -r artifacts/public-repo-benchmarks/aider/repo/requirements.txt pytest pytest-env
artifacts/public-repo-benchmarks/aider/venv/Scripts/python.exe benchmarks/public-repos/cases/aider/upstream_selected.py
artifacts/public-repo-benchmarks/aider/venv/Scripts/python.exe benchmarks/public-repos/cases/aider/benchmark_case.py
```

The last command reruns the complete case and writes `results.json`. On POSIX systems use the environment's `bin/python` path instead. The benchmark accepts `--repo` and `--output` overrides. Raw public-source request captures and logs are written only to the ignored `artifacts/public-repo-benchmarks/aider/` directory; committed results contain counts and hashes rather than prompt contents. Keep the raw captures private if adapting the method to a non-public repository. [E1]

For the optimizer audit used here, run with the optimizer package installed, or add this repository's `src` directory to the process's import path:

```powershell
python -m cacheopt audit artifacts/public-repo-benchmarks/aider/repo --output artifacts/public-repo-benchmarks/aider/cacheopt-audit.json
```

Windows installation initially failed because LiteLLM package-data paths exceeded the machine's path-length limit. A temporary `R:` drive alias pointing to this case's own artifact directory shortened the venv path; the same pinned install then passed. This was a local installation workaround, not a change to LiteLLM or a reason to change machine-wide path policy. Use a short environment path if affected. [E4]

## Pitfall the tests caught

The first model fixture used `anthropic/claude-sonnet-4-5-20250929`. At the pinned Aider revision, that name did not match the cache-enabled model-settings entry, so the real outgoing candidate still had zero markers. The marker tests failed. We corrected the fixture to the exact sourced unprefixed name; we did **not** override its capability. Failed harness runs are retained under ignored artifacts. This observation is scoped to the pinned fixture and is not a claim that every provider-prefixed model is unsupported. [A2, A3, E4]

## Scope and limitations

This case covers text-only, nonstreaming diff-agent request construction using Aider's actual system/examples and two public source files as context. It disables the repository map and uses synthetic append-only conversation replies. Local model metadata and token-count branch inputs are doubles; the experiment makes no token-count assertion. Tool-call, multimodal, streaming, long-history compaction, TTL, routing, rate and quality behavior need separate measurements. No paid provider call ran. [E1]

## Sources and evidence

All source observations were retrieved on **2026-11-29**, with high confidence for the pinned code behavior and observed local experiments. Provider-specific service behavior is not inferred from Aider's implementation.

- **A1:** [args.py, cache settings and real YAML parser](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/aider/args.py#L232-L246).
- **A2:** [base_coder.py, capability gate and prompt construction](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/aider/coders/base_coder.py#L426-L427); [ChatChunks ordering and marker boundaries](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/aider/coders/chat_chunks.py).
- **A3:** [Exact Aider model settings](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/aider/resources/model-settings.yml#L1897-L1907); [Model.send_completion](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/aider/models.py#L985-L1037).
- **A4:** [Existing cache configuration tests](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/tests/basic/test_main.py#L665-L704); [existing system-prefix test](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/tests/basic/test_coder.py#L1058-L1077).
- **A5:** [Pinned requirements](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/requirements.txt); [Apache-2.0 license](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/LICENSE.txt).
- **E1:** `benchmark_case.py`, `baseline.aider.conf.yml`, `candidate.aider.conf.yml`, `results.json`; ignored `loopback-wire.json` and `case-tests.log`.
- **E2:** `upstream_selected.py`; ignored `upstream-selected.json` and `upstream-selected.log`.
- **E3:** Independent review output owned by `aider_independent`, linked by the benchmark coordinator.
- **E4:** Ignored `install.log`, `install-shortpath.log`, `environment-freeze.txt`, intermediate failure logs and final lint/typecheck logs.
