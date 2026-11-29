# Agno: supported root cache option through four SDK paths

As of **2026-11-29**. Pinned [agno-agi/agno](https://github.com/agno-agi/agno/tree/9a5bdbe2a87f1359074114849159399731827de9), commit `9a5bdbe2a87f1359074114849159399731827de9`, Apache-2.0. This is an **offline agent-assisted configuration case**, not an automatically detected or applied optimizer transformation.

## Candidate and method

The existing [`tool_use.py` example](https://github.com/agno-agi/agno/blob/9a5bdbe2a87f1359074114849159399731827de9/cookbook/90_models/anthropic/tool_use.py) constructs a native Claude agent. The sole candidate adds `request_params={"cache_control": {"type": "ephemeral"}}` to that model constructor. The patch changes no instructions, tool definitions, task text, generation option or model name. `apply_candidate.py` finds the constructor through its Python AST, preserves the other bytes, refuses a conflicting existing setting and is idempotent. Remove the single added option to reverse the change.

The real upstream Agent, Claude adapter, installed Anthropic1.13.0 SDK and HTTPX2 2.13.1 serializer execute. An in-memory MockTransport supplies deterministic normal and streaming responses; no real service receives a request. The workload supplies the unchanged public upstream README (6,177 UTF-8 bytes, hash in results.json) as task context, with two controlled questions, over sync, stream, async and async-stream modes. It is a reproducible synthetic workload through real source, not captured production traffic or the entire upstream app. DuckDuckGo tools are constructed and serialized but never executed.

**The pinned upstream sample model emits an SDK warning naming an end-of-life date of June15,2026, before this November29,2026 run.** The warning is observed SDK behavior; current service availability was not tested. This sample must not be treated as a verified currently supported live model recipe. Reverify and choose a current model before any live experiment.

## Measured offline result

| Observation | Baseline | Candidate |
| --- | ---: | ---: |
| Actual SDK-captured requests | 8 | 8 |
| Requests carrying the root cache option | 0/8 | 8/8 |
| Common application-prefix projection | 7,392 bytes | 7,392 bytes |
| Application JSON bytes in requests carrying the option, total across eight calls | 0 | 59,620 |
| Paired full-request equality after removing only root cache_control | 8/8 | 8/8 |
| Real provider calls | 0 | 0 |

The application projection is compact UTF-8 JSON of `tools`, `system`, then `messages` fields when present. The 59,620-byte total includes complete per-call application payloads, including changing final questions; it is **not a static-prefix byte count**. The common-prefix gain is **0 bytes**. Delivered opt-in configuration is measured; provider tokenization, cache eligibility, cache reads, writes, hit rate, cost and latency are not. Every such measurement and model-answer quality stays null.

The [native Claude adapter](https://github.com/agno-agi/agno/blob/9a5bdbe2a87f1359074114849159399731827de9/libs/agno/agno/models/anthropic/claude.py) and [shared model paths](https://github.com/agno-agi/agno/blob/9a5bdbe2a87f1359074114849159399731827de9/libs/agno/agno/models/base.py) are inspected and executed primary evidence. The [official caching guide](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) was inspected by the case agents; this experiment does not verify the live service. All sources were retrieved November29,2026.

## Tests, failures and review

- Owner focused case suite: **5 passed**. Independent native reviewer rerun: **5 passed, 0 failures/errors/skips**, with16 SDK deprecation warnings. The reviewer executed real source and a separate local transport run; no model or provider quality claim follows.
- Timestamp and reordered-tool faults are rejected by the actual `cacheopt.regression` helpers; unchanged declared prefix passes. Canned output equality is only a transport/control-flow invariant.
- Owner's saved broader upstream selection: **26 passed, 3 failed** on CSV newline expectations. The coordinator reran the exact [`tests/unit/utils/test_claude.py`](https://github.com/agno-agi/agno/blob/9a5bdbe2a87f1359074114849159399731827de9/libs/agno/tests/unit/utils/test_claude.py) file from a pristine baseline archive and the candidate: **22 passed, 3 failed in each**, same three test IDs, with sockets blocked. Windows CRLF text differed from LF expectations. The failures are disclosed, not marked passing; the complete upstream suite was not run.
- Coverage was not measured for this case. The actual optimizer baseline audit inventoried **5,644 files, 0 resolved LiteLLM calls, 0 findings**. This is native Agno SDK code beyond the current LiteLLM-focused static resolver.
- Both the case owner and independent reviewer's final prose turns were interrupted by HTTP429 after the measured runs. The coordinator completed this report from saved artifacts and compiled the [independent execution receipt](https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/main/benchmarks/public-repos/reviews/agno-independent.md). It does not claim an independently completed final prose sign-off.

No real provider account was available. This optimization therefore remains **unverified for actual cache improvement and model-answer quality**. Live model selection, provider token minimum, warm/cold behavior, TTL, costs, tool execution and production traffic remain untested.

## Reproduce

From the optimizer checkout, prepare an isolated environment and pinned clone, then run the paired harness. Source/dependency downloads are preparation, not model calls. The commands below do not run a live provider.

```powershell
git clone https://github.com/agno-agi/agno artifacts/public-repo-benchmarks/agno/repo
git -C artifacts/public-repo-benchmarks/agno/repo checkout 9a5bdbe2a87f1359074114849159399731827de9
python -m venv artifacts/public-repo-benchmarks/agno/.venv
& artifacts/public-repo-benchmarks/agno/.venv/Scripts/python.exe -m pip install -r benchmarks/public-repos/cases/agno/requirements.txt
python benchmarks/public-repos/cases/agno/apply_candidate.py artifacts/public-repo-benchmarks/agno/repo
& artifacts/public-repo-benchmarks/agno/.venv/Scripts/python.exe benchmarks/public-repos/cases/agno/run_case.py --repo artifacts/public-repo-benchmarks/agno/repo --output artifacts/public-repo-benchmarks/agno/reproduced
& artifacts/public-repo-benchmarks/agno/.venv/Scripts/python.exe -m pytest benchmarks/public-repos/cases/agno/test_case.py -q -p no:cacheprovider -p no:cov
```

The run explicitly strips inherited environment variables and uses a clearly fake key, local URL and in-memory transport. Raw prompt/request captures remain only in ignored artifacts; public records contain hashes, byte counts, configuration and sources. The retained [Apache-2.0 license](https://github.com/agno-agi/agno/blob/9a5bdbe2a87f1359074114849159399731827de9/LICENSE) applies to upstream source.
