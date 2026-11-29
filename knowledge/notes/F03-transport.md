# F03 ? Final callback, gateway and batch transport review

Owner: `/root/final_transport`. Claimed/completed research: **2026-11-29**. State: in review. Read AGENTS, STATUS, TASKS, the knowledge index, R17, R21, S03 and R22 before working. Lead serializes shared board/log changes. No product code, live-provider request, actual LiteLLM dispatch test, relay test or latency measurement was performed.

## Bounded result

**No material correction to the conservative transport design already established by R17/R21/S03/R22.** Reopened primary sources independently confirm request-versus-attempt separation, callback opt-outs, the distinct batch callback and its startup/runtime boundary. This is a scoped review, not a claim that the entire research program is saturated or that any integration works in the unavailable installed LiteLLM runtime.

The exact batch payload partially closes existing S03-L01: its basic normalized usage record does not expose cache read/write counters. Therefore preserve the existing abstention: a finished-batch callback alone cannot establish successful cache observation. Cache counters require a supported native-response usage subtree with provenance; otherwise report unavailable. This is an implementation detail within the existing batch evidence gap, not a newly accepted caching technique.

## Independently inspected primary evidence

Every URL below was opened on **2026-11-29**. Sources on `main` are mutable; this establishes inspected-source contracts, not a version-pinned released implementation. Browser retrieval/crawl metadata does not establish source-origin freshness; record it as unknown where the tool does not expose it. Search results were discovery only, not authority for claims.

| ID | Primary source and locator | Finding / confidence / consequence |
|---|---|---|
| F03-01 | https://docs.litellm.ai/docs/observability/custom_callback ? Common Hooks / Per-Attempt Deployment Hooks | **High for documented interface.** Logical-request hooks differ from per-deployment hooks for retries/fallbacks. Keep attempt and request denominators separate. Actual timing, dispatch and dedup still require installed-release transport tests. |
| F03-02 | https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/integrations/custom_logger.py ? `CustomLogger`, `runs_on_no_log_requests`, `async_log_batch_line_items`, `async_setup_proxy`, `async_close_proxy` | **High for declaration.** Default no-log override is false; batch collection has a separate async method/configuration; router lifecycle methods are declared. Their existence is not proof of dispatch, auth registration or release availability. Do not silently change privacy opt-outs or adopt lifecycle hooks without tests. |
| F03-03 | https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/litellm_core_utils/litellm_logging.py ? `Logging.should_run_callback`, lines 3564?3587 in retrieved view | **High source observation.** Ordinary callback selection honors `no-log` and dynamic disable controls, subject to explicit accounting/global overrides. Preserve operator policy. Callback-only collection cannot know a denominator for traffic where it was never invoked. |
| F03-04 | https://docs.litellm.ai/release_notes/v1.108.0/v1-108-0 ? Breaking Changes and Batches and files | **High official release note.** Invalid configured callback loading can prevent startup; per-line batch export is opt-in after managed-batch billing. Initialized-collector fail-open behavior does not guarantee invalid dependencies/configuration cannot block startup. |
| F03-05 | https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/types/utils.py ? `StandardBatchLineItemUsage`, `StandardBatchLineItem`, `StandardBatchLineItemsPayload`, retrieved lines 3768?3803 | **High source declaration; runtime payload untested.** Basic usage contains `prompt_tokens`, `completion_tokens`, `total_tokens`; lines separately carry `response`, model/provider and identity/metadata. Parts have `batch_id`, `finished_at`, `part`, `lines`; numbering starts at zero. A whole line includes request/identity data and must not be serialized as telemetry. Read only supported numeric usage subtrees, retain provenance, and mark missing cache counters unavailable. |

The release note links https://github.com/BerriAI/litellm/pull/41691. Opening that PR timed out; it was not treated as read. The `batch_utils.py` retrieval returned differing cached line counts and no batch-line callback match, so it does not substantiate the dispatcher or custom registration path. No arbitrary guessed source path was promoted to evidence.

## What remains unchanged

These are retained design deductions, not new external facts or completed implementation claims:

1. Prefer a supported callback in the application's existing LiteLLM/Router/proxy runtime. A generic OpenAI envelope relay does not translate native Anthropic/Gemini/Bedrock APIs. Unknown routes receive an explicit unsupported/unverified configuration status.
2. Keep capture, provider normalization, asynchronous persistence and export as separate trust boundaries. A bounded queue may drop telemetry to preserve inference; report drops and unknown coverage rather than advertising lossless capture.
3. Record final assembled usage once, not each stream chunk. Preserve partial/error completion status independently of numeric usage. Usage after a finish reason and incomplete SSE events remain required test cases from R17.
4. Do not enable `runs_on_no_log_requests` or override dynamic exclusions silently. A successful probe proves that probe's route, not total-traffic coverage.
5. A fixed upstream, independent local authentication, an explicit path/header policy and no automatic paid POST retries remain required for a local gateway. R22's connection-time destination and ACL boundaries remain unresolved until implemented and tested. Stdlib HTTP remains local development/test scope only.
6. Batch submit/status/poll calls are not completed inference lines. Store line observation identity separately; repeated parts/polls must not duplicate totals. Until actual dispatch and native usage mapping pass, label batch cache data unavailable rather than zero.

## Targeted tests required before support claims

No tests in this list were executed by F03:

- Real installed LiteLLM dispatch for sync/async request success/failure and per-attempt retries/fallbacks, with independent counters.
- Batch callback registration and a payload containing two parts, repeated delivery, a failed line and a response with/without native cache counters. Basic normalized totals alone must yield unavailable cache breakout.
- `no-log` and dynamic disable preserve exclusions; collector report explains that it cannot count unseen calls. Explicit operator opt-in accounting behavior, if offered, needs its own test.
- Startup invalid collector dependency is an actionable failure; initialized collector parsing/sink/queue failures leave inference result/stream/error unchanged and increment diagnostics.
- Compare byte/status/header behavior with a deterministic local upstream for errors and streaming; native/provider transport compatibility remains a separate denominator from collector unit tests.
- Secret canaries in batch `request`, `response` text and identity metadata never reach default persisted/exported telemetry.

## Leads and handoff

No new research track is necessary for the conservative initial contract. Existing leads remain open: S03-L01 actual batch registration/dispatch and payload provenance, S03-L02 tested exclusion coverage, and S03-L03 lifecycle candidate. The latter may be deferred without claiming it was validated. Immutable-release compatibility, real provider recordings and measured relay overhead remain blocked/unverified; do not classify a source reading as live performance evidence.

Task update for lead: F03 | final transport review | /root/final_transport | in review | R17,R21,S03,R22 | knowledge/notes/F03-transport.md. Add this note to the index/log. Only this own note was written; no shared coordination edit or commit.
