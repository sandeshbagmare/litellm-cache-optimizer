# F08: final bounded flow, scanner and wrapper source review

Owner: `/root/final_flows`. Claimed and assessed: **2026-11-29**. State: complete, ready for lead review. Read AGENTS.md, coordination STATUS/TASKS/index, R06/R09/R12/S08/R15 before independent source checks. Lead owns shared board/log/index edits. No product code or plugin manifest written.

## Verdict

**No material new optimization technique, architecture correction or contradiction within this conservative scanner/flow/wrapper scope.** The sampled primary sources support existing boundaries: source reconstruction is symbolic until observed, endpoint transforms matter, marker accounting is request-wide, attempt attribution differs from logical-call attribution, and structural prefix tests do not prove actual provider reuse.

This scoped verdict does not establish whole-program saturation. Missing released-LiteLLM transport tests, real provider captures and diagnostics preservation remain known gaps rather than newly discovered techniques. No upstream tests, provider calls, target imports or runtime compatibility experiments ran in this task.

## Independent current-source checks

All four sources below opened through the web tool on 2026-11-29. Assessment time is known; origin freshness/immutable revision was not exposed by that tool. Main-branch URLs are mutable. Confidence is high about sampled retrieved code/reference text, medium about unspecified released packages, and no confidence claim is made about live provider execution.

### F08.1 Endpoint-specific final bodies remain the evidence boundary

Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/openai/chat/gpt_transformation.py

Locators: `targets_openai_hosted_endpoint`, `_messages_and_tools_in_cache_mark_dialect`, `_prompt_cache_ordered_messages`, `transform_request`; sampled lines 114-153 and 548-687.

The transformer uses endpoint/capability context when preserving, translating or removing cache marks. Its final request passes messages through transformation and conditionally orders system content. This corroborates R06/S08: neither an accepted Python parameter nor early message metadata proves provider receipt. An optimizer must not globally reorder messages based on this implementation. Test final bodies for distinct configured routes and preserve caller-owned data across fallback. No change to the existing design is required.

### F08.2 Marker census and attribution already require distinct scopes

Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/integrations/anthropic_cache_control_hook.py

Locators: `_blocks_reserved_outside_messages`, `_points_with_a_slot_left`, `_apply_message_injections`, `_stamped_for_prompt_hook`, `record_gateway_injection`; sampled lines 972-1027, 1359-1375, 1588-1629.

The hook reserves external marker capacity, preserves existing marked targets and carries information unavailable to its prompt hook. Its attribution comments explicitly distinguish shared request metadata/call IDs from deployment-specific injection. This refines an existing test, not the architecture: a shared logical call identifier alone must not establish which fallback attempt received a marker. Preserve separate logical-request, attempt/deployment, endpoint and observed-boundary fields. Configuration presence still cannot prove an eventual tool-config marker was emitted.

### F08.3 Static extraction and transformed-source validation stay separate

Source: https://docs.python.org/3.14/library/ast.html

Locators: AST node-position attributes; `ast.parse`, `ast.unparse`, `ast.literal_eval`; sampled reference lines 66-67 and 1833-1869.

The reference supports source syntax inspection, distinguishes parsing from successful compilation and warns that unparsing need not recreate original source. Literal evaluation does not resolve arbitrary runtime expressions and has resource-exhaustion caveats. These support R12/S12's bounded read-only scanning, explicit unresolved values and narrow validated spans. Treating a literal/symbolic prompt map as the exact runtime provider body remains unsupported. Existing encoding/resource and compile checks should be retained; no new transform technique is justified.

### F08.4 Captured structural requests are not raw bytes or cache hits

Source: https://raw.githubusercontent.com/openai/codex/main/codex-rs/core/tests/suite/prompt_caching.rs

Locators: `assert_eq_without_metadata_or_item_ids`, `overrides_turn_context_but_keeps_cached_prefix_and_key_constant`; sampled lines 61-65, 426-434 and 439-517.

The tests use a mock server and compare captured JSON, with helper removal of metadata/item IDs. They check append-only content and stable cache keys across context changes. This independently supports R09/S08/R19's structural regression pattern while confirming its stated limitation: filtered JSON equality is not exact wire-byte identity or a provider cached-token observation. Snapshot results must name their capture/normalization boundary and test that boundary consistently.

## Existing acceptance work retained

- Pin the tested LiteLLM release and capture actual direct/async/Router/proxy final requests; mocks of this project's wrappers alone cannot prove those integrations.
- Preserve protocol/model/deployment scope and unknown-value findings. Do not infer an unfamiliar model's cache capability from another family's name.
- Test retries/fallbacks and reused prompt objects per attempt; ordinary logical-request metadata cannot prove deployment attribution.
- Keep R15's diagnostics response-preservation gap explicitly unverified until the relevant native/completion paths are tested. This task did not newly inspect all diagnostics paths.
- Separate source checks, structural mock tests, controlled simulation, recorded real calls and live measurements in reports.

These are already recorded requirements, not newly accepted provider facts or experimental outcomes.

## Coordination entry for lead

`F08 | Final conservative flow/scanner/wrapper source sweep | /root/final_flows | done | R06/R09/R12/S08/R15 | knowledge/notes/F08-flows.md`

Log: `2026-11-29 /root/final_flows independently reopened four primary source groups; no material new technique/correction in bounded conservative scanner/flow/wrapper scope; retained final-wire, attempt attribution and source-vs-runtime evidence limits; no product code or live measurements.`
