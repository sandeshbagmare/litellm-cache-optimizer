# R08 ? Measuring prompt caching without misleading the user

Owner: `/root/measurement`. State: completed; ready for lead review. Claimed and retrieved: **2026-11-29**. No product code was created. The claim register below distinguishes source facts from proposed engineering policy. Live provider execution was not performed by this researcher; the lead reported shell networking blocked. Offline arithmetic is explicitly not a live cache experiment.

## Claim register and primary evidence

All claims below were checked by web opening the linked primary documentation/source on 2026-11-29. Confidence is high for the retrieved document/source, not a promise that a particular installed LiteLLM version implements current main. Source files on `main` are mutable: pin the installed package version and capture its commit/release for production reproducibility.

### M01 ? Native Anthropic and normalized LiteLLM must not be confused

**High.** [Anthropic prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) defines three disjoint input buckets: `input_tokens` for ordinary input, `cache_creation_input_tokens` for cache writes, and `cache_read_input_tokens` for reads. Total input is their sum. Cache performance appears in response `usage`, or `message_start` when streaming. Therefore treating native `input_tokens` as inclusive undercounts input.

Independent source-code corroboration: [LiteLLM AnthropicConfig transformation.py](https://github.com/BerriAI/litellm/blob/main/litellm/llms/anthropic/chat/transformation.py), usage construction around lines 3100?3190: adds read/write buckets to native input before setting normalized `prompt_tokens`; exposes details `cached_tokens`, `cache_creation_tokens`, `cache_creation_token_details`. It also exposes raw aliases. **Never add raw aliases a second time to normalized `prompt_tokens`.** Server-side iterations are summed in this transformer; do not also aggregate that summary with the individual iterations.

### M02 ? OpenAI writes are now a first-class usage bucket

**High, API/model dependent.** [Current OpenAI caching guide](https://developers.openai.com/api/docs/guides/prompt-caching) documents GPT-5.6+ `input_tokens_details.cache_write_tokens` and mixed-lifetime `cache_write_tokens_details.ttl_30m_tokens` / `ttl_12h_tokens`. Ordinary input equals inclusive input minus reads minus writes. The guide's mixed example yields $0.01515 using its illustrative rates. Lifetimes have different total write rates, so do not bill writes again as ordinary input. Do not use the guide's sample rates as a model price table.

Independent schema corroboration: [openai-python ResponseUsage](https://github.com/openai/openai-python/blob/main/src/openai/types/responses/response_usage.py) contains `input_tokens`, `output_tokens`, `input_tokens_details.cached_tokens`, `cache_write_tokens` and per-TTL fields. [CompletionUsage](https://github.com/openai/openai-python/blob/main/src/openai/types/completion_usage.py) contains inclusive `prompt_tokens`, `completion_tokens`, and optional nested `cached_tokens` / `cache_write_tokens`. Both SDK objects are generated from OpenAPI. Older responses can omit optional fields; absence is not an observed zero.

### M03 ? A native Bedrock shape has separate cache fields

**High for schema; verify model behavior with recorded/live evidence.** [Bedrock TokenUsage API](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_TokenUsage.html) documents `inputTokens`, `outputTokens`, `totalTokens`, `cacheReadInputTokens`, `cacheWriteInputTokens`, and optional TTL-separated `cacheDetails`. [LiteLLM AmazonConverseConfig.transform_usage](https://github.com/BerriAI/litellm/blob/main/litellm/llms/bedrock/chat/converse_transformation.py), around lines 2820?2874, distinguishes Converse camelCase fields from Anthropic-shaped fields and adds native input+cache reads+cache writes for normalized inclusive input. It recognizes `cacheReadInputTokenCount` and `cacheWriteInputTokenCount` aliases for other paths. Do not assume one generic Bedrock wire shape or use native `totalTokens` to infer a bucket omitted by the provider.

### M04 ? Gemini usage depends on API generation

**High.** [GenerateContent token guide](https://aistudio.google.com/docs/tokens?generate-content=true) documents `usage_metadata.prompt_token_count`, `candidates_token_count`, `thoughts_token_count`, `total_token_count`, and `cached_content_token_count`; preflight `count_tokens` returns input only. [Google Python SDK types](https://github.com/googleapis/python-genai/blob/main/google/genai/types.py) is the independent schema lead for verification; the very large file was opened but the exact UsageMetadata class was not isolated during this task, so do not count it as completed independent semantic verification.

[Current Interactions caching guide](https://aistudio.google.com/docs/caching) instead exposes `usage.total_cached_tokens`. These APIs must not share an adapter based solely on provider name. The [GenerateContent caching guide](https://aistudio.google.com/docs/caching?generate-content=true) makes storage duration an explicit billing component in addition to cached input and ordinary input/output, and states that implicit caching does not apply alongside an explicit cache. Cache-object lifecycle events must enter cost accounting separately; generation token usage alone cannot measure total explicit-cache cost. This was shared with the Google research owner for cross-checking.

### M05 ? DeepSeek reports hit and miss input directly

**High.** [DeepSeek context cache guide](https://api-docs.deepseek.com/guides/kv_cache/) documents `usage.prompt_cache_hit_tokens` and `prompt_cache_miss_tokens`. It describes best-effort persistence, including detection of a shared prefix after earlier differing requests. A two-request benchmark can miss a mechanism that only produces a hit on a later request. [DeepSeek token usage guide](https://api-docs.deepseek.com/quick_start/token_usage/) says actual API-returned token usage is authoritative over character/token conversion estimates. Do not label a character-count estimate as measured tokens.

### M06 ? Streams need final usage and completion state

**High.** [OpenAI stream options SDK source](https://github.com/openai/openai-python/blob/main/src/openai/types/chat/chat_completion_stream_options_param.py) states `stream_options.include_usage=true` yields a final usage chunk for the whole request; other chunks have null usage; interruption may omit the final chunk. Missing final usage must stay unknown, not zero. [Anthropic streaming docs](https://platform.claude.com/docs/en/build-with-claude/streaming) state `message_delta.usage` is cumulative, describe stream error events, and document `get_final_message()` accumulation. Do not sum cumulative snapshots or assume HTTP success means a complete stream.

### M07 ? Response-cache hits differ from provider prefix hits

**High.** [LiteLLM Prometheus source](https://github.com/BerriAI/litellm/blob/main/litellm/integrations/prometheus.py), `_resolve_provider_cache_tokens` around lines 2068?2122, explicitly separates provider read/write metrics from LiteLLM response-cache `cache_hit`. It prefers explicit provider fields, falling back to nested aliases only if the explicit field is absent. An explicit 0 must not be replaced by a stale nonzero nested value. Current source names `litellm_provider_cache_read_input_tokens_metric` and `litellm_provider_cache_creation_input_tokens_metric`; search snippets/documentation showed different names, so verify installed-version metrics rather than copying a remembered name.

### M08 ? Supported observations avoid monkey patching

**High.** [LiteLLM custom callbacks](https://docs.litellm.ai/docs/observability/custom_callback) documents `CustomLogger` sync/async success and failure hooks, `response_cost` as calculated cost, `cache_hit` as response-cache state, and access to transformed inputs through `kwargs["additional_args"]["complete_input_dict"]`. Its examples print full inputs; **the optimizer must not copy that logging behavior**. Use metadata-only observations by default. [Python time documentation](https://docs.python.org/3/library/time.html#time.perf_counter_ns) defines a monotonic short-duration performance counter; use differences of `perf_counter_ns()` rather than wall-clock subtraction for client latency.

## Proposed normalized measurement contract (engineering policy)

This is a proposed design, not a claim that providers emit this schema. Use a tagged raw envelope: `schema_version`, `origin` (`live_provider`, `recorded_provider`, `simulation`, `estimate`), `provider`, `endpoint`, `usage_format` (`litellm`, `anthropic_messages`, `openai_responses`, `openai_chat`, `bedrock_converse`, `gemini_generate_content`, `gemini_interactions`, `deepseek_chat`), exact model/deployment identifier, LiteLLM/provider SDK versions, capability snapshot hash, source URLs/as-of date, experiment ID, condition, repetition, session pseudonym, attempt number, route/deployment, status, UTC timestamp. Never infer usage format just from `input_tokens` existing.

Normalized fields: `input_total`, `cache_read`, `cache_write_total`, `cache_writes_by_ttl`, `ordinary_input`, `output_total`, `reasoning_output` (subset where applicable), `storage_token_seconds`, `ttfb_ms`, `first_content_ms`, `elapsed_ms`, `usage_complete`, `response_cache_hit`, `provider_request_made`, `cost_estimate`, `cost_source`, `currency`, `price_snapshot`. Numeric usage can be null when unreported. Costs should use decimal arithmetic, never float accumulation for accounting. Report malformed negative/inconsistent values rather than clamping them to plausible results. Validate reads+writes <= inclusive total; validate per-TTL writes sum when complete. Unknown ordinary input must remain unknown if a disjoint bucket is missing.

For native Anthropic: inclusive total = ordinary+reads+writes. For already-normalized LiteLLM and OpenAI: ordinary = inclusive total?reads?writes. Alias selection uses presence, not truthiness. Never sum native+normalized values for the same request. Native Gemini and DeepSeek write usage is not established here: mark write bucket unavailable rather than claiming there were no writes.

Keep request-level metrics separate from *attempt* metrics: retries/fallbacks can incur latency and cost without an ultimate successful response. Record every failed or partial attempt and known usage. Unknown billed usage is an explicit uncertainty; do not assert failure means free. Keep end-to-end user latency, upstream service latency, first byte, and first semantic content separate. A metadata event is not the first generated token.

### Definitions and formulas

Definitions are project policy; input bucket semantics are supported by M01?M07.

- Token-weighted hit rate = sum(cache_read) / sum(input_total), on requests with complete comparable usage; publish coverage numerator/denominator and unknown counts. A request-hit rate = count(read>0)/count(observed requests) is a separate metric.
- Cacheable-portion hit rate = sum(read attributed to an explicitly defined stable cacheable prefix)/sum(eligible prefix tokens). Never invent eligibility from total input; publish how the prefix/token count was determined.
- Ordinary input price `p_u`, read price `p_r`, TTL-specific write price `p_w[t]`, output price `p_o`: input estimate = `(U*p_u + R*p_r + sum(W[t]*p_w[t]))/1_000_000`; output separately. Explicit storage adds `sum(cached_tokens*storage_hours*price_per_token_hour)`. Tool charges, long-context tiers, residency and service-tier factors are separate line items when present. An unknown rate produces unknown total cost, not $0. LiteLLM `response_cost` remains a calculated estimate, not a provider invoice.
- Input-cost reduction = 1?optimized_input_estimate/baseline_input_estimate, only for a nonzero baseline and matched pricing. Actual end-to-end cost includes output, retries, cache writes, storage, warmups and keep-alives.
- Warming break-even in a simplified no-storage example with normalized write multiplier `w` and read multiplier `r`: total uses `n` must satisfy `n > (w?r)/(1?r)` when r<1. This is arithmetic, not a universal provider recommendation; include measured arrival rate and expiration in any real decision.

## Controlled benchmark protocol (engineering policy)

1. Freeze exact model/deployment/endpoint, version, price/capability snapshots, transport, tool schemas, sampling/output limits, concurrency, corpus and request schedule. Do not mix models/providers into one unexplained result.
2. Preflight tokenizer/count endpoint where supported; ensure the *prefix* exceeds the particular model's minimum, not merely total prompt. Mark any token estimate clearly.
3. Create two semantically equivalent conditions. Baseline is current layout; optimized makes only accepted reviewed structural changes. Reuse the same prompts/turns and output caps. Preserve role priority and authorization boundaries; changing text/role hierarchy invalidates a pure caching comparison.
4. Record a cold write and at least 20 sequential repeats per independent session; publish both warmup-inclusive and warm-only metrics. Sequential prefix experiments wait for first response availability. DeepSeek needs >2 calls. Choose enough independent sessions to characterize variation; 30 is a proposed initial benchmark budget, not a statistical guarantee.
5. Prevent baseline/optimized cross-contamination with *semantically identical, fixed* namespace material placed consistently for a condition where safe, isolated projects where available, or expiration. Document that a random cache key can itself alter routing/behavior; never claim an automatic cache is definitely cold without usage evidence. Disable LiteLLM response cache or tag and exclude its hits from provider-prefix analysis.
6. Run prefix identical/changed-first/changed-last, tool-order, JSON-key-order, whitespace, explicit marker count/placement, growth/compaction, retry/fallback and route-affinity scenarios. Test below minimum and wrappers stripping params. TTL tests should use timestamped start events and bounded follow-ups around supported expiration windows; no simulated wait is a provider TTL result.
7. Alternate conditions in blocks or independent session runs; publish order, connection reuse and observed concurrency. Report median, p95 and sample count for first-content and elapsed latency separately, plus uncertainty across sessions. Low output caps help isolate prefill but do not prove production end-to-end speedups.
8. Export raw **metadata** JSONL with returned usage and timings, not prompts, keys, tenant IDs or full response bodies. Store prompt fingerprints only with an experiment-local secret/salt when identifying low-entropy private material could leak information. Preserve enough sanitized configuration to replay on an example corpus.
9. Compute paired aggregate results from complete samples, separately list failures/unknown usage, and produce uncertainty plus blockers. An input change with improved cache tokens but altered answer quality is not an accepted optimization; run application-specific behavioral checks.

## Numeric fixture targets defined before implementation

These targets describe a deterministic fixture cache, **not a provider promise**. For each direct, Router, proxy and wrapped fixture: 20 calls, an 8,192-token reusable prefix, 2,048-token dynamic suffix, first cold call then 19 reusable calls. Baseline deliberately places changing data before the prefix, preventing reuse. Prefix tokens are generated/countable fixture symbols, not a universal tokenizer.

Expected optimized read = 155,648; write = 8,192; ordinary = 40,960; total input = 204,800; token-weighted hit rate = 76%; cacheable hit rate = 95% including warmup, 100% after warmup. With **illustrative fixture-only** relative prices ordinary=1, write=1.25, read=0.1, weighted input is 66,764.8 versus baseline 204,800, a 67.4% reduction. Set target >=95% eligible hits and >=65% illustrative input cost reduction. Latency target for the real live harness remains descriptive until observed; no artificial deterministic speedup should enter the product's measured-provider results.

Wrapper fixture must first demonstrate blocked cache parameters or unstable prefix, record a blocker, apply only an explicitly accepted minimal extension, then reach the same fixture target. Multi-route cold starts and TTL expiration fixtures should intentionally fall below targets with precise attribution rather than masking misses.

## Research experiment executed

[research/R08-normalization-experiment.json](../../research/R08-normalization-experiment.json) records a locally executed Python/Decimal arithmetic check: **7 assertions passed**. It reproduces the documented OpenAI mixed-TTL $0.01515 example, proves the native Anthropic versus LiteLLM inclusive total 100,050 without double counting, preserves authoritative explicit zero, and computes the fixture target above. It makes no provider calls, measures no real cost, and measures no latency improvement. The exact method is arithmetic using the stated inputs; product tests should preserve these cases.

## Contradictions and open leads

- C-M01: Search snippet for LiteLLM Prometheus showed `litellm_input_cached_tokens_metric`; opened current source names `litellm_provider_cache_read_input_tokens_metric`. Resolution: source/version-specific adapters; do not publish one metric name as universal. Lead should cross-check the installed version.
- C-M02: Historical OpenAI automatic-only assumptions omit current cache writes and TTL buckets. Resolution: current official guide plus generated SDK agree; capability model must key on exact endpoint/model/version.
- L-M01 high: Resolve exact Google Interactions full usage and output/thought breakdown against its API schema; caching page alone verifies only total_cached_tokens.
- L-M02 high: Native Bedrock inclusive/exclusive accounting should receive a recorded response test per selected model; API wording alone is broad, LiteLLM source explicitly adds read/write buckets.
- L-M03 medium: Pin immutable source commit links for audited LiteLLM/openai-python files when dependency releases are selected; mutable-main evidence must remain timestamped.
- L-M04 high: Live experiments require functioning provider network access and authorized configured keys; this task did not inspect or export secret values. Failure to run live tests must remain visible in final acceptance coverage.

## Handoff

R08 completed: claim register, normalized schema, formulas, live protocol, numeric fixture targets and offline arithmetic artifact. Lead owns task-board/log/index updates. Suggested next task: independent adversarial review specifically for double counting, missing usage coercion, streaming cumulative snapshots, and cost silently becoming zero.
