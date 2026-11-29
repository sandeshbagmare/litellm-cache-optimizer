# gptme: unchanged control, not an improvement case

As of **2026-11-29**, the pinned source is [`gptme/gptme@ced41609fd486dae83e0659ef0ce8c7490015dad`](https://github.com/gptme/gptme/tree/ced41609fd486dae83e0659ef0ce8c7490015dad), under its [MIT license](https://github.com/gptme/gptme/blob/ced41609fd486dae83e0659ef0ce8c7490015dad/LICENSE). The upstream project describes a terminal-based AI agent in its [README](https://github.com/gptme/gptme/blob/ced41609fd486dae83e0659ef0ce8c7490015dad/README.md). Confidence is high for the source-path observations below and limited to the exercised route and workload.

**Result: do not count this repository among five improved repositories.** The full application path already marks its assembled static bootstrap, including project instructions, before volatile session context. No candidate patch was applied, and the upstream clone remains unchanged.

## What was actually run

`benchmark.py` imports and executes the pinned upstream functions, rather than copying their implementations:

1. [`get_prompt`](https://github.com/gptme/gptme/blob/ced41609fd486dae83e0659ef0ce8c7490015dad/gptme/prompts/__init__.py) assembles the normal full prompt with the upstream native `save` tool. A temporary workspace contains the pinned repository's exact `AGENTS.md`; no instructions are repeated or padded to reach a cache threshold.
2. [`prepare_messages`](https://github.com/gptme/gptme/blob/ced41609fd486dae83e0659ef0ce8c7490015dad/gptme/logmanager/manager.py) merges consecutive static system messages, preserves the explicit boundary, and embeds attached instruction-file contents. Its last-resort context truncation is disabled (`limit=False`), and model metadata is a controlled fixture.
3. [`llm_openai.chat`](https://github.com/gptme/gptme/blob/ced41609fd486dae83e0659ef0ce8c7490015dad/gptme/llm/llm_openai.py) executes the OpenRouter/Anthropic preparation and request path. The SDK's `with_raw_response.create` method is mocked and captures its keyword arguments; it returns a constant sentinel response. This is an SDK-call-boundary capture, **not an HTTP-wire capture or a provider measurement**.
4. Twenty separate session dates exercise the actual time prompt renderer. The same pinned instructions, tool and task are used in each session. A second unchanged run is the control. A socket guard rejects network connections; host account and configuration environment values are excluded.

The [cache helper](https://github.com/gptme/gptme/blob/ced41609fd486dae83e0659ef0ce8c7490015dad/gptme/llm/utils.py) already marks the first system message, which contains the merged static bootstrap by the time the real lifecycle reaches the helper. This is why the early narrower hypothesis did not survive lifecycle verification.

## Measurements

The unit here is **UTF-8 text bytes concatenated in emitted message order**. It excludes tool-schema bytes, provider tokenization, role separators and any gateway lowering. The longest common text prefix can include unmarked runtime text; only the separately reported explicit boundary is treated as a marker location. These bytes do not establish provider cache eligibility or reads.

| Measurement | Baseline | Unchanged control |
|---|---:|---:|
| SDK-boundary captures | 20 | 20 |
| Emitted text bytes per request | 11,690 | 11,690 |
| Minimum common text prefix across session dates | 11,524 | 11,524 |
| Largest explicit boundary before the first changed text byte | 11,229 | 11,229 |
| Explicit markers per request | 2 | 2 |
| Static boundary message index after preparation | 1 | 1 |
| Measured boundary-byte gain | — | **0** |

The normalized exact-content hash, after only replacing the temporary isolated directory and excluding cache metadata, is identical between [baseline.json](baseline.json) and [control.json](control.json). Normalizing the temporary path is solely for run-to-run artifact comparison; the byte measurements are computed before normalization.

Actual provider cache-hit rate, cached-token counts, cost savings, latency effects and model-answer quality change are all **unmeasured (`null`)**. The constant response is a request-path fixture, not an answer-quality evaluation. The case does not establish behavior for every gptme provider, model, history or tool configuration.

## Tests and limits

- Focused upstream `TestApplyCacheControl`: **9 passed**, 193 deselected. These execute the real upstream helper tests.
- Case artifact/counter checks: **3 passed**. They verify exact baseline/control identity, lossless cache-metadata projection, and UTF-8 byte/boundary accounting.
- Broader isolated upstream `test_llm_utils.py`: **196 passed, 6 failed**. All six failures assert terminal ANSI escape output in `test_reply_stream_ipython_terminal_projection`; the captured Windows/noninteractive output lacks the escape sequence. This run deliberately used `--noconftest` to avoid the upstream global initialization and account setup. It is not a passing full upstream suite, and no unrelated terminal changes were made. Its log remains in the ignored artifact directory.
- The focused run warns that `timeout_func_only` is an unknown pytest configuration option because the isolated environment does not load the upstream timeout plugin. The focused assertions still execute and pass.
- Coverage of the full upstream application and model-answer quality were not measured.
- The installed optimizer was actually run against the baseline clone: **1,292 files scanned, 0 recognized LiteLLM call sites, 0 findings**. This repository's exercised path is its own SDK adapter, so this is an agent-assisted investigation, not an automatic `cacheopt apply` transformation success.

## Reproduce

Run from this repository root. The recorded runs used Windows, Python 3.14.8, and a case-local virtual environment. The environment uses the host site packages plus isolated additions; this is not evidence that the complete upstream dependency matrix was tested.

```powershell
git clone https://github.com/gptme/gptme artifacts/public-repo-benchmarks/gptme/repo
git -C artifacts/public-repo-benchmarks/gptme/repo checkout ced41609fd486dae83e0659ef0ce8c7490015dad
python -m venv --system-site-packages artifacts/public-repo-benchmarks/gptme/venv
$py = "artifacts/public-repo-benchmarks/gptme/venv/Scripts/python.exe"
& $py -m pip install tomlkit json-repair publicsuffixlist httpx2 questionary multiprocessing-logging tree-sitter-bash "openai>=2.48,<3"
& $py benchmarks/public-repos/cases/gptme/benchmark.py artifacts/public-repo-benchmarks/gptme/repo benchmarks/public-repos/cases/gptme/baseline.json --phase baseline
& $py benchmarks/public-repos/cases/gptme/benchmark.py artifacts/public-repo-benchmarks/gptme/repo benchmarks/public-repos/cases/gptme/control.json --phase control
& $py -m pytest --noconftest benchmarks/public-repos/cases/gptme/test_control.py -q -p no:cacheprovider
```

For the upstream focused tests, use the resolved absolute case-environment Python path while the working directory is the upstream clone:

```powershell
$py = (Resolve-Path artifacts/public-repo-benchmarks/gptme/venv/Scripts/python.exe).Path
Push-Location artifacts/public-repo-benchmarks/gptme/repo
& $py -m pytest --noconftest tests/test_llm_utils.py -q -k TestApplyCacheControl -p no:cacheprovider
Pop-Location
$env:PYTHONPATH = (Resolve-Path src).Path
python -m cacheopt audit artifacts/public-repo-benchmarks/gptme/repo --output artifacts/public-repo-benchmarks/gptme/cacheopt-audit.json
```

## Rejected hypothesis and preserved evidence

An initial direct `get_prompt -> chat` diagnostic omitted `prepare_messages`. It did not embed the Markdown project instructions and reported only 4,828 bytes at the last unchanged explicit boundary. That experiment was invalid for the real application lifecycle. Its JSON is preserved only as `artifacts/public-repo-benchmarks/gptme/invalid-omitted-prepare-baseline.json`, outside published results. The proposed source patch was discarded before application. The full-path control above supersedes that diagnostic.

This control guards against a specific benchmarking failure: treating an adapter in isolation as the whole application and then reporting an unnecessary patch as an optimization. All source links were checked on 2026-11-29; source observations and experiments, rather than provider-cache assumptions, support the conclusion.
