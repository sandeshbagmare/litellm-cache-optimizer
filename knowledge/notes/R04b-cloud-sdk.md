# R04b Cloud SDK and schema corroboration

Owner: /root/cloud/cloud_sdk. State: completed. Claimed and retrieved: 2026-11-29. Scope: primary source code/schema corroboration only. No product changes, commits, or live provider calls.

## AWS source claims

Source S1: https://raw.githubusercontent.com/boto/botocore/develop/botocore/data/bedrock-runtime/2023-09-30/service-2.json (develop, retrieved 2026-11-29; not immutable). Confidence: high for schema at retrieval, not a guarantee of server/model acceptance.

- `CachePointBlock` requires `type`; its only enum is `default`. Optional `ttl` references `CacheTTL`, whose values are `5m` and `1h` (source lines 649-674).
- `CacheDetail` requires `ttl` and `inputTokens`; those input tokens represent cache creation (621-637).
- `TokenUsage` requires `inputTokens`, `outputTokens`, `totalTokens`. Optional counters are `cacheReadInputTokens`, `cacheWriteInputTokens`, `cacheDetails` (4722-4755).
- `cacheDetails` describes writes by TTL, sorted 1h before 5m; it is empty when no creation occurs.
- `ContentBlock`, `SystemContentBlock`, and `Tool` unions contain `cachePoint` (867, 4639, 4793). The schema does not establish every model's support or minima.

Technique (engineering inference): Validate the selected model/API separately from SDK field availability. Preserve TTL-specific creation counters for pricing and retain unknown/missing counters instead of assuming zero.

## OpenAI Python source claims

Source S2: https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_create_params.py (main, retrieved 2026-11-29; generated source, not immutable). Confidence high for current SDK surface only.

`ResponseCreateParamsBase` includes `prompt_cache_key`, `prompt_cache_options`, and `prompt_cache_retention`. `PromptCacheOptions` defines `mode` as implicit/explicit, `ttl` as 30m/12h, `prewarm` boolean and `comparison_response_id`. Its docstring states GPT-5.6+, up to four writes, latest 80 matching breakpoints and default 30m. `prewarm` disables generation; diagnostics require feature availability (lines 412-443). Do not assume an Azure deployment implements every SDK-typed field.

Source S3: https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/chat/chat_completion_content_part_text_param.py (main, retrieved 2026-11-29). Confidence high for current SDK surface.

Text parts accept `prompt_cache_breakpoint`; its mode is required and exactly explicit. Optional breakpoint TTL is 30m/12h and inherits request TTL when absent. The source describes exact unrounded boundaries (lines 9-32).

## Azure schema corroboration and conflict

Source S4: https://learn.microsoft.com/en-us/azure/foundry/reference/rest/chat-create-chat-completion (retrieved 2026-11-29). Confidence high for documented surface, medium for contradictory lookback statement.

The reference exposes `POST /openai/v1/chat/completions`, `prompt_cache_key`, retention in_memory/24h, and `prompt_cache_options` mode implicit/explicit with TTL 30m. It describes GPT-5.6+ controls and four writes. Its options documentation says latest **80** matching breakpoints. This contradicts the Azure how-to's **50**: https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/prompt-caching (also retrieved 2026-11-29). The REST page's wording mirrors upstream OpenAI source, suggesting shared schema text, but this is an inference, not a resolution. Keep lookback unknown or deployment-qualified until Microsoft clarifies or an experiment resolves it. Do not transfer OpenAI 12h Chat typings to Azure Chat; Azure's reference lists only 30m.

## Source-dependent pitfalls and open leads

- Pin immutable source revisions before release; current URLs are moving branch references.
- SDK validation is separate from transport forwarding, model acceptance, and actual cache reuse.
- No live cache-token or TTL behavior verified here. Shell network restrictions prevent provider experiments in this environment.
- Investigate Azure 50-versus-80 lookback with an official issue/support clarification and controlled requests beyond 50 markers.
- Check whether LiteLLM preserves new nested fields and response cache-write counters; schema presence cannot prove forwarding.

## Task update

R04b completed source corroboration. Added a new Azure documentation conflict; no unsupported claims accepted as runtime facts. Parent /root/cloud notified; lead owns shared board and log integration.
