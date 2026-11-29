# R11 — Independent adversarial verification

Owner: /root/adversarial. Claimed 2026-11-29; completed 2026-11-29. Research-only; no product changes. Retrieved/as-of date for every source below: **2026-11-29**. Confidence is confidence in the cited documentation/schema, not a guarantee of live account availability. Read root AGENTS.md and coordination STATUS/TASKS before starting. Lead serializes shared board/log updates.

## Verdict

Reject a provider-family-only capability model. Match provider, API surface, model generation, deployment and request settings; unknown combinations need a verified capability or a manual recommendation. This is a project design inference from the incompatible documented controls below. No live provider experiment was run by this task.

## Independently verified claims

### OAI-GUIDE — OpenAI behavior and failure cases

Source: https://developers.openai.com/api/docs/guides/prompt-caching (official guide; sections Summary of model differences, Gotchas, Cache lifetime and Prompt cache keys).

High documentation confidence; live behavior untested:

- GPT-5.6+ supports explicit cache boundaries; automatic-only advice is obsolete.
- A static developer message plus changing user suffix can entirely miss that static prefix in implicit-only mode. Put a boundary at the reusable prefix; merely sharing tokens does not ensure a reusable entry was written.
- GPT-5.6+ minimum: 1,024 visible tokens. Earlier-model minima depend on request settings; a universal 1,024-token assertion is invalid.
- New controls use `prompt_cache_options`; earlier models use `prompt_cache_retention`.
- Minimum lifetime means eligibility for cache-read billing, not guaranteed KV reuse or lower latency.
- GPT-5.6+ keys separate cache accounting; older-model keys help routing. The older-model roughly 15 requests/minute/key guidance must not become a universal rotation policy.
- Caches do not cross organizations/processing regions; this alone does not establish application tenant isolation.
- GPT-6.2 Responses appends top-level `instructions` after input and charges them uncached; reusable instructions belong in the first developer input message.
- Read rates vary by model; write charges exist. Universal 90% savings claims fail.

### OAI-SDK-REQUEST — Independent schema corroboration

Source: https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_create_params.py . Actual source inspected: `ResponseCreateParamsBase.prompt_cache_options`, `prompt_cache_retention`, nested `PromptCacheOptions`.

High schema confidence:

- `PromptCacheOptions` documents GPT-5.6+ support, `mode` values `implicit`/`explicit`, default `ttl` of `30m`, up to four writes/request, and matching against the latest 80 conversation breakpoints without a content-block lookback limit.
- `explicit` disables the implicit boundary. This is not Anthropic's 20-block lookback algorithm.
- `prompt_cache_retention` documentation distinguishes maximum retention from minimum TTL; the two are independent. Its deprecation does not authorize replacing the field on older models.
- Generated SDK prose describing `prompt_cache_key` as caching “responses” is loose terminology. The provider guide distinguishes prefix reuse from generated-output reuse; do not implement response memoization on that prose.
- This is a moving `main` reference, not a pinned installed version or proof that LiteLLM forwards these fields.

### OAI-SDK-BREAKPOINT — Marker placement/shape

Source: https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_input_text_param.py . Actual source: `PromptCacheBreakpoint`, `ResponseInputTextParam`.

High schema confidence: a Responses text block accepts `prompt_cache_breakpoint` with required `mode: "explicit"`; optional `ttl` accepts `30m`/`12h`, inherits the request TTL when omitted, and marks an exact boundary rather than a rounded token block. A field on this Responses type does not prove that a LiteLLM Chat Completions path accepts the same block shape. Treat API translation as a separate verification task.

### OAI-SDK-USAGE — Do not throw away write costs

Source: https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_usage.py . Actual source: `InputTokensDetails`, `InputTokensDetailsCacheWriteTokensDetails`, `ResponseUsage`.

High schema confidence: Responses reports `cached_tokens`, `cache_write_tokens`, optional `cache_write_tokens_details` with `ttl_30m_tokens` and `ttl_12h_tokens`, alongside total input/output. A benchmark that only records cached input cannot calculate total caching cost. Preserve all raw fields and reject impossible/missing normalization rather than guessing zero. The recommendation is a design inference from the separate counters.

### ANT-GUIDE — Anthropic counterexamples

Source: https://platform.claude.com/docs/en/build-with-claude/prompt-caching (official guide; Automatic caching, Explicit cache breakpoints, Cache limitations, Cache storage and sharing).

High documentation confidence; live behavior untested:

- Top-level automatic `cache_control` exists; explicit-block-only advice is obsolete.
- The automatic boundary consumes one of four slots. Four explicit markers plus automatic control can error; different TTL at the last marked block can also error.
- Prefix construction orders tools, system, messages. Lookup checks at most 20 block positions per boundary, including the boundary itself. Earlier stable blocks must actually have been written, not merely be unchanged.
- Automatic mode can therefore miss stable content when only the last block changes; use an explicit stable boundary.
- Model/platform-specific minima are mandatory. Current table spans 512, 1,024, 2,048 and 4,096 tokens; do not assume all Opus/Sonnet models share one threshold.
- Lifetime runs from request start, so long streaming consumes the reuse window.
- Read-price multipliers have model exceptions; 0.1x is not universal.
- Organizations are isolated. Workspace isolation differs by deployment; a shared organization does not imply an application's tenants are isolated.

### ANT-SDK-REQUEST — Independent parameter corroboration

Source: https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/message_create_params.py . Actual source: `MessageCreateParamsBase.cache_control`, `diagnostics`.

High schema confidence: top-level optional `CacheControlEphemeralParam` is explicitly applied to the last cacheable block. `diagnostics.previous_message_id` requests cache-divergence explanation. This confirms request fields in the official Python schema; it does not demonstrate LiteLLM Router/proxy pass-through, deployment availability or successful cache use.

### ANT-SDK-TTL — Independent TTL corroboration

Source: https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/cache_control_ephemeral_param.py . Actual source: `CacheControlEphemeralParam`.

High schema confidence: required `type: "ephemeral"`; optional `ttl: "5m" | "1h"`; omitted TTL defaults to `5m`. Do not reuse these TTL strings for OpenAI.

### ANT-DIAGNOSTICS — Evidence and privacy limits

Source: https://platform.claude.com/docs/en/build-with-claude/cache-diagnostics (official feature guide; Response format, Reason types, Reading diagnostics alongside usage, Data retention).

High documentation confidence:

- Diagnostics must be opted into every compared request; first turn uses null prior ID. Structural divergence and actual cache hit are different observations.
- `cache_miss_reason: null` can mean comparison pending; no reason can coexist with zero cached tokens after expiry or below minimum. Neither establishes a hit.
- The feature can identify changed model, tools, system or earlier messages; changes in other prompt-affecting parameters can be unavailable rather than precisely identified.
- It stores brief fingerprints of hashes/token estimates, scoped to organization/workspace, rather than raw prompts. Diagnostics has qualified ZDR eligibility and is not HIPAA eligible; do not inherit caching's broader eligibility label.
- Availability is Claude API and Anthropic-managed Google Cloud, not every Claude deployment. SDK acceptance alone is insufficient.

## Contradictions and resolution

1. Prior generic OpenAI recipes (implicit-only, universal fixed-block caching, no write surcharge, universally useful key sharding) conflict with independently read current guide and SDK. Resolve through version/API-scoped capability records, never one broad OpenAI rule.
2. SDK shorthand “cache responses” could be misread as full response reuse. Resolve using the detailed provider prefix-caching guide; keep response caching a different feature with separate correctness rules.
3. Anthropic automatic top-level controls do not eliminate marker limits or static-boundary placement. Resolve using documented edge cases and lookup rules.
4. A cache-price hit does not prove a latency hit. Report both independently; use measured timing distributions.

## Implementation and adversarial acceptance recommendations

These are proposed project safeguards inferred from the evidence, not claims of existing functionality:

- Fail closed on unknown model/API/deployment combinations. Carry per-capability source/date plus exact known-model scope; avoid version-string comparisons predicting unknown models.
- Validate marker budget with existing markers and implicit markers included. Test conflicting TTLs, too-short prefixes, long gaps, changed tools, and a changed final user block.
- Include a negative fixture: stable system prefix plus changing user suffix, no stable write boundary. Adding a cache key alone must not be credited with fixing it.
- Never auto-relocate user-controlled context into privileged system/developer instructions. Message reordering, tool sorting and whitespace changes can affect semantics; flag them for review and preserve exact content. Caching docs recommend stability, not proof of semantic equivalence.
- Preserve per-tenant privacy boundaries and avoid PII in keys/reports. Provider cache key/accounting scope is not an authorization mechanism. Never infer safety of shared response caching from native prefix caching.
- Keep raw provider usage, API surface, model, region, marker config and latency metadata. Report unknown cost as unknown. Do not calculate a universal multiplier discount.
- Treat provider diagnostics as opt-in and capability-gated. Do not silently enable a feature with different data-handling eligibility.

## Remaining leads / limitations

L-R11-1 (high): confirm LiteLLM source/installed version forwards new OpenAI controls on each Chat/Responses/proxy/Router path. SDK schema is insufficient evidence.
L-R11-2 (high): compare guide/SDK behavior against live usage when provider credentials/network permit. No live result or guaranteed improvement established here.
L-R11-3 (medium): pin inspected SDK revisions. Attempted GitHub commit API lookup returned tool gateway concurrency 429; moving source URLs are explicitly recorded instead of inventing hashes.
L-R11-4 (high): future capability generation must preserve the distinction between data-handling eligibility of caching and optional diagnostics.

## Task update for lead

R11 | Independent high-stakes semantics verification | /root/adversarial | done | bootstrap | knowledge/notes/R11-adversarial.md

Reviewed two current provider guides, official request schemas, marker/TTL schemas, usage schema and diagnostics guide; disproved cross-generation defaults, found static-prefix miss and billing-versus-latency traps. No product code, no secrets, no live calls. Add the four leads above to the queue or explicitly resolve against other research notes.
