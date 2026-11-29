# R06 ? LiteLLM internals, configuration and integration pitfalls

Owner: /root/litellm. Claimed 2026-11-29; state: completed research note; residual leads explicitly queued. Retrieval date for every source below: **2026-11-29**. Scope: current official docs, live `main` source snapshots, and explicitly historical issue reports. Lead serializes TASKS/LOG updates. No product code written.

## Verified claims and source ledger

### LL01 ? Injection is a supported configuration feature; avoid reimplementing it blindly
Confidence: high for documented interface; medium for behavior on an arbitrary installed release.
Source: https://docs.litellm.ai/docs/tutorials/prompt_caching
Official tutorial documents `cache_control_injection_points` in SDK completion kwargs and each proxy deployment's `litellm_params`. Message targets use `location: message`, with `role` or positive/negative `index`. The page documents `enable_anthropic_prompt_caching: true` under `litellm_settings`, or `LITELLM_ENABLE_ANTHROPIC_PROMPT_CACHING=true`, since v1.94.0. It distinguishes automatic prefix caching from marker-based caching. It now describes OpenAI GPT-5.6+ explicit breakpoints, rather than treating all OpenAI models as automatic-only. Gemini injection creates explicit context caches with storage costs; its implicit cache should not be replaced casually.
Implementation: prefer existing deployment configuration before adapters or Router subclasses. Check installed version, endpoint, provider model capability, and outgoing wire request before recommending markers. Treat the tutorial's universal privacy/minimum wording cautiously: provider agents must verify those claims directly.

### LL02 ? Hook operates on multiple message protocols and has a global marker census
Confidence: high for inspected source; medium for release availability.
Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/integrations/anthropic_cache_control_hook.py
Inspected functions: `get_chat_completion_prompt`, `async_get_chat_completion_prompt`, `apply_to_anthropic_messages_request`, `_blocks_reserved_outside_messages`, `_points_with_a_slot_left`, `count_external_cache_breakpoints_on_messages_route`. The async hook delegates to synchronous transformation. Configured injection points are popped from optional parameters. The code reserves space for external tool/top-level markers and a configured tool-config point, enforces a four-block Anthropic-style ceiling, and supports a separate OpenAI dialect. Native `/v1/messages` has a dedicated injection path; protocol bridging is therefore material. The source counts markers in both direct fields and `extra_body` envelopes conservatively. Source imports include conversion between `cache_control` and `prompt_cache_breakpoint`; model capability metadata is consulted.
Implementation: audit client-supplied markers before adding anything, including tools and request-root markers. Do not infer final wire data solely from Python messages. Require protocol-specific transport tests. Live main is mutable; pin the tested dependency version before shipping transformations.

### LL03 ? Injection point schema supports message and tool-configuration locations
Confidence: high.
Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/types/integrations/anthropic_cache_control_hook.py
`CacheControlMessageInjectionPoint` has location `message`, `role` (`user`, `system`, `assistant`, or None), `index` (integer, string, or None), and `control`. `CacheControlToolConfigInjectionPoint` has location `tool_config` and `control`. Their union is `CacheControlInjectionPoint`. Fields prefixed `_litellm_` are internal stamps, not a recommended user API.
Implementation: output minimal public configuration and never rely on internal stamps. A tool-config point's existence does not prove support on every provider transform or version.

### LL04 ? OpenAI-shaped transports can change marker semantics
Confidence: high for inspected source; medium for arbitrary endpoints.
Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/openai/chat/gpt_transformation.py
Inspected `remove_cache_control_flag_from_messages_and_tools`, `_prompt_cache_ordered_messages`, and the calling branch around lines 576?613. The source conditionally preserves markers for selected endpoints, translates compatible explicit breakpoints, and otherwise removes Anthropic cache-control fields. It also has an optional system-first transform. Consequently, the historical claim that every OpenAI-shaped endpoint always strips every marker is no longer an accurate description of live main.
Implementation: wrapper/endpoint detection must examine `custom_llm_provider`, `api_base`, resolved model metadata, and installed implementation. Configure the terminal LiteLLM proxy when upstream SDK conversion strips markers. A local message carrying a marker is insufficient proof of provider receipt. The inspected `_should_preserve_cache_control_for_endpoint` explicitly returns true for `openai` with a non-OpenAI-host custom endpoint. `_messages_and_tools_in_cache_mark_dialect` handles conversion before stripping. Source ordering settings can alter model input, so audit both source and post-transform request.

### LL05 ? Marker stripping protects caller-owned objects by copying
Confidence: high.
Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/openai/common_utils.py
`without_cache_control` scans recursively for a marker, returns the original object when none exists, otherwise deep-copies and recursively removes every `cache_control` key. Its comment explains why: callers may reuse messages on a provider supporting prompt caching; prior in-place removal could corrupt that reuse.
Implementation: never mutate caller-owned messages or tools in a runtime adapter. Test reuse across fallback providers. Watch nested tool-schema keys: recursive removal is broader than only message metadata.

### LL06 ? LiteLLM response caching is a different mechanism
Confidence: high for official documented distinction.
Source: https://docs.litellm.ai/docs/proxy/caching
The response-cache page states that repeated requests return stored responses instead of calling the provider. It lists local/disk/Redis/S3/GCS exact caches and semantic cache backends. Exact caches hash a whole request; semantic caches use similarity. These are distinct from provider prompt-prefix caches.
Implementation: keep response-cache hit rates, provider prefix-read token ratios, and semantic-hit decisions separate. Benchmarks of provider caching must disable or identify response-cache hits; a response served locally cannot establish a provider prefix-cache improvement. Do not enable semantic response reuse as a transparent prefix optimization.

### LL07 ? Supported callback hooks distinguish logical requests from deployment attempts
Confidence: high for documented contract, version-test required.
Source: https://docs.litellm.ai/docs/observability/custom_callback
SDK extension uses `CustomLogger`, registered in `litellm.callbacks`; success methods include `log_success_event` and `async_log_success_event`. The page distinguishes request-level hooks from per-attempt deployment hooks: `async_pre_call_deployment_hook`, `async_post_call_success_deployment_hook`, `async_post_call_failure_deployment_hook`. Proxy-only `async_pre_call_hook` and `async_post_call_success_hook` must not be used as SDK hooks.
Implementation: collect cost on every actual attempt while deduplicating logical request outcome metrics separately. Preserve failures/fallback counts. Export a metadata allowlist and numeric usage, never raw prompt content or arbitrary kwargs. A callback registration should append safely rather than replacing unrelated application callbacks.

### LL08 ? Token accounting must be keyed to the actual usage schema
Confidence: high for current source; normalization context must be preserved; see LL09.
Source: https://github.com/BerriAI/litellm/blob/main/litellm/cost_calculator.py
The source's normalization block distinguishes OpenAI-compatible `prompt_tokens_details.cached_tokens` (included in prompt total) from Anthropic-style top-level cache read/write counters (excluded from Anthropic input total). It adds cache reads/writes only for the latter before passing a total to its pricing helper. Nested write aliases are `cache_write_tokens` or `cache_creation_tokens`.
Implementation: never universally add cache counters to `prompt_tokens`, and never universally subtract them. Preserve schema identity and raw numeric fields in measurements. Reject inconsistent totals rather than silently clamping them. A child task is checking provider-transform source independently.

### LL09 ? Raw Anthropic usage and current LiteLLM normalized usage have different bases
Confidence: high for live-main implementation; medium for unspecified releases.
Sources: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/anthropic/chat/transformation.py and https://github.com/BerriAI/litellm-docs/blob/main/docs/completion/prompt_caching.md
Direct reinspection of `AnthropicConfig.calculate_usage` (lines 3092?3193) resolves the apparent generic-doc discrepancy: it starts with raw `input_tokens`, then adds cache-creation and cache-read tokens (also across usage iterations). It returns normalized `prompt_tokens` including all three categories, plus nested cached/creation/text details and top-level cache counters. The reference's normalized-total description matches this current transform. LL08's cost-calculator comment about Anthropic-style totals cannot be applied indiscriminately to this already-normalized output.
Implementation: distinguish raw Anthropic `input_tokens` from normalized LiteLLM `prompt_tokens`; add cache counters to the former, not the latter. The presence of top-level cache counters alone is not enough to choose a basis. Record API surface and tested LiteLLM version. A source-internal comment/transform mismatch remains a regression-test lead, not grounds to double-count.

### LL10 ? Proxy spend logging has fallback extraction for nested cached usage
Confidence: high for inspected snippet.
Source: https://github.com/BerriAI/litellm/blob/main/litellm/proxy/spend_tracking/spend_tracking_utils.py
When top-level additional usage is absent, `prompt_tokens_details.cached_tokens` is mapped to `cache_read_input_tokens`, and nested `cache_write_tokens`/`cache_creation_tokens` to creation usage. Response-cache events use a separate `cache_hit`/response-served signal.
Implementation: numeric cache counters and response-cache flags must remain distinct throughout collection, aggregation and reporting.

## Historical issue evidence, not reproduced current-release defects

Each source below is a primary user report in the upstream tracker. Confidence: high that the report exists; **not independently reproduced**, so medium or lower for ongoing behavior. Do not encode a blanket current defect from these reports.

- **LL11 / SDK-to-proxy marker loss:** https://github.com/BerriAI/litellm/issues/30319 reports v1.85.1 SDK injection not firing on an OpenAI-compatible endpoint and recursive marker stripping. Current source has endpoint-conditional preservation (LL04), so the reported unconditional behavior is historical. Test actual installed version and configure injection on the terminal proxy before considering a transport adapter.
- **LL12 / Responses bridge/tool loops:** https://github.com/BerriAI/litellm/issues/29810 reports marker loss and tool-call loops. The author corrected their own original explanation: system instructions were bridged into messages; a later reconstruction discarded fields. The caching issue was linked to #29166; loop causation was not fully isolated. Closed stale/not planned does not mean fixed or disproved. Test `/v1/responses` plus tools, not merely chat-completions.
- **LL13 / Marker placement and tool-config reservation:** https://github.com/BerriAI/litellm/issues/43567 describes v1.104.0/main placing markers on thinking/empty blocks, wrong role+negative-index target, collision deduplication, and tool-config reservations that did not reach Anthropic tools. It links PRs #42683 and #42751. Their merged/current status was not verified because web gateway concurrency limit interrupted follow-up. Regression tests must inspect final wire bodies and count all marker locations.
- **LL14 / External tool markers absent from census:** https://github.com/BerriAI/litellm/issues/38679 reports adding a fifth Anthropic breakpoint when tools already carried a marker. LL02's live-main census explicitly considers external markers; verify installed release rather than assuming source-main fix is deployed.
- **LL15 / Streaming cached usage loss:** https://github.com/BerriAI/litellm/issues/36083 reports v1.95.0 losing nested cached tokens when a terminal streaming chunk also has choices. https://github.com/BerriAI/litellm/issues/36168 links PR #36089 and contrasts choices-bearing versus usage-only terminal chunks. Tests should cover both shapes, partial streams, usage absent, and requested usage. Neither raw-field absence nor missing normalized field proves a cache miss.
- **LL16 / Dashboard misleading cache hits:** https://github.com/BerriAI/litellm/issues/31936 reports analytics using response-cache fields (`cache_hit_true_rows`, `cached_completion_tokens`) despite populated provider cached-input counters. Do not use a generic dashboard Cache Hit label as the benchmark oracle.
- **LL17 / Bridge accounting basis:** https://github.com/BerriAI/litellm/issues/40277 reports cached tokens exceeding bridged Responses input totals because Bedrock and bridge calculations used different bases. Preserve raw usage and reject an impossible ratio with an explicit accounting warning.

## Recommended narrow contracts

These are design recommendations inferred from the inspected evidence, not claims that LiteLLM guarantees them.

1. Capability record identifies provider, model match, endpoint, caching mode, supported parameters, usage-total basis, evidence IDs and verification date. Unknown model capability yields a review finding, not guessed markers.
2. Scanner records direct SDK, Router alias and proxy base URL separately. Never assume an alias is the upstream model. Flag wrappers with restricted signatures or kwargs allowlists as unresolved until call-path inspection or a transport probe confirms preservation.
3. Runtime measurement input is an explicit schema plus numeric raw usage, duration, attempt identity, deployment identity (nonsecret), and response-cache flag. Store no keys, headers or prompt bodies.
4. Preferred resolution order: existing proxy/model configuration; supported deployment hook; small typed adapter; wrapper replacement recommendation last. Avoid monkey-patching LiteLLM.
5. Outgoing transport golden tests, not source-level marker assertions, prove enablement. Exercise direct sync/async, Router, proxy, wrapper, responses bridge, native messages, tool calls, fallback, and streaming usage shapes.
6. Do not claim guaranteed cache hit or savings from marker insertion. A read/write count, eligible-length check, repeated-prefix test and provider-specific accounting basis are needed.

## Experiments and limits

Observed experiment: official source/doc inspection only. No provider API call was run; no latency/cost gains measured. Shell networking unavailable in inherited environment. Web source access succeeded; one larger batch returned `429 gateway_concurrency_limit`, preventing PR/test-path follow-up. Guessed test paths `tests/local_testing/test_anthropic_cache_control_hook.py` and `tests/litellm/integrations/test_anthropic_cache_control_hook.py` returned 404 and must not be cited as existing tests. No dependency version or immutable main commit SHA has yet been captured.

## Leads for task queue

- R06-L1 HIGH: verify merged status and actual test files in #42683, #42751, #36089; retrieve immutable commit references.
- R06-L2 HIGH: add regression tests for raw-provider versus normalized-LiteLLM usage totals, as LL09 resolves the main discrepancy; independent R06a corroborates.
- R06-L3 HIGH: inspect cache-aware routing `PromptCachingDeploymentCheck` and `optional_pre_call_checks: [prompt_caching]` from current auto-routing docs; do not invent API from a filename guess (guessed source path 404).
- R06-L4 MEDIUM: inspect new OpenAI explicit breakpoint source against official OpenAI provider docs before accepting universal capability rules.

## Task update for lead

R06 research note is complete; unresolved follow-ups are leads, not accepted current-release claims. Output: knowledge/notes/R06-litellm.md. Source-backed contracts and historical regression matrix delivered; no product changes. Main unresolved evidence: immutable version pins, regression test file paths and PR status. Current Anthropic normalized usage basis independently corroborated by child R06a and directly reinspected by parent.

2026-11-29 completion update: Final outgoing-body source inspection corroborated endpoint preservation and raw-versus-normalized accounting. Two batched web follow-ups hit shared concurrency-limit 429. No unverified regression-fix status is claimed.

## Independent child verification received

Companion note: [R06a-usage-check.md](R06a-usage-check.md), read and reviewed by parent before synthesis. It corroborates LL09 and adds that current `AmazonConverseConfig.transform_usage` includes read/write caches in normalized `prompt_tokens` (source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/bedrock/chat/converse_transformation.py, retrieved 2026-11-29, high confidence). It identifies a suspected custom-pricing double-count path; this is not an experimentally confirmed bug. It inspected https://github.com/BerriAI/litellm/pull/36089/files (retrieved 2026-11-29), locating proposed tests in `tests/test_litellm/litellm_core_utils/test_streaming_handler.py`: SDK CompletionUsage choice-bearing terminal chunks and usage aggregation must retain cached 600 of input 1000. PR closed status does not prove merge/release. Prior test-path uncertainty is partly closed; pinned-release execution remains queued.
