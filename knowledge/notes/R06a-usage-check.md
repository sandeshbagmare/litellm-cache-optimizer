# R06a: Independent LiteLLM usage-basis and streaming check

Owner: /root/litellm/usage_check. Claimed and completed: 2026-11-29. State: done for source review; no provider experiment performed. Scope: live `main` source, not an installed release guarantee. Lead serializes coordination updates.

## Findings and evidence

### U1: Normalized Anthropic chat usage includes cache reads AND writes
Confidence: high for inspected main; recheck pinned release before relying on it.
Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/anthropic/chat/transformation.py (retrieved 2026-11-29), `AnthropicConfig.calculate_usage`, lines 3092-3193.
Paraphrase: reads `input_tokens`, adds `cache_creation_input_tokens` and `cache_read_input_tokens` (including the iterations branch), then returns the resulting value as `prompt_tokens`. `prompt_tokens_details` contains `cached_tokens`, `cache_creation_tokens`, and uncached `text_tokens`. Therefore a consumer must not automatically add top-level cache counters to this normalized `prompt_tokens`; that double counts.

### U2: Bedrock Converse normalized usage also includes both cache categories
Confidence: high for inspected main.
Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/bedrock/chat/converse_transformation.py (retrieved 2026-11-29), `AmazonConverseConfig.transform_usage`, lines 2857-2904; helpers `_cache_read_count`, `_cache_write_count` at 2829-2834.
Paraphrase: computes normalized input as raw `inputTokens` plus cache-read plus cache-write, exposes this as `prompt_tokens`; details expose cached, creation, and uncached text separately. The helpers accept both Converse `cacheReadInputTokens`/`cacheWriteInputTokens` and InvokeModel `cacheReadInputTokenCount`/`cacheWriteInputTokenCount`. A raw provider block and a LiteLLM normalized block are different measurement surfaces.

### U3: Current custom-pricing path still assumes a contrary basis
Confidence: high that source disagrees; medium that an executed supported call triggers overcount (not tested).
Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/cost_calculator.py (retrieved 2026-11-29), `cost_per_token` custom pricing section lines 499-544.
Paraphrase: the comment says Anthropic prompt tokens exclude cache tokens. Any non-None top-level cache field sets `_is_anthropic_style`; that branch adds cache counts to `prompt_tokens` before calling the custom-pricing helper. This contradicts U1/U2 normalized transforms. Do not treat comments or issue advice as a universal accounting contract. Record endpoint, raw-versus-normalized surface, LiteLLM version, and field basis for each record. Experiment needed to determine reachable custom-pricing impact in a pinned version.

### U4: Streaming tests must cover choice-bearing terminal usage and SDK objects
Confidence: high as a regression-test design; no claim this PR is merged.
Source: https://github.com/BerriAI/litellm/pull/36089/files (retrieved 2026-11-29), commit `959d2e6`, `tests/test_litellm/litellm_core_utils/test_streaming_handler.py`.
Paraphrase: proposed tests `test_openai_choice_usage_chunk_normalizes_sdk_usage` and `test_calculate_total_usage_preserves_token_details` pass OpenAI SDK `CompletionUsage` with 1000 input and 600 cached tokens, checking that streaming reconstruction preserves 600. `test_calculate_total_usage_with_dict_usage_cost` checks dictionary cost propagation. The page marks PR closed, not merged. Use these as edge-case evidence, not proof of current release correctness.

## Reconciliation and implementation guidance (design deductions)

Normalize by declared observation surface, not provider name alone. Raw Anthropic/Bedrock uncached counters require adding cache categories; inspected normalized LiteLLM chat usage already contains them. Reject impossible normalized counters; preserve missing usage as unknown rather than zero. Add fixture tests for both bases and for streaming shapes above. Keep user-specified custom prices separate from measured invoices and cite price provenance.

## Open leads

- Execute U1/U2 plus custom pricing in a pinned install to confirm suspected double count.
- Fetch commit-pinned source instead of mutable main for production capability records.
- Verify current main streaming regression status; PR closure is insufficient.
- Inspect Bedrock `total_tokens` handling separately; this note verifies normalized `prompt_tokens` only.

## Method and limits

Source inspection only. Web requests encountered gateway concurrency 429 and were retried narrowly. No packages, code or manifests changed. No live calls or numeric performance claims. Official LiteLLM docs fetched by parent say normalized prompt tokens include cache hits; this note independently confirms transform behavior but intentionally leaves provider-native accounting to provider research tracks.

## Task update for lead

R06a done: write output into index; add U3 to contradictions and live experiments queue; no shared board/log edited.
