# F11 Machine-readable evidence audit

Owner: `/root/final_evidence`. Claimed/completed for review: **2026-11-29**. State: in review. Research only; no product code, registry edits, shared coordination changes, commits or provider calls.

## Scope and verdict

Read AGENTS.md, live status/task board/index, S10 evidence sweep, R26 skill-test requirements, R28 machine registry and its limitations. Inspected all 40 claim records and 14 technique records structurally, then independently reopened three current primary documentation surfaces. This is a bounded evidence audit, not independent verification of all 40 claims or whole-program saturation.

**No material factual reversal was found in the sampled source-backed claims.** Existing unresolved constants remain excluded or qualified. The registry is a sound initial extraction, not yet a complete inventory of every claim and technique in the larger, still-growing research corpus. That completeness distinction was already identified in R26 and later wave notes; it must remain a build acceptance condition.

## Local structural checks (observed, not provider experiments)

- Claim count: 40; technique count: 14.
- All claim IDs unique; every claim has a provider, nonempty scope, as-of date 2026-11-29, confidence, source URL/locator/check, and nonempty limitations.
- Every source URL uses HTTPS; distinct source URL count: 45.
- Every technique claim reference resolves to a registry ID.
- `last_successful_refresh` remains null; no successful full refresh or live experiment is implied.

These checks establish schema/reference consistency only. URL presence or HTTPS does not prove source authority, reachability or semantic support. A token such as `explicit`, `cache` or `paired` in `sources.check` is a search cue, not an automated truth test. Semantic comparisons still need the scoped assertion and exact context, as R13/R27 already require.

## Independent primary-source checks

All assessed on **2026-11-29**, through the web retrieval tool. Tool reports a current crawl, but source-origin freshness is not independently established; retain R27's checked-at versus origin-freshness distinction. Confidence is high for the retrieved documentation's stated surface, not for an installed SDK, live provider implementation, or this project's compatibility.

### P1 OpenAI guide

Primary URL: https://developers.openai.com/api/docs/guides/prompt-caching

Inspected guide sections on explicit/implicit breakpoints, earlier-model cache keys, and usage accounting (retrieved lines 1129-1145, 1402-1439, 1560 and 1864-1925). Sampled `OPENAI_MODES`, `OPENAI_KEY_SCOPE`, `OPENAI_USAGE` and `T_USAGE_NORMALIZATION` agree with the guide: mode eligibility matters, write slots are bounded, earlier keys concern routing, and ordinary input is obtained by removing reads and writes from the inclusive total. No pricing multiplier was promoted as universal by this audit. Explicit mode and automatic placement must share the full request's write-slot budget.

The 50-versus-80 lookup-selection issue is not encoded as a numeric rule. `OPENAI_TTL` explicitly notes the Chat request-schema versus block-schema 12h uncertainty. Retain that limitation rather than treating source-type admission as proof of server/deployment acceptance. No new resolution of those already documented contradictions was found.

### P2 Anthropic guide

Primary URL: https://platform.claude.com/docs/en/build-with-claude/prompt-caching

Inspected automatic/block enablement, hierarchy, usage breakdown and mixed TTL sections (retrieved lines 101-150, 388-415 and 537-551). `ANTHROPIC_ORDER`, `ANTHROPIC_AUTOMATIC`, `ANTHROPIC_USAGE` and `ANTHROPIC_TTL_ORDER` agree with those scoped passages. Native ordinary input, cache reads and writes are disjoint. Longer TTL controls precede shorter ones. The registry's reminder to count automatic controls with explicit markers is necessary; the word separately must never be read as a separate marker budget.

The guide's illustrative usage example in its TTL section should not override its explicit native accounting equation or become a recorded provider response. The registry's generic documentary/no-live limitation remains required.

### P3 LiteLLM callback guide

Primary URL: https://docs.litellm.ai/docs/observability/custom_callback

Inspected SDK CustomLogger registration, proxy-only hooks and per-attempt deployment hooks (retrieved lines 41-110). `LITELLM_CALLBACKS` accurately distinguishes logical request hooks from deployment attempts and proxy-only interfaces. The guide's examples do not establish dispatch in a particular installed version. Keep the registry limitation requiring pinned-dependency integration tests.

## Known completeness gaps to carry into build

These are reconciliations with existing research, not newly discovered provider mechanisms:

1. S02 and S10 require usage provenance and preservation of SDK nested field presence. There is no dedicated machine claim ID for those contracts in this 40-claim extraction. `T_USAGE_NORMALIZATION` mentions absent-versus-zero, but that does not capture normalized-synthetic-zero or SDK-fieldset evidence. Before generating authoritative rules, add sourced registry entries or a traceable supplemental registry that the generator consumes.
2. S03's batch-line callback and no-log exclusions are not represented by `LITELLM_CALLBACKS` alone. Add claim linkage/limitations so generated skills cannot promise every request is captured merely because a logger was attached.
3. The 14 extracted techniques do not by themselves establish coverage of every research technique, including later review-only trie/RAG ordering candidates. R26's independent required-technique inventory and omission mutation tests remain mandatory. Keep conditional/unimplemented techniques visible with their limitations; do not silently omit them from both docs and skills and call parity complete.
4. Moving SDK main URLs remain current-source observations, not immutable installed-version evidence. Preserve source scope and verify final payload/dispatch separately. All-high confidence labels refer to narrowly scoped documentary claims, never to end-to-end provider support or measured outcomes.

The three sampled primary surfaces agree with the conservative architecture direction. Build may rely only on the claims actually traced and qualified; this audit is not permission to infer facts for unfamiliar models, native APIs or wrappers.

## Lead handoff

Mark F11 in review and link this note. No registry correction was applied. Reconcile the known late-wave completeness items into the machine evidence input and independent coverage inventory before claiming generated parity or exhaustive reference coverage. No new factual reversal in the sampled assertions; no whole-program saturation certification.
