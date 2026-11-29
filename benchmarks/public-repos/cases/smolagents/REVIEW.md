# Independent smolagents benchmark review

Reviewed 2026-11-29. Verdict: **PASS for the stated offline wire/configuration scope.**

What this change does: the candidate enables the existing LiteLLM system checkpoint injection option through the unchanged upstream `LiteLLMModel`. The real `CodeAgent` executes its built-in final-answer tool from synthetic HTTP fixture replies. This establishes request forwarding and lifecycle preservation; live provider and model-quality results remain unavailable.

## Findings

No material findings. Severity counts: critical 0, high 0, medium 0, low 0. No malformed or vacuous tests found in the seven case tests. The exact six-count assertions and strict pairing reject missing requests; an empty group also fails `_metrics` rather than yielding a successful result. The conditional system-text byte metric is valid for this workload because independently captured requests each contain exactly one system text block and the candidate marker is on that block. A future multi-block workload must revisit that calculation.

## Fresh evidence

- Read root `AGENTS.md`, `coordination/STATUS.md`, `coordination/TASKS.md`, benchmark method notes, all three case Python files and connected upstream source. Ownership was assigned by the parent; no shared coordination file was edited.
- Fresh case pytest: **7 passed, 0 failed, 0 errors, 0 skipped**, with one nonblocking optional pytest-cache permission warning. See `artifacts/public-repo-benchmarks/smolagents/review/tests.log` and `junit.xml`.
- Fresh standalone benchmark: **18 actual HTTP requests**,6 baseline / 6 candidate / 6 stripped fault, **8/8 invariants true**. The CLI source-pin guard passed. See `review/run-1/results.json` beneath that artifact root.
- Additional guarded replication: **18 actual HTTP requests and18 loopback socket connects,0 external connection attempts**. The script blocks non-loopback socket and DNS attempts from before benchmark import. Each system block exactly equals a separately instantiated native `CodeAgent.system_prompt`; no custom prompt template, padding, reordering or implicit rewrite was supplied. See `review/independent_checks.py`, `independent-checks.log`, `independent-checks.json` and `guarded-run/`.
- Additional negative case: the reviewer removed the candidate option in memory while leaving all source untouched. All 6 candidate requests lost the marker; `each_candidate_has_one_system_checkpoint` became false. Direct invocation of the existing 7 test functions against that result produced **5 passes and 2 expected assertion failures** in the actual HTTP checkpoint and dynamic-task-marker tests. This direct invocation is recorded separately from pytest counts. See `review/review_mutation.py`, `mutation.json`, `candidate-stripped/` and `independent-checks.json`.
- There were 72 local fixture requests across the review's pytest, CLI, mutation and guarded runs. There were 0 paid/provider requests. Requests were decoded at `/v1/messages`; no authentication headers were persisted. Raw public-template/synthetic-task captures remain in ignored artifacts. This tracked review exports no raw prompts or authentication.

## Source, configuration and request integrity

The checkout was clean before and after review at `474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2`, official origin `https://github.com/huggingface/smolagents`, Apache-2.0 in `LICENSE`. The actual import resolved to this checkout's `src/smolagents`, version 1.27.0.dev0. Installed LiteLLM was 1.111.1; Python 3.14.8 on Windows 11. Case-file SHA-256 hashes and exact reproduction commands appear in `REVIEW.json`.

The native flow is `CodeAgent.run` -> its normal model generation -> `Model._prepare_completion_kwargs` -> `LiteLLMModel.generate` -> installed `litellm.completion` -> loopback HTTP. Baseline omits injection; candidate adds only `cache_control_injection_points=[{location: message, role: system}]`. The final bodies match exactly after recursively removing `cache_control`; generation options remain temperature 0 / max_tokens 256, task order and content match, and no HTTP tools field is present. Final-answer execution is CodeAgent's built-in tool lifecycle, not a broader external tool test.

## Observed metrics and units

| Metric | Baseline | Candidate | Stripped fault |
|---|---:|---:|---:|
| Actual HTTP requests |6|6|6|
| Checkpoints per request |0|1|0|
| Fraction of requests with system checkpoint |0.0|1.0|0.0|
| Marker-covered system text, UTF-8 bytes per request |0|8,480|0|
| Marker-stripped tools/system JSON projection, UTF-8 bytes per request |8,759|8,759|8,759|
| Unique projected prefixes |1|1|1|

The 8,759 byte projection serializes ordered keys `tools`, then `system`, using `ensure_ascii=False` and compact comma/colon separators after recursively removing cache markers. It includes JSON framing/escaping; the 8,480 byte text count excludes them. Every request's projected SHA-256 is `930eca86efcb3350169d2a8adf6cdb218a2ed48d0fb51d1412be98cd1b431bec`. These are defined local bytes, not provider bytes/tokens/cache reads. No finite relative percent improvement is claimed from a zero baseline.

Provider cache reads/writes, cache hit rate, cost, latency and answer-quality score/change are **JSON null**, with the explicit unavailability reason. Synthetic fixture usage cannot support any of those measurements. This review does not infer token-minimum eligibility or provider request acceptance from the marker.

## Primary sources and limits

All retrieved/read 2026-11-29; confidence high within the stated scope:

- [Pinned upstream model implementation](https://github.com/huggingface/smolagents/blob/474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2/src/smolagents/models.py): inspected locally and official GitHub page retrieved; configured kwargs propagation, removal sentinel and installed completion client path.
- [Pinned upstream agent implementation](https://github.com/huggingface/smolagents/blob/474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2/src/smolagents/agents.py): local source plus separately regenerated native prompt equality.
- [Pinned LICENSE](https://github.com/huggingface/smolagents/blob/474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2/LICENSE): local license read, Apache-2.0.
- [Official LiteLLM checkpoint injection documentation](https://docs.litellm.ai/docs/tutorials/prompt_caching): retrieved as background; the installed 1.111.1 wire output is the version-specific evidence.
- [Official Claude prompt-caching documentation](https://platform.claude.com/docs/en/build-with-claude/prompt-caching): retrieved for content-block checkpoint semantics; no live acceptance or cache behavior was exercised.

Not checked: full upstream test suite, repository-wide coverage, other provider routes, longer/multiturn tool workflows, provider token eligibility, live cache hits/writes, costs, latency or model answer quality. PASS covers the observed configuration-only case, not those unavailable results.

Final publication check: read the completed `REPORT.md` and `results.json`. Every core wire metric, environment field and invariant matches the independent guarded capture. The report separates the 8,480 text bytes from the 8,759 projection bytes, discloses the initial broader upstream failure/setup error, scopes coverage to case files, and leaves live cache/quality unverified. The author's additional upstream, lint, typing and coverage commands were not independently rerun by this review; they are not included in the reviewer's seven-test result. Final publication hashes are recorded in `REVIEW.json`.
