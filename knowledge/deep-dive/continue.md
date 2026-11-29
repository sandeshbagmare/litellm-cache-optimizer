# Continue prompt-cache source review

Retrieved **2026-11-30 (Asia/Kolkata)**. Repository: [continuedev/continue](https://github.com/continuedev/continue), pinned to [`5522c6f44ca0ac3528b37244818fbfa39b5af470`](https://github.com/continuedev/continue/commit/5522c6f44ca0ac3528b37244818fbfa39b5af470), the remote HEAD observed during this review. Its commit timestamp is 2026-07-20T21:00:09-07:00. This is a source pin, not a claim that every installed Continue build uses it. The root [LICENSE](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/LICENSE) is Apache-2.0.

Confidence is **high for inspected source and the narrowly executed synthetic cases**, medium for coverage across all Continue entry points. No provider requests were sent, no upstream live tests were run, and cache-hit rate, quality, cost and latency remain unmeasured.

## Prompt assembly and two Anthropic paths

The final core compilation stage matters before a cache annotation is considered. [`BaseLLM.streamChat`](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/core/llm/index.ts#L1131-L1155) calls `compileChatMessages` unless the caller declares messages precompiled. It then chooses a templated completion or a chat path; the [adapter branch](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/core/llm/index.ts#L1185-L1245) converts messages to an OpenAI-shaped body before dispatch. [`compileChatMessages`](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/core/llm/countTokens.ts#L420-L552) copies messages, extracts the first system message, reserves room for tools, output and the final user/tool sequence, removes older history from the front when over budget, and reassembles system, retained history, and the final sequence. Pruning therefore changes the reusable prefix; a cache marker does not make the original history append-only. This review covers the final compilation/provider boundary, not every upstream IDE context/rules collector.

The repository contains two distinct Anthropic implementations:

1. **OpenAI adapter:** [`AnthropicApi._convertBody`](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/Anthropic.ts#L67-L173) first builds a clean Anthropic body, applies a configured strategy (default `systemAndTools`), then calls `addCacheControlToLastTwoUserMessages` for every strategy except `none`. The adapter [serializes this result](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/Anthropic.ts#L311-L323) directly into the `/messages` POST. Its [streaming method](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/Anthropic.ts#L450-L468) uses the same conversion. Thus a strategy named `systemOnly` still gets conversation markers when invoked through this adapter.
2. **Core provider:** [`core/llm/llms/Anthropic.ts::_streamChat`](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/core/llm/llms/Anthropic.ts#L403-L453) uses `cacheBehavior.cacheSystemMessage` for the first system prompt and `cacheBehavior.cacheConversation || completionOptions.promptCaching` for conversation marking. It does not invoke the adapter's strategy table in this method. It sends an ephemeral system block when enabled and delegates conversation annotation to the shared helper.

Both converters map tool results to Anthropic user-role `tool_result` blocks and group adjacent messages with the same resulting user/assistant role. Assistant tool calls are appended after other assistant content; the [adapter comment and implementation](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/Anthropic.ts#L238-L308) acknowledge loss of original ordering. The [core converter](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/core/llm/llms/Anthropic.ts#L146-L249) also retains signed thinking blocks and drops unsigned thinking. Shape conversion and compaction must therefore be evaluated before declaring a stable prefix.

## Cache controls and boundary selection

[`AnthropicCachingStrategies.ts`](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/AnthropicCachingStrategies.ts#L5-L197) defines four strategies:

| Strategy | Inspected behavior before the adapter's final helper call |
| --- | --- |
| `none` | Returns the body unchanged; the adapter skips its final helper call. |
| `systemOnly` | Adds ephemeral markers to at most four system array blocks. |
| `systemAndTools` | Spends a local four-marker counter on system blocks, then the last tool if a slot remains; clones message/content objects and independently marks user turns. |
| `optimized` | Spends a local four-marker counter on system blocks, the final tool, then large message text; uses `ceil(characters / 4) > 500` and at most one selected text block per message. |

The character heuristic is Continue's own selection rule, **not a verified provider token minimum**. The strategies emit `{type: "ephemeral"}` without a TTL. [`getAnthropicHeaders`](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/AnthropicUtils.ts#L83-L122) adds a prompt-caching beta header when enabled; this is observed client behavior, not evidence that the header or a particular cache mode is required by today's service.

The shared [`addCacheControlToLastTwoUserMessages`](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/AnthropicUtils.ts#L125-L148) searches backward and marks the last **text** part in an array-content user message. It does not mark a tool-result-only array, image-only array or a string body. It has no parameter for remaining marker budget and does not census preexisting markers. It also increments its user counter before skipping string content, but checks the stopping condition only after processing array content: an older array user turn can consequently be marked even when two newer string user turns exist. The helper's name is not a complete invariant over mixed content shapes.

## Local source execution and inspected tests

A provider-free source harness executed the pinned `AnthropicCachingStrategies.ts` and `AnthropicUtils.ts` using Node **v26.13.1**: remove their import declarations, strip TypeScript types with `node:module.stripTypeScriptTypes`, and evaluate both modules in a fresh `node:vm` context. Only synthetic text and tool identifiers were supplied. No package install, network request, credentials or upstream API tests were involved.

| Synthetic case | Observed result | What this establishes |
| --- | --- | --- |
| `systemAndTools`: four system text blocks; user text-array, assistant, user text-array | **6 markers**; input JSON unchanged | The strategy's local counter does not bound its own user-helper additions. It also confirms nonmutation for this fixture. |
| Helper alone: one user array containing only a `tool_result` | **0 markers** | This content shape receives no helper checkpoint. |
| Helper alone: an older array-content user turn followed by two string-content user turns, separated by assistants | Older array turn **was marked** | String skipping bypasses the usual two-user stopping check. |

These are source-function results, **not an HTTP replay, provider rejection or production miss-rate measurement**. The six-marker case closes the narrow execution lead from [R09](../notes/R09-oss-agents.md); it does not establish that every normal Continue request has this shape. The full adapter's second helper call marks the same recent text blocks in this ordinary array fixture; it does not supply the missing shared budget.

The pinned [strategy test suite](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/AnthropicCachingStrategies.test.ts#L213-L393) covers recent user turns, string-content skipping, nonmutation, and a four-system-block cap. That cap test supplies **string** user content, so it never exercises additional array-user markers. The [optimized tests](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/AnthropicCachingStrategies.test.ts#L395-L659) inspect heuristic selection and their local four-block counter. This review read those tests; it did not run Vitest or claim the whole upstream suite passes.

Two upstream tests explicitly require real provider access: [`anthropic-caching.live.test.ts`](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/test/anthropic-caching.live.test.ts) and [`anthropic-caching-scenarios.live.test.ts`](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/test/anthropic-caching-scenarios.live.test.ts). Their API-key guards and asserted hit ratios document upstream test intent. Their comments and expected outcomes are not measurements produced by this review, nor independent verification of current provider minima.

## Usage normalization is path-specific

In the adapter's [nonstreaming mapping](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/Anthropic.ts#L329-L346), `prompt_tokens` is copied from raw `input_tokens`; cache reads populate both `cached_tokens` and `cache_read_tokens`, while writes populate `cache_write_tokens`. `total_tokens` is raw input plus output and does **not** add those cache categories. Its [stream mapping](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/Anthropic.ts#L367-L447) uses the same basis. Do not double-count the two read aliases, and do not assume that an OpenAI-shaped field name means an all-input denominator.

The core provider's [stream handler](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/core/llm/llms/Anthropic.ts#L283-L328) similarly keeps raw input in `promptTokens` and reads/writes in details. Its nonstreaming branch instead yields basic `cost.inputTokens`, `cost.outputTokens`, and their sum, without exposing cache counters there. Downstream reporting was not exhaustively traced. Missing normalized cache fields in that branch cannot establish a provider miss. This differs from LiteLLM's current Anthropic transform, which adds raw input, reads and writes into normalized `prompt_tokens`; see [LiteLLM](litellm.md).

## History and reuse guidance

[PR #6937](https://github.com/continuedev/continue/pull/6937), merged as [`217b463ede2945c0a443b34edd71ad39f91d2ce5`](https://github.com/continuedev/continue/commit/217b463ede2945c0a443b34edd71ad39f91d2ce5) on **2025-08-05**, addressed a reported five-marker rejection and introduced the four-marker cap. [`30406a0cda0f0f642ec0e9065de6136fb21ccd14`](https://github.com/continuedev/continue/commit/30406a0cda0f0f642ec0e9065de6136fb21ccd14), dated **2026-02-25**, added user-turn caching to `systemAndTools`; [`b690c89ba239026bb0d1411893e97079c147f63d`](https://github.com/continuedev/continue/commit/b690c89ba239026bb0d1411893e97079c147f63d), also **2026-02-25**, cloned message blocks and added the nonmutation test. These primary history entries explain why an earlier cap fix does not establish a later whole-request invariant.

Recommended lessons are inferences from the inspected implementation: share one request-wide budget across system, tools and conversation; count manual hints before allocating; test mixed string/array users and tool-only loops; preserve caller-owned objects; and snapshot the body after conversion. Measure usage with an explicitly named schema and denominator. No automatic prompt reordering or tool-result rewriting is justified by this review alone.

## Limits

- Pin and retrieval date apply to the reviewed Git checkout, not to an installed IDE extension, CLI package or every vendor route. No release-wide or cross-provider support guarantee is made.
- Only the final compilation stage and the two Anthropic paths were traced; all context collectors, alternate adapters, fallback paths and downstream analytics were not audited.
- The local harness executes real pinned functions after type/import removal; it does not load the upstream package dependency graph or exercise fetch serialization.
- Source marker placement is observable. Service retention, billing, eligibility, cache reads, inference latency and output quality were not tested.
