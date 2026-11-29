# S02 Fresh usage and cost sweep

Owner: `/root/sweep_usage`. Claimed/completed: **2026-11-29**. State: ready for lead review. Scope: independently challenge usage and cost contracts in R08, R16, R18 and R25. Read AGENTS.md, coordination status/task board/index, those notes and R17. R25 was initially absent and was read after its author finished it. No product code, provider calls, upstream tests or benchmark were executed. Lead serializes shared coordination updates.

## Result

One narrow material implementation gap: **normalization can destroy field-presence provenance before the observer receives usage**. The existing requirement to distinguish absent from observed zero is correct, but checking key presence in an already normalized LiteLLM Usage object is insufficient to satisfy it. R25 already warns that upstream telemetry defaults can be misleading; this sweep locates the same issue directly inside LiteLLM provider transformations and makes the callback consequence explicit.

Other independently sampled math, schema and streaming rules agree with the notes. This sweep therefore does not claim a completely finding-free saturation wave. The added gap can be closed by a conservative provenance rule and tests rather than by assuming the provider reported every normalized number.

## Fresh primary-source checks

All URLs below opened **2026-11-29**. Moving `main` URLs describe retrieved source, not an installed release guarantee. Confidence is high about inspected source behavior; cross-release support and real-provider behavior remain unmeasured.

### SU01 Normalized zero is not necessarily provider-observed zero

Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/anthropic/chat/transformation.py

Locator: `AnthropicConfig.calculate_usage`, lines 3099-3134 and 3157-3178 in the retrieved file. It initializes cache counters to zero; absent/null native cache fields do not replace them. It subsequently constructs nested and top-level normalized cache fields from those counters. Native input/output also receive fallback/coercion. Consequently a callback inspecting normalized fields alone may see explicit zeros for information the native payload never reported. Its inclusive prompt accounting still agrees with R08; this finding does not justify adding cache tokens again.

Confidence: **high, source inspection**. Counter-provenance consequence: **high, direct deduction**, not an executed experiment. Do not mistake the lack of native presence metadata for an actual measured zero.

### SU02 Bedrock has the same provenance limitation and explicit TTL completeness handling

Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/bedrock/chat/converse_transformation.py

Locators: `_usage_count` lines 2822-2827, `usage_from_batch_output` lines 2836-2855, `transform_usage` lines 2864-2901. Missing/unrecognized counters fall back to zero before normalized output. The batch helper fills omitted fields. `_parse_cache_details` lines 2790-2805 returns no TTL split unless recognized five-minute plus one-hour writes account for the full write total. This supports R16/R25 caution against charging an incomplete split as the full write cost.

Confidence: **high for retrieved source**. The callback provenance deduction is the same as SU01. Native raw availability, adapter defaults and provider-specified zeros need separate state.

### SU03 Inclusive/exclusive schema must remain explicit

Source: https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_TokenUsage.html

The schema separately lists input/output/total, optional cache-read/cache-write counters and optional cache details. Its brief total description alone does not close all model-specific accounting questions. Independently inspected LiteLLM Converse code adds cache reads/writes to native input when building normalized prompt input (SU02). Keep the exact source schema and do not infer unknown buckets from a generic total.

Confidence: **high for schema; model-specific total interpretation still requires versioned capture**, consistent with R08/R16.

### SU04 OpenAI cost arithmetic agrees; generic multipliers remain unsafe

Source: https://developers.openai.com/api/docs/guides/prompt-caching

Locators: current Cache lifetime section around 1446-1452; read-pricing/KV limitation around 1532; calculation example around 1864-1883; comparison table around 1565-1576. Ordinary input is inclusive input less cache reads and writes. Write prices are total rates, not additional surcharges; model/API/TTL determine pricing. Eligibility for read pricing does not guarantee KV reuse or latency reduction. R08 cost formula and separate latency outcome are supported. Never promote the guide example's multipliers into a universal tariff.

Confidence: **high for the scoped guide**. No new contradiction discovered within the sampled sections. Known breakpoint lookback conflicts belong to provider tracks.

### SU05 Gemini four-component total is correct

Source: https://aistudio.google.com/api-reference/generate-content

Locator: UsageMetadata lines 110-144. Prompt count includes cached content. Total covers prompt, tool-use prompt, thoughts and generated candidates. R16 correctly keeps these categories distinct; deriving output as total minus prompt would conflate separate quantities. Modality detail lists are another reason not to claim full monetary coverage from one generic token price.

Confidence: **high, API-reference check**. No new delta to R16.

### SU06 Streaming completion and usage completeness must remain separate

Sources:
- https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/chat/chat_completion_stream_options_param.py , `include_usage` lines 21-29: final whole-request usage chunk can be absent after interruption.
- https://platform.claude.com/docs/en/build-with-claude/streaming , Event types around 128-151: message-delta usage is cumulative; streams can emit errors and new event types.

These independently support R08/R16/R17. A terminal content marker alone does not authorize summing earlier counters or labeling absent final usage as zero. The OpenAI final usage chunk has empty choices, so a parser that drops empty-choice chunks would lose accounting.

Confidence: **high for documented streaming contracts**. Empty-choice handling is already implicit in R08 and made explicit here as a parser test, not a new caching technique.

## Concrete integration recommendations (project policy)

Add a bounded `counter_provenance` or equivalent schema-basis state: native reported / adapter derived / normalized-only unknown. Do not claim raw-provider presence merely because a LiteLLM normalized key exists. Preserve callback capture surface and exact LiteLLM version. Prefer a supported raw-response observation path only if available in that version and privacy-safe; do not enable full content logging merely to recover counter provenance. For normalized-only capture, display supported normalized totals as such, report native presence as unavailable, and avoid an observed-miss classification that depends on proving a native zero.

This does not require discarding all normalized usage. It requires reporting what was measured at which boundary, separating a library-derived value from a provider-observed counter, and refusing to invent missing evidence. Native transport observations and normalized callback observations should be distinct adapters, never silently merged.

Required additional test cases:

1. Native Anthropic payload omits/nulls cache counters; a source-derived normalized envelope contains explicit zero aliases. The native adapter reports absence/null; normalized-only adapter must not upgrade that to verified provider-zero coverage.
2. Bedrock batch completion fills absent counters with zero. Importer preserves batch/source provenance and missing-native-evidence status.
3. A genuine native reported zero remains an observed zero when its raw presence is available.
4. OpenAI usage-only final chunk has empty choices and must still be recorded.
5. Partial TTL details retain aggregate writes but leave full-cost completeness unavailable until the unattributed portion is priced under verified policy.

No new framework, CI or coverage convention is implied for a user's repository. These cases belong in this product's registry/callback tests and any existing user test style that an accepted optimization touches.

## Leads and handoff

- S02-L01, high, implementation: preserve source-presence provenance through callbacks; close with the tests above. Do not infer that reading `model_fields_set` on a reconstructed normalized object restores native presence: that would itself need an exact versioned transport test.
- S02-L02, medium: pin inspected LiteLLM source revision before using it as a deployed contract. Current installed library is absent in this environment; moving-main research is not an integration pass.
- No further material mathematical correction found in the sampled R08/R16/R18/R25 claims. Wider provider schemas and live-cost validation remain explicitly outside this four-minute sweep; no exhaustive saturation claim.

Task update for lead: S02 ready for review, output this note, one material source-provenance gap and five proposed registry/callback tests. No shared files or commits changed by this agent.
