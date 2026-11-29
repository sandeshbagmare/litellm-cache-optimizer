# R01 Anthropic prompt caching

Owner: /root/anthropic. State: complete for documented API semantics; live measurements unavailable. Claimed and retrieved: 2026-11-29. Primary docs and generated official SDK source were read, not merely search snippets. Confidence: high for documented contracts, not proof of successful provider execution.

## Sources

Every URL below was retrieved on 2026-11-29. Main-branch source is mutable; pin a commit before promoting a specific SDK-version guarantee.

- S1 https://platform.claude.com/docs/en/build-with-claude/prompt-caching ? primary mechanics, model minima, TTLs, mixed billing, lookback, prewarming restrictions.
- S2 https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/cache_control_ephemeral_param.py ? official input type and allowed TTLs.
- S3 https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/message_create_params.py ? official top-level automatic cache parameter and zero-output warmup support.
- S4 https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/text_block_param.py ? block-level marker type.
- S5 https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/usage.py ? read/write usage counters.
- S6 https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/cache_creation.py ? TTL-specific creation counters.
- S7 https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-use-with-prompt-caching ? tool ordering, deferred tools, server-tool loops.
- S8 https://platform.claude.com/docs/en/build-with-claude/cache-diagnostics ? opt-in request fingerprint comparison, limitations and interpretation.
- S9 https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/diagnostics_param.py ? request diagnostics shape.
- S10 https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/cache_miss_reason.py ? discriminated response reasons.
- S11 https://platform.claude.com/docs/en/models/overview ? corroborates current model families; never reject unfamiliar names from memory.
- S12 https://platform.claude.com/docs/en/build-with-claude/thinking ? cross-reference for model-specific thinking and cache interactions; no universal thinking invalidation rule accepted here.

## Verified mechanical contract (S1; compact paraphrase)

Order: tools, system, messages. Writes exist only at marked prefix endpoints; reads search prior writes, not arbitrary stable content. Limit: four markers; automatic caching consumes one. Lookback checks twenty positions including the marked endpoint; consecutive tool-use/result runs count specially on Claude API. Retain an older endpoint when growth exceeds the window.

Short prefixes silently miss. Documented direct-API minima:

| Model | Minimum tokens |
|---|---:|
| Sonnet-4.6, Sonnet-4.5, Opus-4.8, Sonnet-5 | 1024 |
| Opus-4.7, Mythos-Preview | 2048 |
| Opus-4.6, Opus-4.5, Haiku-4.5 | 4096 |
| Opus-5.5, Sonnet-5.5, Haiku-5.5, Opus-5 | 512 |

This is a selected table, not exhaustive model support. Check platform availability independently. Default TTL: five minutes; optional: one hour. Reads refresh TTL from request start. Longer TTL markers precede shorter ones. Five-minute writes cost 1.25 times base input; hourly writes cost twice base. Read multipliers vary by model; never assume universal 0.1. Automatic plus four explicit markers, or mismatched final-marker TTLs, fails. A prior response must start before concurrent reuse. Thinking/empty-text/sub-content markers are restricted.

## Input and output source contracts (S2-S6)

`CacheControlEphemeralParam` requires `type="ephemeral"`; optional `ttl` accepts exactly `"5m"` or `"1h"`, default `"5m"` (S2). Top-level `cache_control` marks the last eligible block automatically (S3). `TextBlockParam` accepts an optional cache-control value (S4).

Official usage carries `cache_creation_input_tokens` and `cache_read_input_tokens`, both optional, plus `input_tokens` and `output_tokens` (S5). TTL creation breakdown uses `ephemeral_1h_input_tokens` and `ephemeral_5m_input_tokens` (S6). Derive total input from uncached input + reads + creations, and retain raw provider totals to diagnose inconsistent gateways (S1 usage section). Do not count TTL breakdown again after adding aggregate creations.

S3 documents `max_tokens=0` as a warmup request. S1's prewarming section requires an explicit shared-prefix endpoint rather than the varying placeholder. Before proposing this option, consult that section's rejection list: streaming, enabled extended thinking, structured output format, forced/any tool choice, and Message Batches. This operation is not an automatic default; compare expected cold-start benefit against billed input and write cost.

## Tool-source findings (S7)

A marker on the last tool covers preceding tool definitions. On toolsets including MCP, computer use and browser use, mark the toolset entry; the marker follows the expanded definition. Putting it inside member configs is unsupported. Multiple markers inside a batch action still consume separate marker slots even when they land on the same batch endpoint.

Deferred tool definitions enter conversation history as tool references, preserving the earlier prefix. This is a supported alternative to changing always-loaded tools every turn, subject to application correctness and provider feature support. Strict grammar construction and deferred loading are separate concerns.

When caching is enabled, server-tool iterations add internal five-minute result breakpoints. Consequently, TTL-specific usage can include five-minute writes even if application markers all specify one hour. Do not label that usage as a dropped TTL without investigating server tools.

Changes to tools invalidate the hierarchy; web-search/citation toggles affect system/messages; tool-choice and parallel-use settings affect messages. Thinking and effort effects depend on model. No blanket recommendation to toggle them is safe.

## Diagnostics findings (S8-S10)

This newer feature substantially improves audit evidence. Send `diagnostics={"previous_message_id": None}` on the first request and the preceding response ID thereafter. Only opted-in requests retain fingerprints. Inspect `diagnostics.cache_miss_reason`; streaming places diagnostics in `message_start`.

Known reason variants: `model_changed`, `system_changed`, `tools_changed`, `messages_changed`, `previous_message_not_found`, `unavailable` (S10). These are structural comparisons, not cached-token measurements. A null diagnostics value is ambiguous on the initial request; a null reason can mean pending comparison. Best-effort lookup can expire and is scoped to organization/workspace. Use actual read counts alongside diagnostics. The current platform list is Claude API and Google Cloud Anthropic-managed, not every deployment.

Implementation proposal: offer a small opt-in diagnostic observer through a supported LiteLLM callback only after confirming passthrough; report reason strings and token totals, never raw prompts or response IDs unnecessarily. Do not assume LiteLLM preserves this new field before its own source/tests confirm it.

## Concrete implementation techniques (design proposals)

1. Resolve capability by provider + exact model + deployment; unknown model means unknown threshold, not unsupported.
2. Offer automatic caching for append-only conversations, explicit stable-prefix markers for independent requests with changing tails. Preserve existing markers and count all slots before proposing additions.
3. Validate request structure, marker eligibility, TTL ordering and known minimum; never pad or change semantics automatically.
4. Separate byte-stable tools/instructions from per-session and per-call material. Any actual relocation needs review because prompt order may affect behavior.
5. Retain an older history breakpoint when the source-proven lookback limit makes it necessary; do not rewrite earlier conversation objects.
6. Treat warmup and longer TTL as costed, optional plans. A new user message after a stable independent prefix is not equivalent to append-only history.
7. Attribute misses using sanitized usage and optional provider diagnostics before making latency/cost claims.

## Contradictions and pitfalls

- Search-index versions of S1 include a legacy Bedrock automatic-caching exception; opening the canonical current page no longer contains it. Resolution: current canonical page is primary for direct API; defer Bedrock availability to AWS documentation and deployment-specific probes. Search snippets are insufficient evidence.
- S1 contains an illustrative usage object with input/read/create totals that should not be used to override its explicit total-input formula. Preserve counters independently and reject impossible normalized totals rather than copying example numbers.
- Memory-era assumption that Anthropic only has block-level markers is contradicted by S3's top-level typed field and S1 automatic mode.
- Model-independent read-price multiplier is contradicted by S1's per-model exceptions. Store rates separately from mechanics and stamp them.
- Main-branch SDK source validates parameter names, not availability in an arbitrary installed historical LiteLLM or SDK version.

## Experiments and evidence limits

No provider calls were run in this narrow research task. Documentation/source agreement does not prove provider behavior in this environment. The root already observed forbidden shell network sockets. Live repeated-prefix, expiration, mixed-TTL, diagnostics and marker-window probes remain required when authenticated network access exists. Do not publish projected savings as measurements.

## Leads and task handoff

- High: verify LiteLLM top-level `cache_control`, `diagnostics`, and `max_tokens=0` passthrough for direct/Router/proxy/wrapper paths.
- High: independently verify platform-specific minima and automatic-caching support in AWS/Vertex integrations.
- Medium: pin SDK commit for reproducible source evidence.
- Medium: verify diagnostics fingerprint retention empirically; docs give no exact public duration.
- Medium: investigate current server-tool internal cache charges during per-iteration benchmark accounting.

Task update: R01 done; output knowledge/notes/R01-anthropic.md; no product code, manifests, credential access, shared coordination edits, or commits performed. Lead should add this note to index and queue leads above.
