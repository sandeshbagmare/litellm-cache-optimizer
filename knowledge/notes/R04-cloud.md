# R04: AWS Bedrock and Azure OpenAI

Owner: /root/cloud. State: completed research; two unresolved specification conflicts. Claimed and completed: 2026-11-29. Retrieval date for every source below: **2026-11-29**. No live provider experiments ran: shell networking is restricted and no provider credentials were used. Confidence describes documentary support, not observed deployment behavior. Research output only; no product code.

## Source register and supported claims

### B1: AWS prompt-caching user guide

URL: https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html
Kind: official provider documentation. Confidence: high, except semantic-scope caveat below. Concise paraphrase:

- Bedrock supports model/API-specific implicit and explicit caching. Eligibility does not guarantee hits.
- Checkpoint minima apply cumulatively across the preceding prompt, never to the gap since the previous checkpoint. Below-minimum requests still execute without caching.
- Cache reuse needs stable prefixes. Cross-region routing and requests started before the first response can cause additional writes.
- Anthropic accepts Converse `cachePoint`, content `cache_control`, or supported-model top-level automatic `cache_control`. Automatic placement consumes one checkpoint slot. Longest-prefix lookup examines approximately twenty preceding content blocks. Longer-TTL checkpoints precede shorter ones.
- Nova implicit reuse is neither reported in cache usage nor billed as cache reads.
- OpenAI GPT-5.6+ Bedrock models use explicit `prompt_cache_breakpoint`, `prompt_cache_options.mode`, four writes, a 1,024-token minimum, and only `30m` minimum TTL; cache-write price is 1.25 times ordinary input. Converse does not support their explicit caching. Earlier GPT models use automatic caching without write fees.
- Converse total input is `inputTokens + cacheReadInputTokens + cacheWriteInputTokens`; Responses `input_tokens` already includes reads and writes.
- Model cards and endpoint/API selection govern support. On-demand endpoints support caching; batch inference does not.

### B2: AWS CachePointBlock API reference

URL: https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_CachePointBlock.html
Kind: official API schema. Confidence: high. Paraphrase: `type` is required and its valid value is `default`; optional `ttl` has schema values `5m` and `1h`. Schema membership does not establish that every model accepts both. B1 requires omitting `ttl` for models supporting only default five-minute caching; model cards take precedence over the broad schema when planning a request.

### B3: AWS TokenUsage API reference

URL: https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_TokenUsage.html
Kind: official API schema. Confidence: high for field names, medium for total accounting without B1. Paraphrase: optional integer `cacheReadInputTokens` and `cacheWriteInputTokens` report reads and writes. Optional `cacheDetails` contains TTL-specific writes, ordered longest TTL first. The short `inputTokens` description is generic and does not spell out cached exclusions; use B1's explicit cached-accounting formula rather than double-counting or ignoring cache categories.

### B4: AWS Sonnet 4.6 model card

URL: https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-sonnet-4-6.html
Kind: official model-specific documentation. Confidence: high. Paraphrase: on `bedrock-runtime`, this named model supports Converse and Invoke, explicit caching with a 1,024-token cumulative threshold, up to four checkpoints, five-minute or one-hour TTL, and `system`, `messages`, `tools` checkpoint fields. Its feature list does not advertise implicit caching. Do not transfer these limits to unrelated Claude models merely because they share a provider.

### B5: AWS Nova Micro model card

URL: https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-micro.html
Kind: official model-specific documentation. Confidence: high. Paraphrase: `amazon.nova-micro-v1:0` supports Converse/Invoke on `bedrock-runtime`. Explicit caching has a 1K-token minimum, four checkpoints, five-minute TTL, `system`/`messages` fields, and a 20K-token caching maximum. It supports implicit and explicit caching. Preserve the provider's `1K` notation until a tokenizer-backed experiment resolves an exact integer interpretation; do not invent binary versus decimal precision.

### B6: AWS quota accounting guide

URL: https://docs.aws.amazon.com/bedrock/latest/userguide/quotas-token-burndown.html
Kind: official operational documentation. Confidence: high. Paraphrase: runtime metrics distinguish `InputTokenCount`, `CacheReadInputTokenCount`, `CacheWriteInputTokenCount`, and `OutputTokenCount`. Quota accounting includes ordinary input, cache writes, and model-specific output burndown; cache reads do not contribute. This is quota accounting, not the billing formula. Keep quota, token-volume, and monetary metrics separate.

### A1: Azure prompt-caching how-to

URL: https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/prompt-caching
Kind: official provider documentation; displayed last-updated 2026-11-06. Confidence: high for deployment/model separation, medium for disputed lookback/key applicability.

Concise paraphrase:

- GPT-5.6+ Standard deployments support explicit breakpoints; PTU-M requires GPT-6+. Older models reject the new controls with HTTP 400.
- New TTLs are minimum lifetimes; old `prompt_cache_retention` is a maximum-retention policy and deprecated for new models. Older in-memory caches usually expire after five-to-ten inactive minutes, at most one hour after last use. Supported older extended retention is at most twenty-four hours; GPT-5.5 defaults to extended.
- At least 1,024 matching prefix tokens are needed. Older hits grow in 128-token increments; GPT-5.6+ does not use this rounding.
- GPT-5.6+ reports `cache_write_tokens` alongside `prompt_tokens_details.cached_tokens`; new-model writes may cost extra. Do not assume universal free writes.
- The fresh page restricts key/approximately-fifteen-requests-per-minute routing guidance to pre-5.6 models. Cached snippets contradict this scope.
- The how-to says reads consider fifty latest breakpoints; current REST references say eighty. Unresolved.
- Caches are not shared across Azure subscriptions; this is not a substitute for application tenant authorization.

### A2: Azure Chat Completions REST reference

URL: https://learn.microsoft.com/en-us/azure/foundry/reference/rest/chat-create-chat-completion
Kind: official API reference. Confidence: high for parameter/schema presence, medium for disputed lookback.

Paraphrase: `/openai/v1/chat/completions` accepts a deployment name as `model`. It exposes `prompt_cache_key`, `prompt_cache_retention` values `in_memory`/`24h`, and GPT-5.6+ `prompt_cache_options`. Options support modes `implicit`/`explicit` and TTL `30m`; default implicit mode chooses one automatic boundary. Up to four boundaries can be written; explicit mode suppresses the implicit boundary. Its matching description says eighty latest conversation breakpoints without a content-block lookback limit. This conflicts with A1, so the product should not encode a numerical lookback as settled Azure behavior.

### A3: Azure Responses REST reference

URL: https://learn.microsoft.com/en-us/azure/foundry/reference/rest/create-response
Kind: official API reference. Confidence: high for parameter/schema presence, medium for disputed lookback.

Paraphrase: `/openai/v1/responses` exposes `prompt_cache_options` for GPT-5.6+; minimum TTL values are `30m` and `12h`. `input_text`, `input_image`, and `input_file` content blocks expose `prompt_cache_breakpoint` with mode `explicit` and optional per-breakpoint TTL inheriting the request TTL. Boundaries are exact rather than rounded. The reference describes four writes, default implicit placement, and eighty latest match candidates. Deployment support must still be checked against A1; schema support alone is not a guarantee for every model/deployment.

### S1: SDK/source corroboration

See [R04b-cloud-sdk.md](R04b-cloud-sdk.md) for independently browsed current botocore service-model and OpenAI Python SDK definitions. The note distinguishes SDK serialization support from actual Azure service deployment support.

## Concrete implementation techniques (design inferences)

These are proposed engineering decisions derived from the sources, not experimentally verified improvements:

1. Key capabilities by **provider, model, endpoint/API and deployment type**. B4/B5 and A1-A3 demonstrate why provider-only defaults are insufficient.
2. Never map Anthropic `cache_control` blindly into every Bedrock request. Detect Invoke/Converse/Responses transport first (B1-B5).
3. Normalize usage into separate ordinary/read/write token fields, retaining raw provider usage and an accounting-schema identifier. For Converse add the three disjoint categories; for OpenAI-style totals subtract included cached categories only once (B1/B3/A1).
4. Classify unknown Nova implicit hit metrics as **unobservable**, never zero measured reuse (B1/B5).
5. Propose markers only when tokenizer-backed cumulative prefix size exceeds the specific model minimum. Do not pad instructions merely to hit thresholds (B1/B4/B5; latter is a project safety decision).
6. Keep write cost and TTL dimensions in the capability record and report. Cache warming and retry scatter can increase writes rather than save money (B1/A1).
7. Resolve tenant scopes before deriving stable cache keys. A provider subscription boundary does not establish application-level authorization (A1 plus project security policy).
8. Store unresolved numerical limits as unknown and attach the conflict evidence instead of selecting a convenient value (A1 versus A2/A3).

## Worked request shapes (documentation illustrations, not executed)

Converse cache marker for a supported model: `{"cachePoint": {"type": "default", "ttl": "1h"}}` appended after stable content (B2/B4). Omit TTL on a five-minute-only model (B1/B5).

Azure new-model Chat Completions options: `{"prompt_cache_options": {"mode": "explicit", "ttl": "30m"}}`, with `prompt_cache_breakpoint: {"mode": "explicit"}` on the last reusable supported content block (A1/A2). Use the deployment name; never send these fields to an older model (A1/A2).

## Contradictions and resolutions

- **C-R04-1: Azure match lookback 50 versus 80.** A1 says fifty; A2/A3 say eighty. Independent SDK review found eighty in upstream source. Neither source establishes actual Azure backend rollout; **unresolved**, no hard-coded limit. Live deployment/API-version experiment or authoritative correction required.
- **C-R04-2: Azure key guidance scope.** Search/indexed variants attach `prompt_cache_key` and approximately fifteen RPM to GPT-5.6+. Direct fresh A1 says **before** GPT-5.6. Fresh primary text wins over snippets, but exact new-model routing behavior remains unknown. Never rotate keys randomly or encode a universal fifteen-RPM threshold.
- **C-R04-3: Generic inputTokens description versus cached accounting.** B3 generic prose is insufficient; B1 explicitly defines disjoint Converse categories. Use that formula and preserve raw usage. This is documentary resolution, not live verification.
- **C-R04-4: Broad cache TTL reset wording versus new-model minimum TTL.** B1 introductory wording describes hit-reset TTL, whereas its OpenAI subsection states a minimum thirty-minute lifetime. Treat TTL semantics as model-specific; do not promise sliding or maximum retention for every model.
- **C-R04-5: Schema TTL values versus model support.** B2 permits `5m`/`1h`, but B1 says omit TTL on five-minute-only models. Validate model capabilities in addition to JSON schema.

## Remaining leads and stop conditions

- High: live Azure known-prefix experiment to resolve fifty/eighty boundary limit and key-routing version scope. Need provider credentials, supported deployment, and working network. Until then retain explicit uncertainty.
- High: live Converse accounting experiment to compare raw token totals and LiteLLM normalized fields on cache write/read. Need Bedrock credentials/model access.
- Medium: verify exact Nova `1K` minimum with official CountTokens followed by boundary calls; do not guess decimal/binary interpretation.
- Medium: provider-source changes can outpace LiteLLM support for new OpenAI-style breakpoints. Assigned LiteLLM track must verify current pass-through before automatic transformation is allowed.
- Dismissed for this track: copying headline percentage cost/latency reductions. They are workload-dependent marketing upper bounds and are not measurements of this product.

## Task completion update for lead

R04 | AWS Bedrock and Azure semantics | /root/cloud | in review | sources browsed; R04b corroboration | knowledge/notes/R04-cloud.md
Log: 2026-11-29 /root/cloud researched seven cloud documentation/API/model-card source groups and delegated independent SDK corroboration; identified two Azure specification conflicts and multiple accounting/model-scope pitfalls; no product code or live provider calls.
