# Scoped claim registry

Generated from the canonical registry. Stored facts are dated documentary evidence; reverify applicable sources for each run.

## OPENAI_PREFIX

Provider: openai. Scope: rendered prefix; eligible model/API. Stored as-of: 2026-11-29. Confidence: high.

Reuse requires the rendered prefix to match at an eligible lookup boundary.

- [Primary source](https://developers.openai.com/api/docs/guides/prompt-caching) — What is the prompt cache? / How prefix matching works; check: rendered prefix

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Lookup-window counts conflict across primary sources and are excluded.
- On GPT-6.2+ Responses, top-level instructions follow input and are billed uncached; reusable instructions belong in an initial developer input message. This is model/API-specific and not permission to change roles without review.

## OPENAI_MARKERS

Provider: openai. Scope: GPT-5.6+ native Responses input_text schema. Stored as-of: 2026-11-29. Confidence: high.

prompt_cache_breakpoint accepts mode explicit and optional TTL inherited from request options.

- [Primary source](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_input_text_param.py) — PromptCacheBreakpoint / ResponseInputTextParam; check: prompt_cache_breakpoint

Limitations / unresolved evidence:

- Moving upstream source; verify the installed dependency and final payload.
- This schema does not establish LiteLLM forwarding.

## OPENAI_MODES

Provider: openai. Scope: GPT-5.6+ native Responses. Stored as-of: 2026-11-29. Confidence: high.

prompt_cache_options.mode selects implicit or explicit. Explicit mode without markers does not use prompt caching; requests write at most four breakpoints.

- [Primary source](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_create_params.py) — PromptCacheOptions.mode; check: explicit

Limitations / unresolved evidence:

- Moving upstream source; verify the installed dependency and final payload.
- No numerical lookup-window policy is asserted.

## OPENAI_KEY_SCOPE

Provider: openai. Scope: earlier models versus GPT-5.6+. Stored as-of: 2026-11-29. Confidence: high.

Stable prompt_cache_key values aid routing before GPT-5.6; on GPT-5.6+ they are optional for separate accounting, not required for cache optimization.

- [Primary source](https://developers.openai.com/api/docs/guides/prompt-caching) — Prompt cache keys / Separate cache accounting; check: prompt_cache_key

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Do not generalize to unknown compatible endpoints.

## OPENAI_USAGE

Provider: openai. Scope: native Responses usage. Stored as-of: 2026-11-29. Confidence: high.

input_tokens_details exposes cached_tokens, cache_write_tokens and optional TTL write details; input_tokens includes the read/write categories.

- [Primary source](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_usage.py) — InputTokensDetails / ResponseUsage; check: cache_write_tokens
- [Primary source](https://developers.openai.com/api/docs/guides/prompt-caching) — Usage cost example; check: ordinary input

Limitations / unresolved evidence:

- Moving upstream source; verify the installed dependency and final payload.
- Missing write counters can make full costing unavailable.

## OPENAI_TTL

Provider: openai. Scope: native Responses versus Chat request options. Stored as-of: 2026-11-29. Confidence: high.

Responses request TTL supports 30m and 12h; current Chat request-level options support only 30m.

- [Primary source](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_create_params.py) — PromptCacheOptions.ttl; check: 12h
- [Primary source](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/chat/completion_create_params.py) — PromptCacheOptions.ttl; check: 30m

Limitations / unresolved evidence:

- Moving upstream source; verify the installed dependency and final payload.
- Chat block schema also lists 12h; override support remains unresolved.

## ANTHROPIC_MARKERS

Provider: anthropic. Scope: native Claude content schema. Stored as-of: 2026-11-29. Confidence: high.

cache_control requires type ephemeral and optionally accepts ttl 5m or 1h on supported blocks.

- [Primary source](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/cache_control_ephemeral_param.py) — CacheControlEphemeralParam; check: ephemeral
- [Primary source](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/text_block_param.py) — TextBlockParam.cache_control; check: cache_control

Limitations / unresolved evidence:

- Moving upstream source; verify the installed dependency and final payload.
- Validate exact model, platform and block eligibility.

## ANTHROPIC_ORDER

Provider: anthropic. Scope: native Claude prefix hierarchy. Stored as-of: 2026-11-29. Confidence: high.

The cached prefix covers tools, then system, then messages through the selected endpoint.

- [Primary source](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) — How prompt caching works; check: tools

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Moving content across roles or turns can change behavior.

## ANTHROPIC_AUTOMATIC

Provider: anthropic. Scope: native Claude request schema. Stored as-of: 2026-11-29. Confidence: high.

Top-level cache_control automatically marks the last eligible block, separately from explicit content markers.

- [Primary source](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/message_create_params.py) — MessageCreateParamsBase.cache_control; check: cache_control

Limitations / unresolved evidence:

- Moving upstream source; verify the installed dependency and final payload.
- Include tools, system, messages and automatic controls in marker counts.

## ANTHROPIC_USAGE

Provider: anthropic. Scope: native Claude usage; not normalized LiteLLM. Stored as-of: 2026-11-29. Confidence: high.

Native input_tokens is ordinary input; cache_read_input_tokens and cache_creation_input_tokens are disjoint cache buckets. Creation details split five-minute and one-hour writes.

- [Primary source](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/usage.py) — Usage cache fields; check: cache_read_input_tokens
- [Primary source](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/cache_creation.py) — CacheCreation; check: ephemeral_1h_input_tokens
- [Primary source](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) — Tracking performance; check: cache_creation_input_tokens

Limitations / unresolved evidence:

- Moving upstream source; verify the installed dependency and final payload.
- Do not add these again to already-inclusive LiteLLM prompt_tokens.

## ANTHROPIC_TTL_ORDER

Provider: anthropic. Scope: native Claude mixed-TTL prefix. Stored as-of: 2026-11-29. Confidence: high.

Longer-lived breakpoints precede shorter-lived ones; cache reads refresh lifetime under the documented model-specific rules.

- [Primary source](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) — Mixing TTLs / cache lifetime; check: ttl

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Do not assume one price multiplier across models.

## GEMINI_GENERATE_CONTENT

Provider: google. Scope: Developer GenerateContent explicit caches. Stored as-of: 2026-11-29. Confidence: high.

Applicable models support cache creation and cached_content references; the documented default TTL is one hour and storage duration affects cost.

- [Primary source](https://aistudio.google.com/docs/caching?generate-content=true) — Explicit caching / Python examples; check: cached_content

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Retrieved guide excludes Gemini 4 explicit objects.

## GEMINI_RESOURCE_SCOPE

Provider: google. Scope: Developer cachedContents API. Stored as-of: 2026-11-29. Confidence: high.

CachedContent is model-bound; model, contents, tools and systemInstruction are immutable while expiration can be updated.

- [Primary source](https://aistudio.google.com/api-reference/caching) — CachedContent resource; check: systemInstruction

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Cache references must also respect application authorization.

## GEMINI_USAGE

Provider: google. Scope: native GenerateContent usageMetadata. Stored as-of: 2026-11-29. Confidence: high.

promptTokenCount includes cached content; cachedContentTokenCount is the cached part. Candidates, thoughts and tool-use prompt counts are separate fields.

- [Primary source](https://aistudio.google.com/api-reference/generate-content) — UsageMetadata; check: cachedContentTokenCount

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Interactions uses a different usage schema.

## GEMINI_INTERACTIONS

Provider: google. Scope: Developer Interactions. Stored as-of: 2026-11-29. Confidence: high.

Interactions supports implicit caching and usage.total_cached_tokens; explicit cache objects are not supported by this API.

- [Primary source](https://aistudio.google.com/docs/caching) — Implicit caching / usage; check: total_cached_tokens

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Exact-model minima differ across APIs and deployments.
- For Gemini 4 multi-turn reuse, the Developer guide requires at least 2,050 added tokens to reuse the full previous request; otherwise its last 2,050 tokens are reprocessed normally. Output, thoughts and function results count. Do not add padding automatically or apply this rule to other APIs.

## BEDROCK_MARKER

Provider: bedrock. Scope: Converse CachePointBlock. Stored as-of: 2026-11-29. Confidence: high.

cachePoint requires type default; optional ttl schema values are 5m and 1h, but each model may support only its default TTL.

- [Primary source](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_CachePointBlock.html) — CachePointBlock; check: default
- [Primary source](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html) — TTL support; check: ttl

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Invoke and Responses have different marker dialects.

## BEDROCK_USAGE

Provider: bedrock. Scope: native Converse, excluding native Responses. Stored as-of: 2026-11-29. Confidence: high.

Effective Converse input is inputTokens plus cacheReadInputTokens plus cacheWriteInputTokens; cacheDetails can describe TTL-specific writes.

- [Primary source](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html) — Usage and billing; check: cacheReadInputTokens
- [Primary source](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_TokenUsage.html) — TokenUsage; check: cacheDetails

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Native Responses input_tokens is inclusive.

## BEDROCK_CUMULATIVE_MINIMUM

Provider: bedrock. Scope: explicit checkpoint eligibility. Stored as-of: 2026-11-29. Confidence: high.

Minimums apply to cumulative preceding prompt content, not the gap after a prior checkpoint. Below-minimum requests may execute without caching.

- [Primary source](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html) — Minimum checkpoint size; check: minimum

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Threshold values require exact model/API evidence.

## AZURE_OPTIONS

Provider: azure. Scope: Azure Standard PAYG GPT-5.6+ versus PTU-M GPT-6+; exact API and deployment eligibility. Stored as-of: 2026-11-29. Confidence: high.

Standard PAYG GPT-5.6+ supports prompt-cache breakpoints; PTU-M breakpoint support requires GPT-6+. Chat request TTL is 30m; supported Responses and Decisions deployments also expose 12h. Earlier model/deployment combinations can reject these controls.

- [Primary source](https://learn.microsoft.com/en-us/azure/foundry/reference/rest/chat-create-chat-completion) — prompt_cache_options; check: 30m
- [Primary source](https://learn.microsoft.com/en-us/azure/foundry/reference/rest/create-response) — prompt_cache_options; check: 12h
- [Primary source](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/prompt-caching) — Supported models/deployments; check: GPT-5.6

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Lookup-window descriptions conflict and are excluded.

## AZURE_USAGE

Provider: azure. Scope: new-model Chat usage. Stored as-of: 2026-11-29. Confidence: high.

New models may report cache_write_tokens alongside prompt_tokens_details.cached_tokens; write charges must be considered separately from reads.

- [Primary source](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/prompt-caching) — Usage monitoring; check: cache_write_tokens

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Use actual deployment and tier prices.
- The guide's read/write billing examples describe Standard PAYG GPT-5.6+; do not infer PTU-M monetary pricing from them.

## DEEPSEEK_CONTROLS

Provider: deepseek. Scope: native Responses compatibility. Stored as-of: 2026-11-29. Confidence: high.

DeepSeek Responses ignores unsupported prompt_cache_key and prompt_cache_retention controls.

- [Primary source](https://api-docs.deepseek.com/guides/responses_api/) — Unsupported parameters; check: prompt_cache_retention

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- An ignored option must not be reported as successful optimization.

## DEEPSEEK_USAGE

Provider: deepseek. Scope: native Chat versus Responses. Stored as-of: 2026-11-29. Confidence: high.

Chat reports prompt_cache_hit_tokens and prompt_cache_miss_tokens; Responses uses input_tokens_details.cached_tokens.

- [Primary source](https://api-docs.deepseek.com/guides/kv_cache/) — Checking hits; check: prompt_cache_hit_tokens
- [Primary source](https://api-docs.deepseek.com/guides/responses_api/) — Usage; check: cached_tokens

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- No current numeric cache minimum is established here.

## XAI_KEYS

Provider: xai. Scope: native Chat/Responses affinity. Stored as-of: 2026-11-29. Confidence: high.

prompt_cache_key or x-grok-conv-id provides affinity, with body-key precedence; changing affinity does not reliably force a miss.

- [Primary source](https://docs.x.ai/developers/advanced-api-usage/prompt-caching/maximizing-cache-hits) — Affinity precedence; check: x-grok-conv-id
- [Primary source](https://docs.x.ai/developers/advanced-api-usage/prompt-caching/best-practices) — FAQ; check: prompt_cache_key

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Affinity is not authorization; adapter forwarding remains version-dependent.

## XAI_USAGE

Provider: xai. Scope: native endpoint usage. Stored as-of: 2026-11-29. Confidence: high.

Chat uses prompt_tokens_details.cached_tokens; Responses uses input_tokens_details.cached_tokens.

- [Primary source](https://docs.x.ai/developers/advanced-api-usage/prompt-caching/usage-and-pricing) — Usage by endpoint; check: cached_tokens

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- gRPC has another usage schema.

## MISTRAL_KEY

Provider: mistral. Scope: documented cache key and usage. Stored as-of: 2026-11-29. Confidence: high.

Stable prompt_cache_key plus stable prefixes improve reuse likelihood; prompt_tokens_details.cached_tokens reports cached input.

- [Primary source](https://docs.mistral.ai/inference/conversations/advanced/prompt-caching) — Keys / usage; check: prompt_cache_key

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Granularity examples conflict; no arithmetic threshold is asserted.
- Exclude sensitive data from keys.

## FIREWORKS_ISOLATION

Provider: fireworks. Scope: routing versus isolation. Stored as-of: 2026-11-29. Confidence: high.

Routing affinity and cache isolation are separate. Isolation uses x-prompt-cache-isolation-key or prompt_cache_isolation_key.

- [Primary source](https://docs.fireworks.ai/guides/prompt-caching) — Cache isolation; check: prompt_cache_isolation_key

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Do not use affinity as tenant access control.

## TOGETHER_USAGE

Provider: together. Scope: model-specific response shape. Stored as-of: 2026-11-29. Confidence: high.

Cached counts can be prompt_tokens_details.cached_tokens or top-level cached_tokens depending on model.

- [Primary source](https://docs.together.ai/docs/inference/chat/prompt-caching.md) — Monitoring usage; check: cached_tokens

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Resolve schema before handling absent fields.

## LITELLM_INJECTION

Provider: litellm. Scope: SDK/proxy configuration. Stored as-of: 2026-11-29. Confidence: high.

cache_control_injection_points is documented in SDK calls and deployment litellm_params with message role/index targets.

- [Primary source](https://docs.litellm.ai/docs/tutorials/prompt_caching) — Injection points; check: cache_control_injection_points

Limitations / unresolved evidence:

- Moving upstream source; verify the installed dependency and final payload.
- Verify provider capability and final transmitted payload.

## LITELLM_RESPONSE_CACHE

Provider: litellm. Scope: local/proxy response cache. Stored as-of: 2026-11-29. Confidence: high.

Response caching returns stored responses instead of calling the provider; it is distinct from provider prefix reuse.

- [Primary source](https://docs.litellm.ai/docs/proxy/caching) — Caching overview; check: cache

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Local hits cannot prove provider prefix-cache improvement.

## LITELLM_CALLBACKS

Provider: litellm. Scope: CustomLogger integration. Stored as-of: 2026-11-29. Confidence: high.

CustomLogger instances register in litellm.callbacks. Request hooks differ from per-deployment-attempt hooks; documented proxy-only hooks are not SDK hooks.

- [Primary source](https://docs.litellm.ai/docs/observability/custom_callback) — SDK and deployment hooks; check: CustomLogger
- [Primary source](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/integrations/custom_logger.py) — CustomLogger methods; check: async_post_call_success_deployment_hook

Limitations / unresolved evidence:

- Moving upstream source; verify the installed dependency and final payload.
- Actual sync/async/stream dispatch requires a pinned-dependency integration test.

## OBSERVATION_CUMULATIVE

Provider: anthropic. Scope: native Claude streaming usage. Stored as-of: 2026-11-29. Confidence: high.

message_delta usage counters are cumulative snapshots and must not be summed as independent requests.

- [Primary source](https://platform.claude.com/docs/en/build-with-claude/streaming) — Streaming event types; check: message_delta

Limitations / unresolved evidence:

- Documentary evidence, not an observed live-provider experiment.
- Keep usage completeness separate from answer completion.

## REGRESSION_BOUNDARY

Provider: generic. Scope: canonical JSON versus original bytes. Stored as-of: 2026-11-29. Confidence: high.

RFC 8785 canonicalizes a JSON representation; this is not evidence of equality of original serialized HTTP bytes.

- [Primary source](https://www.rfc-editor.org/rfc/rfc8785.html) — JSON Canonicalization Scheme; check: serialization

Limitations / unresolved evidence:

- Capture-boundary policy is a design inference; provider-token equality remains unobserved.

## REGRESSION_HMAC

Provider: generic. Scope: HMAC API and construction. Stored as-of: 2026-11-29. Confidence: high.

HMAC is a keyed message digest. update calls concatenate data; compare_digest avoids content-short-circuit verification.

- [Primary source](https://docs.python.org/3.14/library/hmac.html) — HMAC.update / compare_digest; check: compare_digest
- [Primary source](https://www.rfc-editor.org/rfc/rfc2104.html) — HMAC construction; check: HMAC

Limitations / unresolved evidence:

- Framing and scope are project choices; HMAC is not encryption or authorization.

## REGRESSION_SNAPSHOTS

Provider: generic. Scope: documented Syrupy behavior. Stored as-of: 2026-11-29. Confidence: high.

Missing snapshots fail by default; updates require explicit snapshot-update behavior.

- [Primary source](https://github.com/syrupy-project/syrupy) — Usage > Basic Usage; CLI Options; check: snapshot-update

Limitations / unresolved evidence:

- Baseline governance is project policy; acknowledgement flags cannot authenticate humans.

## REGRESSION_ASSERTIONS

Provider: python. Scope: assert statement semantics. Stored as-of: 2026-11-29. Confidence: high.

Python optimization may omit assert statements; required public guards must not rely only on assert.

- [Primary source](https://docs.python.org/3.14/reference/simple_stmts.html#the-assert-statement) — The assert statement; check: optimization

Limitations / unresolved evidence:

- Explicit exceptions are the derived implementation recommendation.

## TELEMETRY_EXCLUSIONS

Provider: generic. Scope: OWASP logging guidance. Stored as-of: 2026-11-29. Confidence: high.

Logging guidance excludes or masks tokens, session IDs, sensitive personal data and keys, and sanitizes event data.

- [Primary source](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) — Data to exclude / event collection; check: Data to exclude

Limitations / unresolved evidence:

- Allowlisted numeric telemetry is a design safeguard, not proof arbitrary objects are harmless.

## TELEMETRY_FAILURES

Provider: generic. Scope: OpenTelemetry runtime principles. Stored as-of: 2026-11-29. Confidence: high.

Telemetry runtime failures should not become unhandled application exceptions; initialization may fail fast and self-diagnostics should expose failures.

- [Primary source](https://opentelemetry.io/docs/specs/otel/error-handling/) — Runtime principles / self-diagnostics; check: Runtime

Limitations / unresolved evidence:

- Reference guidance does not establish this package as OTel compliant.

## QUALITY_INDEPENDENCE

Provider: generic. Scope: agent evaluation methodology. Stored as-of: 2026-11-29. Confidence: high.

Code-based outcome checks, model graders and human graders evaluate different evidence; model graders require calibration and can be nondeterministic.

- [Primary source](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) — Design graders thoughtfully; check: graders

Limitations / unresolved evidence:

- A cache metric or AST equivalence cannot prove preserved application quality.

## QUALITY_PAIRED

Provider: generic. Scope: paired measurement. Stored as-of: 2026-11-29. Confidence: high.

Paired before/after analysis compares corresponding objects; paired resampling preserves corresponding indices.

- [Primary source](https://www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm) — Paired observations; check: paired
- [Primary source](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html) — paired parameter; check: paired

Limitations / unresolved evidence:

- Define sampling units; correlated turns are not automatically independent trials.

## SSE_FRAMING

Provider: generic. Scope: Server-Sent Events. Stored as-of: 2026-11-29. Confidence: high.

SSE is UTF-8 with blank-line event dispatch; data fields join with newlines. Transport chunks are not event boundaries.

- [Primary source](https://html.spec.whatwg.org/multipage/server-sent-events.html) — Parsing an event stream; check: data

Limitations / unresolved evidence:

- Provider DONE sentinels and usage semantics require provider-specific evidence.

## NORMALIZED_COUNTER_PRESENCE

Provider: litellm. Scope: Anthropic/Converse usage normalization observed in upstream source. Stored as-of: 2026-11-29. Confidence: high.

Provider transformations can supply normalized zero cache counters when native fields were absent or null. Presence in normalized output alone does not prove native reported zero.

- [Primary source](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/anthropic/chat/transformation.py) — AnthropicConfig.calculate_usage; check: cache_read_input_tokens
- [Primary source](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/bedrock/chat/converse_transformation.py) — _usage_count / transform_usage; check: cacheReadInputTokens

Limitations / unresolved evidence:

- Inspected mutable upstream source, not proof of installed-version or live-provider behavior.
- Report the observation surface and normalized-only/native-presence-unknown state.

## SDK_FIELD_PRESENCE

Provider: openai. Scope: OpenAI Python optional SDK fields. Stored as-of: 2026-11-29. Confidence: high.

Missing and explicit JSON-null fields can both have Python None values; model_fields_set distinguishes explicitly set instance fields. Serializers with different unset/null policies can collapse this distinction.

- [Primary source](https://github.com/openai/openai-python#how-to-tell-whether-none-means-null-or-missing) — How to tell whether None means null or missing; check: model_fields_set
- [Primary source](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/_models.py) — BaseModel.to_dict / model_dump; check: exclude_unset

Limitations / unresolved evidence:

- Inspected mutable upstream source, not proof of installed-version or live-provider behavior.
- Reconstructed instance presence is not authenticated wire provenance; preserve nested presence.

## BATCH_USAGE_ENVELOPES

Provider: generic. Scope: native OpenAI and Anthropic batch results. Stored as-of: 2026-11-29. Confidence: high.

OpenAI batch successes place response data under response.body and identify lines by custom_id. Anthropic successes use result.message.usage; errored/canceled/expired outcomes are documented as unbilled.

- [Primary source](https://developers.openai.com/api/docs/guides/batch) — Retrieving results; check: custom_id
- [Primary source](https://platform.claude.com/docs/en/build-with-claude/batch-processing) — Batch result types / billing; check: succeeded

Limitations / unresolved evidence:

- No universal free-error rule follows; distinguish batch wall time from per-call latency.
- Native Anthropic Message Batches reject zero-output prewarming; concurrent/out-of-order batch processing makes cache reuse best-effort. Verify batch eligibility separately from synchronous prewarming.

## LITELLM_BATCH_LINES

Provider: litellm. Scope: opt-in managed-batch callback declaration. Stored as-of: 2026-11-29. Confidence: high.

CustomLogger declares async_log_batch_line_items for completed batch parts when batch_line_item_callbacks is enabled; submission or polling hooks do not by themselves establish per-line usage.

- [Primary source](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/integrations/custom_logger.py) — async_log_batch_line_items; check: batch_line_item_callbacks
- [Primary source](https://docs.litellm.ai/release_notes/v1.108.0/v1-108-0) — Batches and files / PR 41691; check: 41691

Limitations / unresolved evidence:

- Inspected mutable upstream source, not proof of installed-version or live-provider behavior.
- Actual registration, dispatch, payload identity and deduplication need integration tests.

## LITELLM_CALLBACK_EXCLUSIONS

Provider: litellm. Scope: current Logging.should_run_callback source. Stored as-of: 2026-11-29. Confidence: high.

Callback selection can exclude ordinary custom loggers for no-log requests and honor dynamically disabled callbacks.

- [Primary source](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/litellm_core_utils/litellm_logging.py) — Logging.should_run_callback; check: no-log

Limitations / unresolved evidence:

- Inspected mutable upstream source, not proof of installed-version or live-provider behavior.
- A callback cannot count requests for which it is never invoked; preserve opt-out policy.

## SOURCE_ORIGIN_FRESHNESS

Provider: generic. Scope: HTTP cache semantics. Stored as-of: 2026-11-29. Confidence: high.

Age estimates time since generation or origin validation; absence of Age does not prove contact with origin. Request cache directives are advisory.

- [Primary source](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.1) — Age; check: Age
- [Primary source](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.1) — Request cache directives; check: request

Limitations / unresolved evidence:

- checked_at now does not prove source content was origin-fresh now.

## EVIDENCE_DEPENDENCY_COVERAGE

Provider: generic. Scope: project verification/report policy derived from provenance standards. Stored as-of: 2026-11-29. Confidence: flagged.

Determine applicable claims through referenced techniques, usage formulas, prices and recipes; assign every applicable claim a final confirmed/changed/unverified outcome, including unattempted facts.

- [Primary source](https://www.w3.org/TR/prov-dm/#term-Derivation) — Derivation and used entities; check: Derivation
- [Primary source](https://agentskills.io/specification#optional-directories) — Optional directories / progressive disclosure; check: references

Limitations / unresolved evidence:

- This dependency-closure algorithm is project policy, not prescribed by either cited standard.
- Structural completeness does not certify factual truth.

## EVIDENCE_ANCHORS

Provider: generic. Scope: Web Annotation evidence selectors. Stored as-of: 2026-11-29. Confidence: high.

Exact text with surrounding context can disambiguate evidence anchors; position-only selectors are brittle under content changes and source time/version matters.

- [Primary source](https://www.w3.org/TR/annotation-model/#text-quote-selector) — Text Quote Selector; check: TextQuoteSelector
- [Primary source](https://www.w3.org/TR/annotation-model/#time-state) — Time State; check: TimeState

Limitations / unresolved evidence:

- An anchor match is evidence location, not an automatic semantic assessment.

## EVIDENCE_SCHEMA_LIMIT

Provider: generic. Scope: JSON Schema 2020-12 semantics. Stored as-of: 2026-11-29. Confidence: high.

Format annotation and assertion are separate; URI/date syntax validation does not verify URL existence or the truth of the linked assertion.

- [Primary source](https://json-schema.org/draft/2020-12/json-schema-validation#section-7.2.1) — Format-Annotation and Format-Assertion; check: format

Limitations / unresolved evidence:

- The chosen validator must explicitly validate the required date and URI policy.

## BENCHMARK_CROSS_CONTAMINATION

Provider: generic. Scope: reported prompt-cache experimental methodology. Stored as-of: 2026-11-29. Confidence: high.

Concurrent experimental conditions sharing prompt prefixes can warm one another; the cited study distinguishes own-run reuse accounting from cross-condition cache effects.

- [Primary source](https://arxiv.org/html/2611.22238v1) — Own-cache accounting / Concurrent conditions share caches; check: Concurrent

Limitations / unresolved evidence:

- Paper methodology was inspected, not reproduced here.
- Routing hints are not proof of isolated residency; counterfactual overlap is not returned usage.

## RAG_TRIE_ORDERING

Provider: generic. Scope: CacheWeaver reported prompt-layer method. Stored as-of: 2026-11-29. Confidence: high.

CacheWeaver retains recent document sequences in a trie and orders retrieved evidence along an approximated reusable path before appending remaining documents in rank order.

- [Primary source](https://arxiv.org/html/2606.19667v1) — Sections 3.2-3.4 / Answer-Quality Invariance Checks / Limitations; check: CacheWeaver

Limitations / unresolved evidence:

- Research candidate only, not a verified product speedup or semantic-invariance guarantee.
- Position effects, reranker meaning, approximate residency and low temporal locality require review.

## AST_BYTE_COORDINATES

Provider: python. Scope: Python AST/tokenize source positions. Stored as-of: 2026-11-29. Confidence: high.

AST columns are UTF-8 byte offsets while tokenize positions count Unicode code points; unparse/untokenize do not guarantee original formatting preservation.

- [Primary source](https://docs.python.org/3.14/library/ast.html) — AST column offsets / unparse; check: col_offset
- [Primary source](https://docs.python.org/3.14/library/tokenize.html) — Token positions / untokenize; check: untokenize

Limitations / unresolved evidence:

- Use detected source encoding and explicit coordinate conversion or refuse unsupported encodings.

## CALL_ARGUMENT_ORDER

Provider: python. Scope: Python call expressions. Stored as-of: 2026-11-29. Confidence: high.

Arguments evaluate before a call; unpacked mappings can supply keywords and duplicate filled keywords raise TypeError.

- [Primary source](https://docs.python.org/3.14/reference/expressions.html#calls) — Calls; check: keyword

Limitations / unresolved evidence:

- Conservative transformer policy rejects opaque unpacking and unresolved/shadowed callees.

## ATOMIC_REPLACE_SCOPE

Provider: python. Scope: os.replace filesystem operation. Stored as-of: 2026-11-29. Confidence: high.

os.replace can fail across filesystems; documented atomic rename behavior describes an individual filesystem operation, not a multi-file transaction.

- [Primary source](https://docs.python.org/3.14/library/os.html#os.replace) — os.replace; check: atomic

Limitations / unresolved evidence:

- Preflight, backups and per-file restoration need tests; do not promise race-proof multi-file rollback.

## APPEND_ONLY_CONTEXT

Provider: openai. Scope: documented multi-turn prefix preservation. Stored as-of: 2026-11-29. Confidence: high.

Appending new messages and tool results preserves earlier context; editing earlier history can reduce reuse and newer models may discard following reasoning items.

- [Primary source](https://developers.openai.com/api/docs/guides/keep-prefix-unchanged) — What is a prefix change / integration updates; check: prefix
- [Primary source](https://developers.openai.com/api/docs/guides/reasoning) — Keeping reasoning items in context; check: original order

Limitations / unresolved evidence:

- Exact model/API compatibility applies; application quality still needs independent checks.

## TOOL_STABILITY

Provider: openai. Scope: supported native tool selection. Stored as-of: 2026-11-29. Confidence: high.

Stable tool definitions can be retained while tool_choice none disables calls or allowed_tools restricts a subset, instead of deleting definitions between requests.

- [Primary source](https://developers.openai.com/api/docs/guides/function-calling) — Tool choice / allowed_tools; check: allowed_tools

Limitations / unresolved evidence:

- Do not change the actual permitted tool set without explicit review and permission tests.

## ACTIONABLE_ALERTS

Provider: generic. Scope: Prometheus operational guidance. Stored as-of: 2026-11-29. Confidence: high.

Alerting guidance favors actionable user-visible symptoms, tolerance of brief fluctuations and monitoring the monitoring system itself.

- [Primary source](https://prometheus.io/docs/practices/alerting/) — Alerting / metamonitoring; check: symptoms

Limitations / unresolved evidence:

- Thresholds, minimum sample counts and alert actions are operator policy, not universal provider values.

## CONDITIONAL_REFRESH

Provider: generic. Scope: HTTP/GitHub conditional request behavior. Stored as-of: 2026-11-29. Confidence: high.

ETag or Last-Modified conditional requests can return 304 for an unchanged representation; this does not perform semantic reassessment of provider claims.

- [Primary source](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api#use-conditional-requests) — Use conditional requests; check: 304
- [Primary source](https://www.rfc-editor.org/rfc/rfc9111.html) — Validation; check: validation

Limitations / unresolved evidence:

- Digest/304 checks never advance last_successful_refresh by themselves.
