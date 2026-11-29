# R23 — Independent cloud and secondary-provider fact check

Task R23. Owner `/root/google`. Claimed/retrieved/completed **2026-11-29**. Research only; no product code or live calls. Read AGENTS.md, STATUS.md, TASKS.md, R04-cloud.md and R05-other-providers.md. Lead serializes task-board/log edits. Scope: independently reopen high-impact primary sources, attempt to disprove key limits/usage/routing, record remaining gaps. This is not a claim of exhaustive verification of every R04/R05 sentence.

## Fresh checks

| Claim checked | Result and impact | Primary source (all retrieved 2026-11-29) | Confidence |
|---|---|---|---|
| Bedrock prefix minimum is cumulative | Confirmed: preceding tools/system/messages count where applicable; there is no separate minimum between checkpoints. Too-short marked requests execute uncached. Preserve this distinction in planner and tests. | https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html | High documented |
| Bedrock Converse input totals | Confirmed disjoint sum `inputTokens + cacheReadInputTokens + cacheWriteInputTokens`; ordinary `inputTokens` excludes reads/writes. Do not use OpenAI-style subtraction on this schema. | Same AWS guide | High documented |
| Bedrock GPT-5.6+ | Confirmed Responses-specific explicit boundaries, four writes, 1,024 minimum, `30m` minimum TTL only, writes 1.25 times input price. Automatic default still exists; do not label all caching explicit-only. | Same AWS guide, OpenAI subsection | High documented |
| Azure key routing scope | Confirmed the live guide scopes same-key/about-15-RPM advice to **before GPT-5.6**. Do not propagate that threshold to new models or other providers. | https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/prompt-caching | High documented |
| Azure model/deployment support | Confirmed explicit breakpoints Standard GPT-5.6+, PTU-M GPT-6+; newer cache writes may charge. The guide says four writes, 50 read candidates. | Same Azure guide | High documented |
| Azure contradiction | REST still says 80 read candidates while how-to says 50; unresolved. Source precedence cannot establish actual backend rollout. | https://learn.microsoft.com/en-us/azure/foundry/reference/rest/create-response | High conflict existence; backend unknown |
| DeepSeek cache establishment | Confirmed fully matching persisted prefix units; common prefix may only become reusable on the third differing-suffix request after detection. Current page supplies no numeric storage interval. | https://api-docs.deepseek.com/guides/kv_cache/ | High documented |
| Mistral discrepancy | Confirmed prose says 64-token blocks/multiples while its example says 1,008 cached tokens; 1,008 modulo 64 is 48. Never validate real usage counters against an asserted multiple until clarified. | https://docs.mistral.ai/inference/conversations/advanced/prompt-caching | High conflict existence |
| xAI key/header | Confirmed `prompt_cache_key` and `x-grok-conv-id` work on both Chat and Responses; body key wins when both present. This establishes provider acceptance, not LiteLLM forwarding. | https://docs.x.ai/developers/advanced-api-usage/prompt-caching/maximizing-cache-hits | High documented |
| Fireworks affinity/isolation | Confirmed separate session-affinity versus `x-prompt-cache-isolation-key`/`prompt_cache_isolation_key`; separate routing alone is not assured isolation. Dedicated caches use response token headers. | https://docs.fireworks.ai/guides/prompt-caching | High documented |
| Groq minimum/usage | Confirmed model-dependent range 128–1,024; no precise per-model mapping established here. Prompt total contains nested `prompt_tokens_details.cached_tokens`. Do not install a universal numeric minimum. | https://console.groq.com/docs/prompt-caching | High documented |

## New material lead

The Azure Responses REST source exposes **`prompt_cache_options.prewarm`**, default false, described as preparing the prompt cache without output and overriding `generate` false. This was not covered in R04. **Do not automatically send it:** Azure deployment/model availability and billing are not established by inherited-looking reference text (the description says OpenAI). Queue provider confirmation and outbound/live testing. It could be a cleaner warming primitive on supported deployments, but this is a candidate, not a tested optimization. Source: https://learn.microsoft.com/en-us/azure/foundry/reference/rest/create-response, prompt_cache_options section. Confidence high schema presence, low service applicability; no behavior default warranted.

## Proxy-integration addendum: no blanket API-base rewrite

Design conclusion derived from endpoint/model distinctions above: preserve an application's configured provider/gateway base URL, transport, credentials, retry, fallback and deployment names unless the reviewed integration explicitly requires a change. A new local observability gateway cannot be inserted by globally rewriting every API base: Bedrock Converse and provider Responses APIs have different shapes; Azure uses deployment names; provider affinity headers and usage differ. Prefer supported callbacks/hooks at an existing LiteLLM boundary and a separately opted-in gateway with explicit transport allowlist. Before proposing any route change, capture metadata-only outbound behavior and compare model, call count, parameter propagation, stream termination and usage shape. Do not claim this proves semantic equivalence of arbitrary wrapper code. This is a conservative project integration policy, not a provider guarantee.

## Remaining gaps

- No live provider calls, billing or performance verified.
- AWS Nova exact `1K` interpretation remains unresolved; preserve provider notation rather than guessing 1,000/1,024. Model card checked: https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-micro.html.
- No new independent check of Together, Z.AI, Qwen, MiniMax or Moonshot in this five-minute pass; R05/source owners retain those tasks. No unsupported designation inferred.
- No deployed LiteLLM parameter pass-through validated; source acceptance and provider acceptance are separate.
- Azure 50/80 conflict and Mistral 64-block arithmetic conflict remain explicit. Never choose the convenient claim.
- Refresh the two new-model numeric capability branches before enabling transformations. An API field's presence alone does not establish deployment support.

## Lead handoff

R23 done/in review. Output `knowledge/notes/R23-factcheck.md`. Important result: R04/R05 correctly preserve most high-risk caveats; no safe basis to remove their unresolved conflicts. New lead: Azure prewarm parameter. Add proxy rule above to design and tests. No shared files or commits changed.
