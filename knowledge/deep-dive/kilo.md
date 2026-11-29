# Kilo Code prompt construction and cache controls

Retrieved 2026-11-30 (Asia/Kolkata). The canonical repository is [Kilo-Org/kilocode](https://github.com/Kilo-Org/kilocode). The analyzed `main` commit is [`a070c104494e3fec0ad40bddbfccbfe45e828873`](https://github.com/Kilo-Org/kilocode/commit/a070c104494e3fec0ad40bddbfccbfe45e828873) (the `git ls-remote` `main` tip at retrieval; commit timestamp 2026-11-29T17:40:41+01:00). The root [LICENSE](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/LICENSE) is MIT (copyright notices for Kilo Code 2026 and opencode 2025).

This note reports what the pinned source and tests contain. It does not claim a current provider cache hit, cost reduction, latency improvement, or quality change. No upstream test suite was run and no live provider request was made for this review.

## Prompt construction

The request loop is in [`packages/opencode/src/session/prompt.ts`](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/session/prompt.ts). In `runLoop`, Kilo creates per-turn environment and memory caches, obtains non-compacted session messages, applies the Kilo queue scope and summary trimming, and converts the retained messages to model messages. It then gathers environment, memory, optional board instructions, the configured instruction system, MCP instructions, and skills before calling the request handler with the assembled system array, messages, tools, model, permissions, and output format. See [per-turn cache/queue setup](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/session/prompt.ts#L1547-L1570) and [system assembly and handler call](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/session/prompt.ts#L1805-L1868).

The final system sequence is assembled from dynamic context and user/project configuration, so its byte prefix can change when environment details, editor context, memory, MCP instructions, skills, mode, or permissions change. The source has an explicit environment-details cache concern: editor context is injected into messages before model conversion and can be cached in the turn loop ([injection call](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/session/prompt.ts#L1818-L1825)). This is a source-level stability observation, not a measured cache-miss rate.

Kilo's documented customization surfaces are described in [custom instructions](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/kilo-docs/pages/customize/custom-instructions.md). Agent prompts are injected into the system prompt. Project instruction files include `AGENTS.md`, `CLAUDE.md`, and `CONTEXT.md`; global Kilo instructions can be loaded from `~/.config/kilo/AGENTS.md`. These inputs are therefore part of the prompt-prefix stability surface.

## Cache-marker implementation

Provider-specific lowering is in [`packages/opencode/src/provider/transform.ts`](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/provider/transform.ts). `message()` decides whether to call `applyCaching` for Anthropic/Claude-like models, Alibaba, and selected first-party OpenAI/Azure/Kilo Gateway models ([gate](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/provider/transform.ts#L550-L576)). If the Anthropic SDK already requested automatic cache control, Kilo avoids adding the same manual markers.

`applyCaching` marks up to the first two system messages and the last two non-system messages ([implementation](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/provider/transform.ts#L412-L485)). The provider option shapes are:

- Anthropic and OpenRouter: `cacheControl: { type: "ephemeral" }`.
- Bedrock: `cachePoint: { type: "default" }`.
- OpenAI-compatible routes: `cache_control: { type: "ephemeral" }`.
- Copilot: `copilot_cache_control: { type: "ephemeral" }`.
- Alibaba: `cacheControl: { type: "ephemeral" }`.
- Eligible first-party OpenAI/Azure/Kilo routes: `promptCacheBreakpoint: { mode: "explicit" }` under the OpenAI/Azure provider option.

For content-array messages on routes using content-level options, Kilo scans backward for a content part that is neither a tool-approval request/response nor text beginning with `<environment_details>`. Anthropic and Bedrock message-level-option routes bypass this scan. If the scan finds no eligible part, it falls back to the final content part, which can be environment-details text; approval parts still fail the following part-level assignment check. The scan can therefore keep trailing environment details outside a selected boundary, but this is conditional and does not guarantee that the earlier prefix is byte-identical ([selection and fallback](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/provider/transform.ts#L449-L485)).

The explicit OpenAI-family breakpoint gate is deliberately narrow ([`supportsPromptCacheBreakpoint`](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/provider/transform.ts#L368-L410)). It permits first-party `openai`, `azure`, `azure-cognitive-services`, and `kilo` routes only when the model is GPT-5.6 or newer (or GPT-6+), excludes likely ChatGPT subscription routes, and rejects custom OpenAI endpoints because they may reject `prompt_cache_breakpoint` (the source comment references issue #13285). A provider identifier or marker in the prepared message therefore does not prove that the upstream accepts or honors it.

The same transform adds session-scoped cache keys for SDK/provider combinations that support them. `setCacheKey` defaults to enabled and can be disabled with `providerOptions.setCacheKey: false`; OpenAI-family SDKs generally receive `promptCacheKey`, DeepInfra/Cerebras receive `prompt_cache_key`, and selected provider overrides can force the behavior ([cache-key lowering](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/provider/transform.ts#L1604-L1688)). OpenAI-compatible routes are intentionally excluded from undocumented cache-key injection in the current tests. The Kilo Gateway path uses `{ caching: "auto" }` at the gateway option layer.

## Tests and history

The pinned provider transform tests are in [`packages/opencode/test/provider/transform.test.ts`](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/test/provider/transform.test.ts). Cache-focused coverage includes:

- gateway suppression and non-gateway Anthropic behavior ([lines 3650-3825](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/test/provider/transform.test.ts#L3650-L3825));
- GPT-5.6 explicit breakpoint placement, pre-5.6 exclusion, and placement before trailing environment details ([lines 3825-3956](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/test/provider/transform.test.ts#L3825-L3956));
- exclusion for a likely ChatGPT subscription and cache-key defaults/opt-outs ([cache-key tests near the start](https://github.com/Kilo-Org/kilocode/blob/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/test/provider/transform.test.ts#L49-L357)).

These tests inspect transformed messages/provider options. They do not establish a provider-side cache hit, effective TTL, billed price, or latency reduction.

Two upstream records document cache-prefix failure modes and fixes:

- [Issue #12942](https://github.com/Kilo-Org/kilocode/issues/12942) reports a previous user message being mutated: `environment_details` was removed and typed content collapsed to a string, changing the prefix for later Anthropic requests. The issue links [PR #13022](https://github.com/Kilo-Org/kilocode/pull/13022), which closed it; the report is evidence of a historical bug, not a fresh reproduction at this pin.
- [Issue #14761](https://github.com/Kilo-Org/kilocode/issues/14761) discusses keeping the prompt prefix stable across turns and agent switches. It identifies mode reminders and conditional editor context as inputs that can alter the prefix. This is an upstream feature discussion and should not be treated as an independently measured cache miss rate.

The repository's [file history for `transform.ts`](https://github.com/Kilo-Org/kilocode/commits/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/provider/transform.ts) and [file history for session prompt construction](https://github.com/Kilo-Org/kilocode/commits/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/session/prompt.ts) are useful follow-up links when refreshing this note.

## Practical limits

- Cache markers are provider dialects, not a cross-provider guarantee. A route can drop, reject, reinterpret, or ignore a marker.
- Explicit OpenAI breakpoints are restricted by provider, endpoint, model generation, and subscription heuristics; custom endpoints are intentionally not assumed compatible.
- Kilo's marker policy covers selected system/message boundaries, but dynamic environment, editor, memory, MCP, skill, mode, permission, and queue changes can still alter bytes before a boundary and invalidate reuse.
- A session cache key names a cache namespace; it does not make different request prefixes equivalent and does not prove a hit.
- The cited issue reports describe possible or historical regressions. They are not provider measurements and should be kept separate from source-level facts.
- This review ran no Kilo upstream tests and made no paid or live provider calls. Cache-read/write counts, effective retention, cost, latency, and output quality remain unverified.
