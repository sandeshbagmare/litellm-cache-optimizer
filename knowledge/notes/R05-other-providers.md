# R05 — Other caching providers

Task: R05. Owner: `/root/other_providers`. State: completed, pending lead review. Claimed and researched: **2026-11-29**. No product code. Primary documentation and LiteLLM source were browsed; **no live provider experiment was run**. Lead serializes shared coordination updates.

## Accepted provider facts

Each row paraphrases named primary sources retrieved on 2026-11-29. Unknown means not established, not unsupported. High confidence means explicit current primary documentation, not live verification.

| Provider | Enablement / routing | Minimum / retention | Raw usage | Evidence |
|---|---|---|---|---|
| DeepSeek | Automatic disk cache; complete persisted prefix units. Responses `prompt_cache_key` and `prompt_cache_retention` unsupported and silently ignored. | Current guide gives no numeric minimum. Construction takes seconds; unused entries usually cleared hours to days; best effort. | Chat `usage.prompt_cache_hit_tokens`, `usage.prompt_cache_miss_tokens`; Responses `usage.input_tokens_details.cached_tokens`. | High [S01,S02]; minimum unknown. |
| xAI | Exact prefix; same `prompt_cache_key` routes same server; equivalent `x-grok-conv-id` header accepted Chat/Responses; body key wins. | Minimum unknown. Can be evicted any time due to load/restarts; no guaranteed TTL. | Chat `usage.prompt_tokens_details.cached_tokens`; Responses `usage.input_tokens_details.cached_tokens`; gRPC SDK `usage.cached_prompt_text_tokens`. | High [S04–S07]; LiteLLM propagation unverified [S09]. |
| Mistral | Stable `prompt_cache_key` improves likelihood; preserve prefix and key; exclude secrets/sensitive data from key. | Guide states 64-token blocks and no hits below 64, but example contradicts granularity; do not enforce arithmetic. TTL unknown. | `usage.prompt_tokens_details.cached_tokens`; 0 or omitted on miss; `prompt_tokens` total input. | High key/usage [S03,S08]; medium granularity, C01. |
| Fireworks | Automatic per guide. Routing affinity via `x-session-affinity`, `prompt_cache_key`, or `user`. Actual isolation via `x-prompt-cache-isolation-key` / `prompt_cache_isolation_key`. | Usually minutes, potentially hours; load/model/deployment dependent. Minimum unknown. | Dedicated response headers `fireworks-prompt-tokens`, `fireworks-cached-prompt-tokens`. Serverless shape not checked. | High [S10]; no live verification. |
| Together | Automatic serverless/dedicated; optional stable `prompt_cache_key` groups routing; dedicated key also sets deployment stickiness. | Model-dependent minimum/granularity; docs say not to rely on one threshold. Roughly hour, best effort. | Nested `usage.prompt_tokens_details.cached_tokens` or top-level `usage.cached_tokens` by model. | High [S11]. |
| Groq | Automatic supported models; no manual clear/disable. Current model list: `openai/gpt-oss-20b`, `openai/gpt-oss-120b`, `openai/gpt-oss-safeguard-20b`. | Minimum 128–1024 by model; 2 hours without use. | `usage.prompt_tokens_details.cached_tokens`; total `prompt_tokens`. | High docs [S12]; exact model threshold mapping unknown. |
| Z.AI | Implicit caching without configuration. | Numeric minimum/TTL unknown. | `usage.prompt_tokens_details.cached_tokens`. | High existence/usage, medium matching semantics [S13]. |

LiteLLM's current index lists these providers plus MiniMax, Moonshot and Qwen/DashScope [S14,S15]. Provider-route existence does not prove cache parameter forwarding or every hosted model's cache support.

## Mechanics and implementation implications

### DeepSeek: persisted units

Current guide [S01] describes units persisted at input/output boundaries, detected common prefixes, and unspecified fixed intervals. A later request must fully reuse a saved unit. Its changing-question RAG example says the first two requests miss, then the third reuses the detected prefix. Benchmarks must log all establishment calls separately from steady state. The historical 2024 announcement [S16] mentions 64-token storage units; current documentation omits that number and describes changed matching under Sliding Window Attention. Keep current minimum unknown. Do not inject another provider's breakpoints or key/retention controls; Responses silently ignores unsupported controls [S02].

### Routing is not isolation

xAI says changing affinity key cannot reliably force a miss [S07]. Fireworks has a separate isolation key, while session key changes only sticky routing [S10]. Capability data therefore needs separate affinity, isolation and force-miss controls. Hashing a session key is not an access boundary. Fireworks discusses timing-attack exposure on shared dedicated caches [S10]. Application authorization must remain independent.

### LiteLLM source observations

- Mistral `get_supported_openai_params` includes `prompt_cache_key` for provider `mistral`; `_SENT_AS_IS` and mapper copy it [S08]. This is current mutable main, not proof for older installed releases.
- Current xAI Chat supported-parameter list omits `prompt_cache_key`; mapper copies listed parameters with explicit tools/max-token cases [S09]. Treat as a likely blocker until an outbound transport test. Header route is a candidate only after header forwarding is verified [S05].
- DeepSeek transformation reconstructs assistant `reasoning_content` from stored provider fields, otherwise inserting a placeholder [S17]. Source-level history equality alone cannot establish provider-visible history equality.

### Rendered prefix and safe recommendations

Together defines matching after chat-template rendering, including tools/images and rendered reasoning settings [S11]. Stable serialization/tool order, preserved thinking, append-only history and stable model selection are candidates. They are not blanket automatic edits: role/order changes can affect meaning. Measure actual usage and show minimal reviewed diffs; never promote untrusted context into system role simply because a cookbook does so.

### Cost is endpoint/model-specific

Mistral states reads cost 10% of ordinary input [S03]. xAI varies by model and long-context threshold [S06]. Fireworks discounts vary, Together models without cached input pricing have no token discount, and dedicated Together endpoints bill GPU time [S10,S11]. Groq batch/cache discounts do not stack; cached tokens are removed from limits after processing [S12]. Universal cost/rate-limit claims are unsafe. Use dated rate inputs and label estimated cost separately from observed billed cost.

## Contradictions

**C01 Mistral arithmetic:** Same guide [S03] says cached counts are multiples of 64 but example gives 1008, and local arithmetic gives 1008 / 64 = 15.75. Preserve the discrepancy; do not reject real counters that violate the stated granularity. Live controlled tests or vendor clarification required.

**C02 DeepSeek historical minimum:** [S16] documents 2024 units, [S01] is current and describes changed persistence. Resolution: current minimum unknown; exclude historical prices/performance numbers from current product promises.

**C03 Z.AI similarity wording:** Guide says identical or highly similar content without defining algorithm [S13]. Publish existence and usage, not a semantic-cache correctness claim.

**C04 xAI client forwarding:** Provider accepts key [S05], current Chat mapper lacks it [S09]. Provider feature and client pass-through are different. Require captured outbound request and installed-version tests; no monkey patch proposed.

The short research deadline did not permit independent second-source or live verification of every limit. High-confidence documentation facts still need fresh review before becoming behavior-changing defaults.

## Experiments to queue, not run

1. DeepSeek three suffix variants sharing long prefix, then exact repeat: collect per-call hit/miss tokens after completed responses and establishment delay; test first-token/tool changes [S01].
2. Mistral stable-key vs omitted-key, prefixes around documented block sizes: resolve granularity contradiction from observed counters [S03].
3. xAI installed LiteLLM: mock/capture outbound key and header propagation before paid calls [S05,S09].
4. Fireworks dedicated: same prefix across distinct isolation keys vs distinct routing keys, inspect dedicated headers [S10].
5. Together/Groq usage fixtures: nested and top-level counters, endpoint pricing, batch discount stacking [S11,S12].

## Leads and coordination handoff

- High, delegated: Qwen mode differences, Qwen4 explicit and Responses Session cache [S18]. `/root/other_providers/qwen` writes `knowledge/notes/R05-qwen.md`.
- High, queued: Mistral arithmetic live/vendor verification; xAI installed-version transport/header test.
- Medium, unresolved: MiniMax/Moonshot official mechanics. Guessed official URLs inaccessible. LiteLLM release notes identify cache-capable model leads, not mechanics proof; do not mark unsupported.
- Medium, queued: Fireworks serverless usage field/model prices; pin mutable main references to actual tested commits.
- Medium, discovered: LiteLLM cache-aware routing [S19] distinguishes affinity from inspecting live pod caches; internals agent should review.

Lead update: R05 in progress → in review. Output this note, four contradictions and above leads. No shared coordination file overwritten; no commit made.

## Primary bibliography

All retrieved **2026-11-29**. Descriptions below identify what was learned; no observed provider performance claims.

- **S01** [DeepSeek Context Caching](https://api-docs.deepseek.com/guides/kv_cache/) — persisted units, counters, lifecycle. High explicit docs.
- **S02** [DeepSeek Responses API](https://api-docs.deepseek.com/guides/responses_api/) — unsupported cache controls ignored, Responses usage. High.
- **S03** [Mistral Prompt caching](https://docs.mistral.ai/inference/conversations/advanced/prompt-caching) — key, usage, ratio, inconsistent block example. High except granularity medium.
- **S04** [xAI How It Works](https://docs.x.ai/developers/advanced-api-usage/prompt-caching/how-it-works) — prefix/server behavior, non-guarantee. Updated November 23, 2026; high.
- **S05** [xAI Maximizing Cache Hits](https://docs.x.ai/developers/advanced-api-usage/prompt-caching/maximizing-cache-hits) — key/header precedence, endpoint examples. Updated November 23, 2026; high.
- **S06** [xAI Usage and Pricing](https://docs.x.ai/developers/advanced-api-usage/prompt-caching/usage-and-pricing) — counter paths, model/long-context prices. Updated November 23, 2026; high.
- **S07** [xAI Best Practices and FAQ](https://docs.x.ai/developers/advanced-api-usage/prompt-caching/best-practices) — append-only, eviction, key cannot force miss. Updated November 23, 2026; high.
- **S08** [LiteLLM Mistral source](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/mistral/chat/transformation.py) — supported list and map pass key, lines94–96,192–210,298–300; high source observation, mutable main.
- **S09** [LiteLLM xAI Chat source](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/xai/chat/transformation.py) — list143–184 lacks key; mapper206–231; high observation, medium end-to-end inference.
- **S10** [Fireworks Prompt caching](https://docs.fireworks.ai/guides/prompt-caching) — affinity/isolation, dedicated headers, privacy, lifetime. High docs, not experiment.
- **S11** [Together Prompt caching](https://docs.together.ai/docs/inference/chat/prompt-caching.md) — rendered prefix, variability, affinity, usage, billing. High docs.
- **S12** [Groq Prompt Caching](https://console.groq.com/docs/prompt-caching) — models, limits, expiry, counters, stacking. High docs.
- **S13** [Z.AI Context Caching](https://docs.z.ai/guides/capabilities/cache) — implicit cache/usage; matching undefined. High existence, medium mechanism.
- **S14** [LiteLLM Provider Index](https://docs.litellm.ai/docs/providers/) — route inventory, not cache proof. High inventory.
- **S15** [LiteLLM Developer Role](https://docs.litellm.ai/docs/completion/developer_role) — OpenAI-compatible provider list. High inventory.
- **S16** [DeepSeek historical launch](https://www.deepseek.com/en/news/context-caching/) — 2024 64-token unit, excluded from current defaults. High historical only.
- **S17** [LiteLLM DeepSeek source](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/deepseek/chat/transformation.py) — reasoning reconstruction/placeholder. High source observation, mutable main.
- **S18** [Alibaba Context Cache](https://docs.modelstudio.console.alibabacloud.com/en/model-studio/context-cache) — Qwen modes and separate Qwen4/Responses leads; delegated.
- **S19** [LiteLLM Cache-Aware Routing](https://docs.litellm.ai/docs/proxy/cache_aware_routing) — search-discovered distinction; full review delegated/deferred.
