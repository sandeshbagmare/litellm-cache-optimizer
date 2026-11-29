# R09 Open-source coding-agent cache implementation survey

Task: R09. Owner: /root/oss_agents. State: research complete, leads listed below. Claimed and read AGENTS/status/tasks before work. Retrieved/as-of: **2026-11-29**. Lead owns shared coordination/commit updates.

## Evidence boundaries

These are observations of upstream source and tests, not guarantees about provider service behavior. Moving branch URLs must be pinned or reverified before durable release claims. Source was browsed through the web tool because shell networking was blocked. Tests were read, not executed; no live-provider results were produced by this track. High confidence means implementation and its test agree. A bug report alone establishes an observed complaint, not a proven root cause. Cline details are in companion R09a-cline.md.

## OpenCode: central policy and capability-specific lowering

**Claim OSS-01 (high, source and tests):** `packages/ai/src/cache-policy.ts` resolves an unspecified policy to automatic placement, and a placement-free TTL object to automatic placement with that TTL. Its preferred boundaries are final tool definition, first and last distinct system parts, and conversation tail. `countHints` and one shared budget account for manual markers before filling automatic slots. The implementation preserves preexisting hints; `markMessageAt` uses a final text block or final cacheable block, so tool-result-only turns are eligible. It skips compaction and effort content. `markMessages` skips effort/tool update marker messages when selecting a tail. `cachePartAt` makes replacement messages rather than mutating input.

Source: [cache-policy.ts](https://github.com/anomalyco/opencode/blob/dev/packages/ai/src/cache-policy.ts), functions `resolve`, `markMessageAt`, `countHints`, `applyCachePolicy`, approximately lines 26?51, 122?206. Retrieval 2026-11-29. Paraphrase, not provider policy.

**Claim OSS-02 (high, tests):** `cache-policy.test.ts` asserts compiled wire placement, manual TTL preservation, total four-marker budget, namespace leaf handling and repeat-application identity/idempotency. When manual/system/tool hints consume the budget, the tail remains unmarked. It tests route-specific cache marker wire forms rather than merely checking an intermediate annotation.

Source: [cache-policy.test.ts](https://github.com/anomalyco/opencode/blob/dev/packages/ai/test/cache-policy.test.ts), tests around lines 39?109, 260?290, 354?437, 467 onward. Retrieval 2026-11-29.

**Claim OSS-03 (high for code, not universal provider support):** `RESPECTS_INLINE_HINTS` filters route families. `gatewayPolicy` treats Anthropic and Qwen differently; other OpenRouter upstreams default to no marker placement. Source comments warn that a Gemini tail marker can cause a new cache write every step and that Qwen ignores tool-definition markers. This must be cross-checked against official gateway/provider facts before a product recommendation. Source: same [policy file](https://github.com/anomalyco/opencode/blob/dev/packages/ai/src/cache-policy.ts), approximately lines 55?85. Retrieval 2026-11-29.

**Claim OSS-04 (high for issue lifecycle, medium for historical cause):** OpenRouter issue #39009 was first closed after explicit-policy support, then a follow-up reported missing default automatic placement and cites #52110 as the subsequent fix. Lesson: exercising explicit cache configuration does not test the default route. [Issue #39009](https://github.com/anomalyco/opencode/issues/39009), retrieved 2026-11-29. The issue contains maintainer follow-up dated 2026-09-29. Do not describe all current OpenCode builds as broken.

**Claim OSS-05 (high for upstream report; unreplicated numerical result):** v2.3.2 release notes describe moving GPT-6.2 Responses system instructions into a leading developer message across Responses routes, with a project-reported Copilot example dropping uncached input from approximately 14,000 to 3 tokens per step. These are upstream numbers, not this repository's measurement. [Releases](https://github.com/anomalyco/opencode/releases), v2.3.2 dated 2026-11-18, PRs #64542/#64544, retrieved 2026-11-29. It confirms that even familiar field ordering needs current model-specific verification.

## Aider: volatility layers and bounded prefix warming

**Claim OSS-06 (high, direct source):** `ChatChunks.all_messages` orders system, examples, readonly files, repository map, completed conversation, editable chat files, current messages and reminder. `add_cache_control_headers` marks examples (or system), repo map (or readonly files), and chat files, at chunk ends. `cacheable_messages` returns only the prefix through the final marked message. Source: [chat_chunks.py](https://github.com/Aider-AI/aider/blob/main/aider/coders/chat_chunks.py), entire small module, especially lines 14?59; retrieved 2026-11-29. No direct cache-specific test was located within the allotted scan; high confidence describes observed code, not correctness under every content shape.

**Claim OSS-07 (high, direct source):** `Coder.warm_cache` only schedules when cache headers, configured ping count and permission flag are enabled. The delay is 295 seconds by default with environment override; each bounded ping sends `litellm.completion`, `stream=False`, `max_tokens=1`, and only `cacheable_messages()`. Exceptions are warned. Retrieved [base_coder.py](https://github.com/Aider-AI/aider/blob/main/aider/coders/base_coder.py), `warm_cache`, approximately lines 1236?1284, on 2026-11-29. This is a paid request design, not evidence that warming saves money. Never adopt its interval as a provider TTL fact.

**Claim OSS-08 (high, direct source):** `ChatSummary.summarize_real` summarizes a head while retaining a recent tail; `summarize_all` separately sends summary instructions and a textual history. Source: [history.py](https://github.com/Aider-AI/aider/blob/main/aider/history.py), lines 30?113; retrieved 2026-11-29. This preserves a tail, not the full original prefix. Our audit must model compaction as a prefix transition and measure its cost separately.

## Continue: strategies, conversion and missed edges

**Claim OSS-09 (high, source):** `AnthropicApi._convertBody` converts to provider shape before applying a configurable strategy, defaulting to `systemAndTools`, then applies last-two-user-turn marking unless strategy `none`. Source: [Anthropic adapter](https://github.com/continuedev/continue/blob/main/packages/openai-adapters/src/apis/Anthropic.ts), lines 67?81; retrieved 2026-11-29. A wrapper can alter cache metadata after the application constructs messages; trace at the final request boundary.

**Claim OSS-10 (high, source):** `AnthropicCachingStrategies.ts` implements `none`, `systemOnly`, `systemAndTools` and `optimized`. Default strategy clones message content before annotating, marks system and final tool, then invokes turn marking. The optimized strategy uses a character/4 token estimate and a >500 threshold; these are its heuristic, not verified provider minima. Source: [strategies](https://github.com/continuedev/continue/blob/main/packages/openai-adapters/src/apis/AnthropicCachingStrategies.ts), approximately lines 4?165; retrieved 2026-11-29.

**Claim OSS-11 (high, tests):** strategy tests cover selecting only the last two user turns, skipping string-content turns, preserving the original input body and capping system/tool placement for four system blocks. The latter test uses string user content; it does not demonstrate a global cap when additional array user-content blocks are marked. Source: [strategy tests](https://github.com/continuedev/continue/blob/main/packages/openai-adapters/src/apis/AnthropicCachingStrategies.test.ts), lines 196?357; retrieved 2026-11-29. Inference: add an adversarial global-budget case rather than assuming component-local tests establish a whole-request invariant.

**Claim OSS-12 (high, direct source):** `addCacheControlToLastTwoUserMessages` only annotates text parts of nonstring user content, searching backward. A tool-result-only block is not text and receives no marker from this helper. Source: [AnthropicUtils.ts](https://github.com/continuedev/continue/blob/main/packages/openai-adapters/src/apis/AnthropicUtils.ts), lines 92?113; retrieved 2026-11-29. This is a concrete shape constraint, not a proven production cache-miss rate.

**Claim OSS-13 (high, direct source):** Continue's core provider merges adjacent user/tool messages into Anthropic user-role arrays; tool messages become `tool_result`, and assistant tool calls are appended after other assistant content. A comment explicitly acknowledges loss of original order. Streaming captures cache reads/writes at `message_start`; the nonstreaming path shown exposes only basic input/output cost fields. Source: [core Anthropic.ts](https://github.com/continuedev/continue/blob/main/core/llm/llms/Anthropic.ts), `getContentBlocksFromChatMessage`, `convertMessages`, `handleResponse`, approximately lines 138?239, 269?306; retrieved 2026-11-29. Do not copy token accounting without reconciling provider semantics.

## Codex: append-only context evolution and explicit affinity policy

**Claim OSS-14 (high, direct source):** `ModelClient.prompt_cache_key` supports session-derived, custom and omitted keys. `session_derived_cache_key` uses an override, otherwise internal parent thread identity when available, otherwise session identity. Responses session-id handling is separate, with distinct nonroot-agent logic. `ResponsesApiRequest` receives `prompt_cache_options` from configured TTL. `responses_request_properties_mismatch` treats tools/model/reasoning/cache key/cache options/text changes as reasons not to reuse WebSocket request properties. Source: [client.rs](https://github.com/openai/codex/blob/main/codex-rs/core/src/client.rs), approximately lines 467?543, 762?793, 1324?1340; retrieved 2026-11-29. Connection reuse is not the same metric as provider prefix-cache reuse.

**Claim OSS-15 (high, wire-level test intent):** tests assert consistent tools and initial contextual prefix, append changed permissions/environment/model settings after existing input instead of rewriting earlier input, keep the key stable across turn overrides, and avoid reemitting unchanged environment context. Source: [prompt_caching.rs](https://github.com/openai/codex/blob/main/codex-rs/core/tests/suite/prompt_caching.rs), tests `prompt_tools_are_consistent_across_requests`, `prefixes_context_and_instructions_once_and_consistently_across_requests`, `overrides_turn_context_but_keeps_cached_prefix_and_key_constant`, `per_turn_overrides_keep_cached_prefix_and_key_constant`, `send_user_turn_with_no_changes_does_not_send_environment_context`, `send_user_turn_with_changes_sends_environment_context`; retrieved 2026-11-29. These mocks establish byte-prefix invariants, not measured provider cache hits.

## Concrete implementation techniques proposed from evidence

These are design proposals, distinct from external facts. Gate them against current provider capabilities and explicit review decisions.

1. One request-wide marker allocator counts existing user markers, avoids invalid block types, preserves TTLs, and tests idempotency (OSS-01/02).
2. Walk tool-result-only and assistant-tool turns; selecting the last literal user text can leave a long tool loop outside a reusable boundary (OSS-01/12 and R09a).
3. Snapshot final provider wire requests in tests; an intermediate annotation may be stripped or renamed by an adapter (OSS-02/09 and R09a).
4. Represent stable global/project/session/dynamic layers in the audit, but do not blindly copy another agent's ordering because semantics and provider serialization matter (OSS-06).
5. Preserve append-only history and append context updates where the application's semantics allow; warn about regenerating timestamps near the prefix (OSS-15).
6. Keep benchmark accounting for summary requests, fallbacks, cache writes and warm-up pings separate (OSS-07/08/13).
7. Record endpoint/auth path and exact model generation as capability inputs; OpenAI-compatible route identity alone cannot imply automatic-only caching (OSS-03/04/05).
8. Count manual and automatic markers globally, including wrappers; copying a strategy with a component-local counter is insufficient (OSS-01/11).

## Contradictions and remaining leads

- **C-OSS-01:** OpenCode README says OpenAI automatic-only above 1024 tokens, while current official OpenAI research from R02 describes generation-dependent explicit controls. Treat README as code-path documentation for models in its examples, not a universal provider fact. Root R02 owns official adjudication. Origin: https://github.com/anomalyco/opencode/blob/dev/packages/ai/README.md (retrieved 2026-11-29).
- **C-OSS-02:** An old-style cache toolkit README says Codex has no cache-retention setting; current `client.rs` emits `prompt_cache_options` TTL. Reject that README claim as a current fact. Origin: https://github.com/ZuWhNomad/codex-cache-kit (retrieved 2026-11-29). No dependency on this claim enters product logic.
- **L-OSS-01 high, queued:** execute a narrow Continue adversarial test with four system blocks plus array user blocks; source indicates helper marks more blocks without sharing strategy budget. Do not publish a confirmed upstream defect until the exact source is executed. Root can prioritize as final adversarial fixture.
- **L-OSS-02 medium, queued:** reverify Cline PR #15174 state and inspect fixed wire tests, distinguishing proposed from merged code (R09a).
- **L-OSS-03 medium, queued:** pin upstream revisions for reproducible code references; this survey reports moving branch retrievals accurately.
- **L-OSS-04 low, investigated/no claim:** Aider `tests/basic/test_chat_chunks.py` was 404 and no cache-specific test found in inspected `test_coder.py`; do not assert Aider has no tests overall.
- **L-OSS-05 high, cross-track:** GPT-6.2 field layout release #64542/#64544 needs official model docs corroboration (R02). The upstream reported token improvement must not become our benchmark outcome.

## Completion update for lead

Read five named projects via primary upstream source/test/issue evidence (Cline companion delegated). Deliverable: knowledge/notes/R09-oss-agents.md and R09a-cline.md. No product code, installation, credentials or remote writes. No tests executed and no live provider measurement. New leads above; source code tests were inspected rather than represented as passing.
