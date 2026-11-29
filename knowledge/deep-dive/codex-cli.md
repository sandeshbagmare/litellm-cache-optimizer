# Codex CLI prompt construction, provider caching, and catalog caching

Retrieved **2026-11-30 (Asia/Kolkata)**. Canonical repository: [`openai/codex`](https://github.com/openai/codex). The reviewed `main` HEAD is [`4999d8167b3c3c3204e3fd2c32779740952c5e9c`](https://github.com/openai/codex/tree/4999d8167b3c3c3204e3fd2c32779740952c5e9c), dated 2026-11-29, with subject `Make Ctrl+C quit the startup folder trust prompt (#64629)`. The pin was resolved with `git ls-remote` and inspected with `git show`; it is a source snapshot, not a release-version claim. The root [`LICENSE`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/LICENSE) is Apache-2.0. [`NOTICE`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/NOTICE) separately credits Ratatui-derived MIT code. The [`README`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/README.md#L1-L8) identifies this as the locally running Codex CLI coding agent.

Scope: pinned source, test-source, and commit-history inspection plus current issue-status retrieval. No upstream tests, live inference requests, paid provider experiments, or before/after performance measurements were run. Confidence is high for the directly inspected implementation and test assertions; issue-author runtime observations remain unverified here.

## The three cache mechanisms must stay separate

| Mechanism | What the reviewed source stores or controls | What this evidence establishes |
| --- | --- | --- |
| Provider prompt cache | Responses API request key, optional prompt-cache TTL, stable request-prefix construction | Client request intent and serialization inputs; no proof of a server cache hit |
| Model-catalog cache | Model metadata snapshots, endpoint identity, client version, ETag, and freshness | Local/injected catalog lookup and revalidation behavior; no inference-token reuse |
| Request transport reuse | Cached Responses WebSocket connection within client session state | Transport reuse; no equivalence to cached prompt tokens |

The model-catalog cache has its own [`ModelsCache` contract](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/models-manager/src/cache.rs#L18-L65). Request-level prompt caching is assembled in [`ModelClient::build_responses_request`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/core/src/client.rs#L1381-L1403). Transport state is explicitly described in the [`client.rs` module documentation](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/core/src/client.rs#L1-L18). A catalog log message saying `cache hit` must therefore not be counted as a provider prompt-cache hit or as saved input tokens.

## Conversation prompt and request assembly

The [`Prompt` structure](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/core/src/client_common.rs#L25-L60) separates conversation input items, tools, base instructions, response schema, and an optional prompt-cache TTL. Its default TTL is absent. [`build_responses_request`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/core/src/client.rs#L1252-L1305) formats the conversation, prepares tools, and prepends base instructions. Responses Lite represents tools as an `AdditionalTools` input item; the ordinary Responses path supplies a tool catalog separately. Later request construction sets the computed `prompt_cache_key`, maps an optional TTL into `prompt_cache_options`, and sets `store: false` and `stream: true`. These flags do not measure cache effectiveness, and `store: false` is not a prompt-cache-retention claim.

The strongest prefix-stability evidence is the test suite. [`overrides_turn_context_but_keeps_cached_prefix_and_key_constant`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/core/tests/suite/prompt_caching.rs#L474-L590) compares captured requests, asserts that the cache key is unchanged, and appends changed permissions/environment context after the prior input prefix. [`per_turn_overrides_keep_cached_prefix_and_key_constant`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/core/tests/suite/prompt_caching.rs#L747-L850) exercises the same principle for per-turn overrides. This establishes intentional preservation of cache-hit potential for those scenarios. It does not establish an observed production hit rate, and it should not be generalized to every context rewrite or compaction path.

Confidence: high for these data structures and captured-request assertions. The complete upstream request pipeline and all model/provider combinations were not executed.

## Request-level key policy and forks

[`PromptCacheKey`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/core/src/thread_manager.rs#L347-L371), exposed through core `StartThreadOptions`, has three policies: default `SessionDerived`, `Custom(String)`, and `Omit`. Its documentation says the policy applies to a thread and its children and must be reapplied by hosts on cold resume. This is evidence of a core host API; it is not evidence that every CLI or app-server surface exposes a user-facing configuration option.

[`ModelClient::prompt_cache_key` and `session_derived_cache_key`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/core/src/client.rs#L797-L822) implement the selection. A custom key is cloned, omission returns `None`, and the default uses a session override when present, an internal-source/parent-thread-derived value for qualifying internal sessions, or the current session ID. The code explicitly keeps the request-body policy distinct from session-header identity.

Regression evidence is unusually specific:

- [`prompt_cache_key_policy_applies_across_turns`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/core/tests/suite/prompt_cache_key.rs#L29-L81) parameterizes all three policies and compares request keys and session/thread headers on two turns.
- [`api_key_subagent_inherits_prompt_cache_key_policy`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/core/tests/suite/prompt_cache_key.rs#L100-L226) exercises child inheritance for the session-derived and omitted policies with a mock Responses server.
- [`ephemeral_fork_shares_cache_routing_but_keeps_session_identity`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/core/tests/suite/prompt_cache_key.rs#L231-L294) expects the parent's cache key and route, distinct fork session/thread identity, and matching tools.

These are source-reviewed tests; they were not run for this note. They test request routing and identity, not provider cache internals.

## Provider usage evidence

The Responses SSE adapter maps provider `input_tokens_details.cached_tokens` into `TokenUsage.cached_input_tokens` and `cache_write_tokens` into `cache_write_input_tokens` in [`ResponseCompletedUsage::from`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/codex-api/src/sse/responses.rs#L122-L156). [`TokenUsage`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/protocol/src/protocol.rs#L2591-L2605) retains input, cached-input, cache-write, output, reasoning-output, and total-token counts as distinct fields.

[`parses_cache_write_token_usage`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/codex-api/src/sse/responses.rs#L904-L930) supplies a synthetic usage object with 100 input, 40 cached, and 60 cache-write tokens and checks the conversion. Those values are fixture data, not measured Codex performance. Parser support provides a useful observation boundary for a future live experiment; it cannot prove that a particular run actually reused any prompt tokens.

Confidence: high for field mapping and test intent. No provider trace, realized cost, cache-hit rate, or latency result is attached to this note. A benchmark must retain the provider-reported fields and its model, route, and request context; catalog-cache logs and WebSocket reuse are unsuitable substitutes.

## Model-catalog cache: a different subsystem

The catalog manager names its disk file `models_cache.json` and configures a **300-second** default TTL in [`manager.rs`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/models-manager/src/manager.rs#L42-L54); [`ModelCatalogSettings::disk`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/models-manager/src/manager.rs#L387-L408) places the file under `codex_home` and permits an injected cache implementation. That TTL is not the provider prompt-cache TTL.

[`ModelsCacheEntry`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/models-manager/src/cache.rs#L71-L108) stores model metadata with freshness time, ETag, client version, and opaque provider/auth identity. [`FileModelsCache`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/models-manager/src/cache.rs#L134-L242) implements originator partitions, loading, storing, and conditional freshness renewal. Loads reject version mismatches and stale entries. Renewal checks version, identity, and ETag and preserves the payload. The cache contract treats lookup failures as non-fatal catalog misses and requires provider/tenant separation for shared backends.

Catalog-specific tests include [`file_cache_implements_models_cache_contract`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/models-manager/src/manager_tests.rs#L362-L393), [`injected_cache_ttl_refresh_preserves_cached_payload`](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/models-manager/src/manager_tests.rs#L614-L653), and [identity/ETag isolation tests](https://github.com/openai/codex/blob/4999d8167b3c3c3204e3fd2c32779740952c5e9c/codex-rs/models-manager/src/cache_identity_tests.rs#L1-L83). These protect model-discovery correctness; they do not test inference prefix matching.

Confidence: high at the pin. Shared-backend implementation behavior beyond this contract was not tested.

## History and issue evidence

All dates below are commit dates or issue status observed at retrieval, not inferred release dates.

| Record | Relevance and boundary |
| --- | --- |
| [`4aa950d456c6c90174d3269d7eaab4a2823e5889`, 2026-07-14](https://github.com/openai/codex/commit/4aa950d456c6c90174d3269d7eaab4a2823e5889) | `Use session IDs for prompt cache keys`; evidence that earlier thread-key assumptions can become stale. |
| [`bc5957eac9e89e66f990ed490d11e625a4a3b02c`, 2026-09-11](https://github.com/openai/codex/commit/bc5957eac9e89e66f990ed490d11e625a4a3b02c) | Preserves parent cache affinity for ephemeral forks. The commit explains ChatGPT-specific `session-id` affinity while preserving actual fork identity in metadata and adds regression coverage. |
| [`ab6095dde0040bb8cdf8592acb89c344e5f27a56`, 2026-10-20](https://github.com/openai/codex/commit/ab6095dde0040bb8cdf8592acb89c344e5f27a56) | Introduces the three caller key policies, independent session headers, child propagation, and cold-resume requirement. This is landed code at the reviewed pin. |
| [`f046cf35df0978a628d78a7d4bb6b1d3362a27dd`, 2026-09-08](https://github.com/openai/codex/commit/f046cf35df0978a628d78a7d4bb6b1d3362a27dd) | Separately scopes model-catalog caches by current provider/auth identity. |
| [`2326a3f74b4b7dd79de063ef20685b6ccad7da12`, 2026-10-22](https://github.com/openai/codex/commit/2326a3f74b4b7dd79de063ef20685b6ccad7da12) | Adds model-catalog/cache originator scoping; unrelated to conversation prompt-cache keys. |

[Issue #21796](https://github.com/openai/codex/issues/21796) remained open on 2026-11-30 and requests stable prompt-cache key support for app-server sessions sharing startup context. [Issue #29377](https://github.com/openai/codex/issues/29377) likewise remained open and requests user control across independent `codex exec` sessions. These surface-level requests must be considered separately from the landed core `StartThreadOptions` API.

[Issue #35300](https://github.com/openai/codex/issues/35300), also open at retrieval, reports missing explicit cache-breakpoint control and failed fixed-key prefix reuse in its tested GPT-5.6/custom-provider setup. Its replay/cache measurements are issue-author claims, not this project's measurements. Current pinned request construction demonstrates an optional top-level TTL, but that alone does not establish support for every breakpoint transformation requested in the issue.

For interpretation, the current [official OpenAI prompt-caching guide](https://developers.openai.com/api/docs/guides/prompt-caching) distinguishes model generations: stable keys can help routing on pre-GPT-5.6 models, whereas newer models route automatically and may use keys for separate accounting. Keys do not pin a request to a machine or guarantee a cache hit. This evolving provider behavior must be checked for the exact model and endpoint instead of extrapolating a historical Codex issue to all current traffic.

## Follow-up checks suggested by this evidence

1. Capture mock-provider request bodies through the actual selected transport across first turn, tool loops, setting changes, compaction, warm fork, and cold resume. Compare stable prefix bytes and the intended key/header relationships; retain model and route identity.
2. Test host reapplication of `Custom`/`Omit` on cold resume explicitly. Do not silently replace independent tenant keys with one global key; preserve the intended accounting/isolation boundary.
3. Treat model-catalog TTL, version, identity, and ETag validation as a separate correctness test group. Never use its hits to fill prompt-cache metrics.
4. Only claim cache/cost/latency improvement after an authorized provider experiment reports actual usage and timing. Request-shape equality, parser fixtures, and a stable key remain offline evidence of eligibility or intent.

Overall confidence: **high** for the pinned source, license, distinctions, and inspected test assertions; **medium** for interpreting issue-reported symptoms; **unmeasured** for production cache effectiveness, latency, cost, or quality. No upstream repository code was changed.
