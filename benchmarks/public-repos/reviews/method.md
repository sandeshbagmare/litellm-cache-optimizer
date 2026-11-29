# Independent public-repository benchmark method review

Owner: `/root/public_repo_benchmarks/method_review`  
Reviewed: 2026-11-29  
State: protocol reviewed; case-specific review pending completed artifacts.  
Scope: this review changes no product code or third-party repository.

## What this change does

The benchmark executes prompt/request construction from pinned public agent
repositories before and after a small supported caching configuration or source
change. Its available evidence is source inspection, local request capture,
deterministic assertions, and independent native-agent review. No external model
account is available to this run. No provider API calls are permitted in this
review. The protocol deliberately leaves provider and answer-quality measurements
unavailable instead of deriving them from local request bytes.

## Publication requirements

1. Record repository owner/name, official repository URL, full immutable commit,
   license filename and SPDX identifier, retrieval date, local Python version,
   dependency versions, and relevant platform. Preserve the upstream license.
2. Identify the exact executed source functions and capture boundary. Say whether
   this was a normal module import, a direct function call, AST-extracted code,
   a stubbed dependency, a real installed adapter, or an HTTP loopback transport.
   An extracted function test is not the whole agent test suite.
3. Record baseline configuration and candidate configuration or a minimal patch.
   Supported opt-in configuration is a valid candidate; do not manufacture a
   source defect or edit upstream files to make a configuration case look larger.
4. Use the same finite, named workload for baseline and candidate. Publish its
   request/turn count and which variables change between calls. Do not inflate a
   system prompt or add repeated padding solely to cross a token minimum.
5. Keep raw local request captures where safe. Published synthetic benchmark
   prompts must be explicitly synthetic inputs passed through real source, not
   described as captured production traffic. Never include credentials or real
   private prompts. Put hashes and artifact paths in the report.
6. Define every metric locally: included fields, field order, UTF-8 encoding,
   separators, whitespace, marker stripping, and whether a JSON serialization is
   measured. Bytes are bytes. A count of equal JSON bytes is not provider token
   count, provider serialization, cache eligibility, or cache reuse.
7. Report before and after values with units, not just a percent. A zero baseline
   cannot support a finite relative percentage gain. Marker-covered content can
   be called an explicit boundary or marker-coverage improvement; it is not
   observed cached content. A marker count alone does not prove a valid request.
8. Name every executed test command and actual passed/failed/skipped counts.
   Separate custom benchmark assertions from upstream tests. State deliberately
   unexecuted upstream tests and the reason. Do not infer coverage from passing
   assertions or report repository-wide coverage from a narrow test.
9. Keep provider cache reads, writes, hit rate, input cost, savings, model latency,
   and answer-quality change as JSON null with an unavailability reason. Native
   subagent wall time and mock transport time are not cache latency measurements.
10. Have an independent native agent inspect baseline/candidate requests, patch,
    test outputs, and method. This establishes only the scope the reviewer
    actually inspected. It does not become an external model quality score or
    an independent provider replication.

## Minimum case record

This is a reporting contract, not a claim that every case exposes every metric.
Use null for unavailable values and explain why.

```json
{
  "case_id": "repository-name",
  "verified_at": "2026-11-29",
  "upstream": {
    "url": "https://github.com/owner/repository",
    "commit": "full immutable SHA",
    "license_spdx": "upstream identifier",
    "license_path": "upstream license filename"
  },
  "execution": {
    "boundary": "exact executed function and final capture boundary",
    "scope": "normal import / extracted function / stubbed dependency",
    "commands": [],
    "python": "captured runtime version",
    "dependencies": {},
    "workload": {"requests": 0, "changed_fields": []},
    "paid_provider_calls": 0
  },
  "candidate": {"kind": "configuration or patch", "changes": []},
  "offline_metrics": [{
    "name": "precisely defined local metric",
    "unit": "UTF-8 bytes / blocks / requests",
    "serialization": "exact definition",
    "baseline": 0,
    "candidate": 0
  }],
  "invariants": [{"name": "named assertion", "passed": true}],
  "tests": {"passed": 0, "failed": 0, "skipped": 0, "coverage": null},
  "provider_measurements": {
    "cached_tokens": null,
    "cache_write_tokens": null,
    "cache_hit_rate": null,
    "latency_change_ms": null,
    "cost_change_usd": null,
    "unavailable_reason": "No provider account or real provider requests."
  },
  "quality": {
    "model_answer_quality_change": null,
    "unavailable_reason": "No target-provider model output evaluation."
  },
  "sources": [{"url": "pinned primary source", "retrieved_at": "2026-11-29"}],
  "limitations": [],
  "independent_review": {"reviewer": "agent identifier", "result": "pending"}
}
```

## Falsification checks

These are review criteria proposed for this benchmark, not external performance
claims. Each case must identify the checks that apply to its actual change.

| Check | What must fail or remain invariant |
| --- | --- |
| Remove candidate caching configuration | Marker/boundary assertion fails; semantic content remains identical. |
| Timestamp or request ID inserted before declared boundary | Exact stable-prefix assertion fails. A hash-only equality assertion is sufficient to reject the mutation but not to explain it. |
| Tool definition reordered | A tool-order invariant rejects the change, unless sorting was explicitly reviewed as the candidate and evaluated for correctness. |
| Different latest user message | Stable-prefix metric uses the declared prefix; latest user text is still preserved exactly. |
| Candidate applied twice | No duplicate markers, reordered inputs, or additional source diff; or scope clearly states configuration-only with no transformation. |
| Original request mutated by adapter | Copy/isolation assertion detects unintended mutation, or the documented upstream mutation is isolated by fresh inputs in both arms. |
| Wrapper drops marker | Final captured request shows it absent and candidate is marked unverified/blocked; intermediate kwargs do not count as delivery. |
| Error or missing provider usage | Provider metrics remain null; mock response fixture values do not become observations. |
| Forced “quality 100%” from identical messages | Publication check rejects the label. Semantic/request equality is an invariant, not measured answer quality. |

## Evidence behind the metric boundary

All primary sources below were opened on 2026-11-29. These statements describe
the documentation, not this benchmark's measured provider behavior.

- **M-S1 — High documentary confidence.** Claude's prompt-caching guide describes
  the `tools`, `system`, `messages` prefix ordering and opt-in cache controls. It
  separately reports reads/writes in response usage and has model-specific token
  minima; marked content below the applicable minimum may remain uncached. This
  is why local marker coverage must not be titled a cache hit or guaranteed
  eligibility. Source: [official prompt-caching guide](https://platform.claude.com/docs/en/build-with-claude/prompt-caching),
  sections “How prompt caching works”, “Cache limitations”, and “Tracking cache
  performance”. No model-specific minimum is assumed in this review.
- **M-S2 — High documentary confidence; installed version still decisive.**
  LiteLLM documents injection points as provider-specific translation, distinct
  from response caching. Its current guide separates automatic caching from
  explicit marker routes and warns that explicit Gemini caching changes storage
  behavior. This supports verifying the final adapter request and avoiding one
  provider-wide configuration recipe. Source: [official auto-injection guide](https://docs.litellm.ai/docs/tutorials/prompt_caching),
  sections “Supported Providers” and “How it works”. This is not evidence that a
  particular installed version implements the current guide.
- **M-S3 — High documentary confidence.** OpenAI's evaluation guidance calls for
  task-specific evaluation objectives, representative cases, and explicit
  metrics. It evaluates model instruction following, tool selection, and outputs.
  Source: [official evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices).
  This review's inference is narrower: without target-provider outputs and an
  evaluation set, model answer-quality change is unmeasured.

## Aggregation rule

Display five case rows with their own units and scope. Do not combine dissimilar
request serializers, marker-covered text counts, or locally estimated tokens
into a global “cache improvement” percentage. A truthful overall statement can
count repositories, executed test results, request captures, preserved invariants,
and independently reviewed cases. List zero real provider calls prominently.

Passing the local checks establishes a request-construction/configuration
benchmark. It does not complete acceptance criteria that specifically require
measured provider cache improvement or target-model answer-quality preservation.
Keep those requirements explicitly unverified in the public page and final
report. A reproducible experiment prepared for a future account is not an
executed experiment.

## Future provider replication gate

If a user later supplies a provider account, the live experiment should fix the
model, API surface, deployment, route, tool schema, workload, settings, and dated
price source. Capture actual response usage with read/write/ordinary partitions,
the first write, repeated warm calls, deliberate prefix-change controls, errors,
and missing fields. Include all relevant calls when calculating cost, including
any warm-up. Record independent repetitions and experimental order; do not
attribute output-length or network variation to caching. Compare target-model
answers on a declared evaluation set and rubric. These are proposed replication
criteria; none of these provider experiments was run by this reviewer.

## Case review log

No completed case artifacts existed when this protocol was first written. The
entries below describe the intermediate artifacts available to this reviewer;
the coordinator must freeze final reports and resolve open findings before
publication.

### smolagents

- Inspected the actual `CodeAgent`/`LiteLLMModel` configuration harness and local
  HTTP capture, tests, `final/results.json`, and `final-tests.log`. The final
  artifact describes commit `474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2`.
- Result labels distinguish the 8,759-byte JSON projection from the 8,480-byte
  system-text measure, preserve one identical prefix in both arms, and leave
  provider/quality values null. Checkpoints go from zero to one per request over
  six requests per arm; this is checkpoint enablement, not a cache-hit gain.
- Independently executed from the repository root:
  `artifacts/public-repo-benchmarks/smolagents/venv/Scripts/python.exe -B -m pytest benchmarks/public-repos/cases/smolagents/test_case.py -q -p no:cacheprovider`.
  Observed **7 passed in 18.43 seconds**, exit 0. This is local custom harness
  test time, not model latency. No reviewer provider calls were made.
- Method verdict for the inspected artifacts: acceptable offline scope. The
  deliberately stripped parameter is detected at the outgoing HTTP boundary.
  Mock tool answers are explicitly excluded from answer-quality measurements.

### OpenManus

- Inspected the actual imported request builder, locally intercepted OpenAI SDK
  serializer, AST-targeted one-line tool-order candidate, six focused tests, and
  baseline/candidate metrics. Artifacts describe commit
  `3309bf4e416fb1c74b008f3e86494439a31bad53`.
- The controlled MCP server fixture alternates between two discovery orders.
  Adjacent equal 4,239-byte static projections go from **0/11 to 11/11**; mean
  common bytes within the 3,787-byte serialized tool list go from **3,566 to
  3,787**. These are exact local serializer measurements in that constructed
  scenario, not empirical production incidence or provider cache observations.
- Independently executed from the repository root with
  `OPENMANUS_BENCHMARK_REPO` set to the isolated clone:
  `artifacts/public-repo-benchmarks/openmanus/venv312/Scripts/python.exe -B -m pytest benchmarks/public-repos/cases/openmanus/test_case.py -q -p no:cacheprovider`.
  Observed **6 passed, 5 warnings in 11.23 seconds**, exit 0. Warnings concern
  upstream Pydantic/pytest-asyncio configuration. This is local test time only.
- **Publication qualifier:** tool definitions are reordered. Set/schema equality
  and unchanged dispatch do not establish unchanged model tool-selection
  behavior. The final report must disclose the model-visible order change and
  unmeasured model quality, and say that reversal is a controlled discovery
  input rather than an observed production cache failure.

### Aider intermediate finding

- The first available report correctly marked itself `failed` and retained
  provider/quality nulls. It nevertheless hardcoded successful marker-request
  summary values while every captured row had zero markers. This inconsistency
  was reported to the coordinator before publication.
- Required resolution: derive success/failure summary metrics from captured
  rows, including failed runs; rerun and verify the final artifact. An initial
  failed run is useful evidence and must not be published as a successful result.

### Agno

- Inspected the real upstream tool-use example, installed Anthropic SDK request
  capture for synchronous/asynchronous and streaming/nonstreaming calls, and four
  focused tests. Candidate root `cache_control` is outside the tools/system/
  messages projection; paired payloads remain identical. The measured common
  prefix gain is therefore **0 bytes**, not a manufactured stability gain.
- Independently executed:
  `artifacts/public-repo-benchmarks/agno/.venv/Scripts/python.exe -B -m pytest benchmarks/public-repos/cases/agno/test_case.py -q -p no:cacheprovider`.
  Observed **4 passed, 16 warnings in 5.30 seconds**, exit 0. An initial reviewer
  launch used a nonexistent `venv` path instead of `.venv`; that launch ran no
  tests and is not included in the test count.
- **Publication qualifier:** installed SDK warnings describe the upstream
  example's `claude-sonnet-4-20250514` as deprecated and name June 15, 2026. This
  benchmark is dated November 29, 2026. Retaining that identifier preserves the
  pinned comparison, but does not verify that it is usable for current live
  requests. The report must flag the warning and require live model-availability
  verification before provider replication. No model change was made by this
  reviewer, and the warning is an observed SDK message, not an independent
  provider-availability experiment.

### Cross-case execution warning

Several cases reuse `test_case.py` and unqualified helper module names. Execute
them in separate subprocesses with their own pinned environments. A proposed
single-command wrapper must actually run those isolated commands and propagate
failures; a combined in-process pytest collection is not assumed to work.

Not checked: real provider cache reads, costs, latency, expiry, or target-model
answer quality; these require an appropriate provider account and deliberately
enabled experiments.
