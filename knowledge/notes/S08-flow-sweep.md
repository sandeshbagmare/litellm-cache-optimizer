# S08: fresh flow, wrapper and history sweep

Owner: `/root/sweep_flow`. Claimed and retrieved: **2026-11-29**. State: complete, in review. Four-minute bounded fresh investigation; read AGENTS.md, STATUS.md, TASKS.md and R06/R09/R12/R15/R24 before source review. Lead serializes shared coordination entries. Research only: no product code, provider calls, upstream tests or transformed-user-code execution.

## Verdict

**No material new technique or correction within the scoped flow/scanner/wrapper/history/breakpoint design.** Independent current-source retrieval supports the existing design boundaries: a source-call signature is not a forwarding guarantee; a pre-transform prompt is not the final provider request; existing markers must count globally and survive another injection pass; append-only context changes are testable separately from provider reuse. Source elaborations below sharpen fixtures rather than require a new architecture.

This verdict is not global saturation and does not close release-pinned transport tests or authenticated provider experiments. Mutable source snapshots remain documentary evidence, not a tested installed LiteLLM release.

## Independent source checks

All URLs opened on 2026-11-29. Paraphrases below concern inspected code, not provider guarantees. Confidence: high for the retrieved source behavior; medium for unspecified released packages.

### F1: LiteLLM deferred bridge injection agrees with final-boundary tracing

Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/integrations/anthropic_cache_control_hook.py

Locators: lines 821?869 (`get_chat_completion_prompt` path), `_points_with_a_slot_left`, `_apply_message_injections`, `_stamped_for_prompt_hook`.

The hook carries role-targeted points that can only match after a Responses bridge builds system messages. The later pass skips marked targets, counts actual markers, and carries external counts because its prompt hook does not receive tools or all request kwargs. Configured points consume available slots in order. This corroborates R06's requirement to observe protocol-specific final bodies rather than claim marker delivery from an early kwargs snapshot. The code's model-family inference is implementation evidence, not a reason for this project to predict unknown model capabilities.

Fixture refinement: a Responses `instructions` field bridged later; manual tool/root markers plus role/index targets; a second hook pass; an already-marked target with a different TTL. Assert provider-body positions, counts, and preservation, not only hook input/output count. This is a test elaboration of existing R06 leads.

### F2: OpenAI-compatible endpoints require scoped lowering and ordering checks

Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/openai/chat/gpt_transformation.py

Locators: `targets_openai_hosted_endpoint`, `translate_developer_role_for_openai_compatible_endpoint`, `_messages_and_tools_in_cache_mark_dialect`, `_prompt_cache_ordered_messages`, `transform_request`.

The current transform resolves API host/configuration, checks dialect support, then preserves, translates or strips cache marks. A separate optional system-first path and developer-role translation can alter the submitted message sequence. Existing R06 correctly rejects blanket claims that custom `openai` API bases always strip markers or that a message signature proves final content. The current code contains these branches; actual route behavior remains version- and configuration-dependent.

Fixture refinement: identical application messages sent to a true hosted endpoint, a custom endpoint with no capability declaration, and an explicitly capable route. Compare final bodies and ensure the original caller-owned message/tool data remains intact for fallback. Do not add global reordering to the optimizer.

### F3: OpenCode concretely tests global policy idempotence

Sources:
- https://raw.githubusercontent.com/anomalyco/opencode/dev/packages/ai/src/cache-policy.ts
- https://raw.githubusercontent.com/anomalyco/opencode/dev/packages/ai/test/cache-policy.test.ts

Locators: policy `countHints`, `markMessageAt`, `applyCachePolicy`; test `auto policy stays within the four-breakpoint cap when preserving manual hints` (approximately lines 376?412), plus namespace test (415?436).

The source annotates the last cacheable content part when no text is present, avoids compaction/effort parts, and fills only remaining budget after manual hints. The test explicitly checks that applying policy again returns the same object and inspects compiled wire fields. It also tests the final leaf of a tool namespace. These corroborate R09's request-wide census, tool-result coverage, and idempotence recommendations. They establish test intent/expected structure, not observed cache reuse or universal model eligibility.

Fixture refinement: tool-result-only final content, noncacheable-only tail, nested tool namespaces, manual hints consuming every slot, and second application. No new design rule beyond existing notes is necessary.

### F4: Codex mock requests establish append-only structural invariants

Source: https://raw.githubusercontent.com/openai/codex/main/codex-rs/core/tests/suite/prompt_caching.rs

Locators: `prompt_tools_are_consistent_across_requests`; `overrides_turn_context_but_keeps_cached_prefix_and_key_constant`; comparisons of `body_json` input prefixes (around 426?434).

Tests start a mock server, inspect captured request bodies, compare existing input prefixes, and append new contextual/user items. Their equality helper strips provider item IDs and metadata. This supports R09's append-only contextual-update test pattern but is not exact raw HTTP byte equality and does not show provider cached-token hits. Snapshot implementations must declare whether they compare raw bytes, caller-owned content, or a deliberately filtered diagnostic structure. R19 already makes that boundary explicit.

### F5: Aider chunk boundaries agree with existing volatility-layer evidence

Source: https://raw.githubusercontent.com/Aider-AI/aider/main/aider/coders/chat_chunks.py

Locators: `all_messages`, `add_cache_control_headers`, `cacheable_messages`.

The small module builds a fixed sequence of system/examples/read-only/repo/completed/chat/current/reminder chunks, marks selected chunk ends and returns the prefix through the final marker for warming. This independently corroborates R09. It is a project-specific mutable builder, not a safe universal ordering rule. Do not copy it as a generic lossless transformer, and do not infer quality equivalence from its chunk categories.

### F6: AST source spans describe source syntax, not runtime values

Source: https://docs.python.org/3/library/ast.html#ast.get_source_segment

Locators: node position attributes, `get_source_segment`, `unparse`.

The official reference defines source-segment extraction from node positions and warns that unparsed output need not equal the original code. This corroborates R12's narrow span-edit design. A parse tree alone does not execute wrappers, templates, branches or providers. Reconstruction reports should explicitly separate literal/symbolic source reconstruction from an observed transport request, and mark unexecuted flow alternatives unresolved.

## Existing leads retained, not falsely closed

1. Released LiteLLM pin and direct/async/Router/proxy transport fixtures remain required. Current main documentation cannot supply that runtime result.
2. New Anthropic diagnostics preservation is still unproven through completion normalization (R15). The source's lack of an explicit branch is not a proof that all native routes drop it.
3. Tool-result loops, fallbacks and compaction need branch/attempt identifiers in observations. Signature checks alone cannot establish cache-key retention or parameter forwarding.
4. No authenticated live cache read/write, latency or answer-quality observation was made; those acceptance items remain separate.

## Coordination update for lead

Task row: `S08 | Fresh flow/wrapper/history sweep | /root/sweep_flow | done | R06/R09/R12/R15/R24 | knowledge/notes/S08-flow-sweep.md`.

Log: `2026-11-29 /root/sweep_flow independently checked six primary source groups; no material new technique or correction in the bounded flow/static/wrapper/history scope; sharpened existing final-wire and idempotence fixtures; live/release gaps remain.`
