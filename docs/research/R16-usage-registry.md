# R16 ? Usage registry robustness: fresh edge-case exploration

Owner: `/root/measurement`. Claimed/completed **2026-11-29**. State: ready for lead review. Research and proposed contracts/test vectors only; no product implementation. Read current coordination and R08/R06a/R13. This wave found material gaps, so it is **not** a clean saturation wave.

## Newly verified facts, scoped evidence and confidence

All sources below were retrieved/opened on 2026-11-29. Source/schema examples are **not** captured live responses. No live provider call was made. Mutable source `main` proves only the inspected revision; pin exact releases/commits at implementation.

### U16-01 ? Gemini total usage has four categories

**High.** [Official GenerateContent API reference](https://aistudio.google.com/api-reference/generate-content), `GenerateContentResponse.usageMetadata`: `promptTokenCount` includes explicit cached content; `candidatesTokenCount` aggregates all response candidates; `toolUsePromptTokenCount` and `thoughtsTokenCount` are separate fields; `totalTokenCount` sums prompt, tool-use prompt, thoughts and candidates. Modality detail arrays decompose these categories. The same source documents prompt blocking and `MALFORMED_FUNCTION_CALL`/`UNEXPECTED_TOOL_CALL` finish reasons. Therefore missing text/candidates does not establish zero model usage.

Independent corroboration: [Google Python SDK types.py](https://github.com/googleapis/python-genai/blob/main/google/genai/types.py), `GenerateContentResponseUsageMetadata` around lines 8308?8352, agrees on inclusivity and four-way sum. Its class-level unsupported-in-Gemini comment is awkward next to the public API reference; do not infer endpoint support from that generic generated comment. Field mapping is corroborated; deployment support still needs dedicated capability facts. `UsageMetadata` elsewhere has `response_token_count`, so match the exact API object rather than a class-name substring.

**Gap in R08:** a generic `output_total=total?input` would fold tool-input and thought categories into candidate output. Do not apply the OpenAI two-part total invariant to every provider. Keep provider authoritative total independently plus a declared equation only for a supported schema/version.

### U16-02 ? Hosted tool usage is separate and may be incomplete

**High for inspected generated schema.** [OpenAI Response source](https://github.com/openai/openai-python/blob/main/src/openai/types/responses/response.py), `ToolUsage`, `Response.tool_usage`, `Response.usage`, `Response.status`: tool usage is separate from base model usage. Image-generation usage can skip incomplete records; omitted cached counts mean unknown. Billable web-search counts exclude certain actions; reconcile final charges with billing. `usage` is optional, while status can be completed, incomplete, failed, queued, in progress or cancelled. Therefore HTTP 200 or terminal status alone cannot manufacture complete usage.

[ResponseIncompleteEvent source](https://github.com/openai/openai-python/blob/main/src/openai/types/responses/response_incomplete_event.py) represents an incomplete terminal event carrying the response. Partial output is a legitimate terminal state. Do not discard its known usage just because the application-level result is incomplete.

### U16-03 ? Anthropic output details are inclusive decompositions

**High.** [Anthropic Usage SDK source](https://github.com/anthropics/anthropic-sdk-python/blob/main/src/anthropic/types/usage.py) says `output_tokens` remains the inclusive authoritative billing total and output details are an observability decomposition, including reasoning. Cache fields and server-tool usage are optional. [ServerToolUsage source](https://github.com/anthropics/anthropic-sdk-python/blob/main/src/anthropic/types/server_tool_usage.py) reports web-fetch and web-search request counts. Do not add reasoning output to `output_tokens` or confuse a tool request count with token counts.

### U16-04 ? Bedrock streams can terminate through an error path

**High.** [ConverseStreamMetadataEvent](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_ConverseStreamMetadataEvent.html) carries required `usage` and metrics **within that event**. [ConverseStreamOutput](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_ConverseStreamOutput.html) includes metadata and several error variants, including model-stream error. The existence of a required usage field inside metadata does not guarantee every interrupted stream produces metadata. Preserve terminal-state and usage-completeness separately. This complements R08 OpenAI missing-final-chunk and Anthropic cumulative-snapshot findings.

### U16-05 ? Batch output needs request identity and outcome-aware unwrapping

**High.** [OpenAI Batch guide](https://developers.openai.com/api/docs/guides/batch) documents unique input `custom_id`, successful output body under `response.body`, and failed requests in a separate error file. Its abbreviated output illustrates changed request order. It intentionally omits usage in an abbreviated example; that omission is no proof the endpoint never returns usage.

[Anthropic Batch guide](https://platform.claude.com/docs/en/build-with-claude/batch-processing) documents result variants succeeded/errored/canceled/expired and successful usage under `result.message.usage`; results are JSONL and tied to the API version that created the batch. It explicitly says those three unsuccessful batch outcomes are not billed. This is a narrow documented exception to R08's conservative unknown-cost rule for generic failed calls. Batch cancellation can leave successful partial results. Do not assign total batch wall time to each call as synchronous inference latency.

## Proposed small typed contract (design policy, not implemented)

Use one registry with explicit schema keys, not provider-name heuristics. Conceptual types:

```text
UsageFormat = litellm_chat | openai_chat | openai_responses |
              anthropic_messages | bedrock_converse |
              gemini_generate_content | gemini_interactions | deepseek_chat
EvidenceKind = live_capture | recorded_capture | official_example |
               source_fixture | synthetic_test | simulation
CountState = observed | derived | absent | null | invalid
Count = { value: int|null, state: CountState, source_path: str|null,
          derivation: str|null }
Terminal = completed | incomplete | failed | cancelled | unknown
UsageRecord = { format: UsageFormat, schema_version: str,
                model: str, endpoint: str, sdk_version: str|null,
                evidence_kind: EvidenceKind, source_url: str|null,
                retrieved_at: str|null, capture_id: str|null,
                terminal: Terminal, usage_complete: bool,
                input_total: Count, cache_read: Count, cache_write: Count,
                ordinary_input: Count, output_total: Count,
                reasoning_output: Count, tool_input: Count,
                provider_total: Count, writes_by_ttl: map[str, Count],
                modality_details: map[str, list[Count]],
                issues: list[str] }
```

Registry entries declare envelope path, wire/SDK aliases, inclusive/exclusive input basis, relation of reasoning to output, total equation if known, whether cache writes are reported, cumulative/delta event semantics and exact claim IDs. Separate OpenAI/Anthropic batch envelope unwrappers choose an underlying usage adapter by endpoint/version; they are not new token semantics.

Only `live_capture` or `recorded_capture` with trustworthy collection metadata can enter measured-provider aggregates. `official_example` is a fact-check/test source. `synthetic_test` proves validation behavior only. Copying official JSON into a fixture must retain `official_example`; changing a number or deleting a field makes it synthetic. A source fixture from another project's tests is not observed provider evidence. A recorded fixture requires actual collection time, model/endpoint/version, sanitized usage, result status, collector identity/version, and hash of the sanitized artifact; a filename saying recorded is insufficient.

Avoid untyped arbitrary extra dictionaries entering reports. Keep original safe usage counters/unknown-field names in a bounded diagnostic record if needed, but do not copy response content, auth fields, tool arguments, URLs or arbitrary metadata through the registry. Unknown formats produce `unsupported_usage_format` and unavailable normalized metrics, never a guessed OpenAI mapping.

## Null, zero and malformed rules

These are conservative project policies, supported by the optional/partial schemas above.

1. Distinguish absent, explicit null and observed integer 0. Never use truthiness for alias fallback. A conflict between explicit and alias counters is an issue; use the registry's authoritative field and retain the disagreement for audit.
2. Accept only nonnegative integers for token counters. Reject booleans, strings, floats (even integral-looking), negative numbers and nonfinite values. A permissive adapter could deliberately support numeric coercion later, but must record it as derivation, not observation.
3. Missing read/write cannot be silently replaced with 0. Inclusive input and observed reads can still yield a hit fraction, but ordinary input or full cost remains unknown when a potentially charged write bucket is unreported. For a schema explicitly documenting no separately billed writes, registry policy may derive zero with a cited rule.
4. Validate only scoped equations. OpenAI inclusive input can be checked against reads+writes. Anthropic native input requires three disjoint buckets. Gemini total uses its four-part equation; modality details are subsets and never added again. When a required term is missing, mark the equation uncheckable rather than false.
5. Usage completion is independent of answer completion. A failed/incomplete call may have valid usage; a completed answer may omit usage. Keep both and show coverage.
6. One request/attempt gets one final usage snapshot. Anthropic cumulative events replace known fields rather than add them; duplicate event sequence numbers do not double-count. A decreasing cumulative value, conflicting final snapshot or out-of-order sequence is an anomaly, not a reason to blindly take max. SDK reconstructed final usage and raw stream snapshots must not both enter aggregates.
7. A JSONL importer limits line size, validates UTF-8/JSON, rejects duplicate request IDs within a run and reports line numbers. Join batch outputs by request identity, not position. Keep transport attempts distinct; retry of the same logical request is not a duplicate billable attempt.
8. Batch errors documented as unbilled may yield a zero *charge* under the exact provider outcome rule; their absent token counts are still unknown/not-applicable, not observed zeros. Do not generalize this to streaming or synchronous failures.
9. Missing output text is not zero output tokens: reasoning/tool calls, refusals, filtered or malformed outputs need accounting. Costing requires scoped modality/tool/tier prices; missing rates mean unavailable total, even if text cost is calculable.

## Proposed test vectors and expected outcomes

The companion `research/R16-usage-test-vectors.json` contains **18 synthetic design vectors**, not executed product tests and not provider captures. Cases cover native vs normalized inclusivity, explicit-zero aliases, absent/null/invalid/negative buckets, impossible totals, cumulative snapshots, interrupted stream, Gemini four-part totals and cache inclusion, separate hosted tools, batch success/error envelopes, and unknown schema. Each names its evidence category. Implementers must run these through the actual future registry and retain golden expected outcomes.

Key concrete vectors:

- Native Anthropic ordinary=50/read=100000/write=0 -> inclusive input100050; normalized LiteLLM prompt100050 with same raw aliases -> inclusive still100050.
- Gemini prompt100/cache60/candidates10/thoughts5/tool-input20/total135 -> preserve all four; do not set candidate output35 or total120.
- OpenAI read=false -> invalid; absent read -> absent; read=null -> null; explicit read0 plus conflicting nested123 -> authoritative0 plus conflict, not123.
- Cumulative output snapshots2,5,5 -> final5, not12; interrupted final usage -> known earlier counters retained, usage incomplete.
- Batch terminal error with no body -> no fabricated usage. Anthropic documented expired result may have derived unbilled cost, with scoped evidence.

## Gaps and leads for lead orchestrator

- **New material gap:** generalized two-part totals cannot handle Google's thought/tool-input accounting. Extend the measurement contract before implementation; preserve provider total independently.
- **New material gap:** hosted-tool usage can be incomplete separately from base-model usage. Full-cost completeness must not equal token-usage completeness.
- **New nuance:** Anthropic unsuccessful batch outcomes have an official unbilled rule; generic failure-cost policy should allow scoped, sourced exceptions.
- Need real response captures across chosen versions. Currently all reviewed examples/source tests remain examples, not measured provider evidence. No allowed inference turns a test fixture into a live benchmark.
- Resolve native Bedrock total inconsistencies against actual selected-model captures (R06a/R08). Do not block prefix-independent audit reporting on this missing measurement capability.
- Check Gemini Interactions full usage schema separately; only `usage.total_cached_tokens` was verified in R08. Unsupported endpoint detail should produce a clear unavailable reason until sourced.
- Keep immutable source revision pinning and unknown-field detection in maintenance queue. Generated SDK comments can lag or conflict; record conflicts rather than overfit the registry.

## Task update

R16 complete for research review. Lead updates TASKS/LOG/index. Recommend a build test owner implement the 18 vectors plus real SDK-object forms, with strict-typing and rejection of malformed values. This research did not execute provider calls, product code, manifests, or benchmark claims.
