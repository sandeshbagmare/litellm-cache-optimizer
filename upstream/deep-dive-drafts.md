# Deep-dive upstream issue drafts and filing decisions

Prepared **2026-11-30 (Asia/Kolkata)** for DD23. **No issue, pull request, comment or message was submitted upstream.** This is an authoring handoff, not an automatic filing queue. A source-function reproduction supports a source-function report; it does not establish a provider rejection, production incidence, lost money or a cache miss.

Evidence is inherited from the dated, commit-pinned [Continue](../knowledge/deep-dive/continue.md), [framework](../knowledge/deep-dive/frameworks.md), [LiteLLM](../knowledge/deep-dive/litellm.md), [Cline](../knowledge/deep-dive/cline.md), [OpenCode](../knowledge/deep-dive/opencode.md) and [Kilo](../knowledge/deep-dive/kilo.md) reviews. DD23 reopened the two pinned Continue implementation files and PR #6937 through web retrieval on 2026-11-30; source-origin freshness is unknown. Execution below is the DD06 receipt, not a second run by DD23. Other tracker states are the source notes' dated observations and must be refreshed before any filing.

## Draft 1: Continue request-wide marker census

**Proposed title:** `systemAndTools can return six cache_control blocks when four system blocks exhaust its local budget`

**Target:** `continuedev/continue`, `packages/openai-adapters`. **Status:** locally reproduced source concern; draft for review, with duplicate search and upstream regression execution still required before filing. Confidence is high for the recorded function result, medium for normal entry-point reachability, and unmeasured for service impact.

### Proposed issue body

At commit [`5522c6f44ca0ac3528b37244818fbfa39b5af470`](https://github.com/continuedev/continue/commit/5522c6f44ca0ac3528b37244818fbfa39b5af470), `CACHING_STRATEGIES.systemAndTools` spends its four-slot counter on system blocks, then independently calls `addCacheControlToLastTwoUserMessages`. That helper has no remaining-budget argument or whole-body census. A synthetic body with four system text blocks and two array-content user turns returns **six** marked text blocks. This report concerns the strategy's four-marker invariant; I have not sent this body to Anthropic or measured production cache behavior.

Reproduce at the strategy-function boundary with this entirely synthetic input; the model identifier is a placeholder and this body must not be sent to a provider:

```json
{
  "model": "fixture-only-not-a-provider",
  "max_tokens": 1,
  "system": [
    {"type": "text", "text": "system-1"},
    {"type": "text", "text": "system-2"},
    {"type": "text", "text": "system-3"},
    {"type": "text", "text": "system-4"}
  ],
  "messages": [
    {"role": "user", "content": [{"type": "text", "text": "turn-1"}]},
    {"role": "assistant", "content": "acknowledged"},
    {"role": "user", "content": [{"type": "text", "text": "turn-2"}]}
  ]
}
```

1. Save the input's JSON representation and apply `CACHING_STRATEGIES.systemAndTools` once.
2. Census `cache_control` on the returned system, tool and message content blocks.
3. Observe four marked system blocks plus the two user text blocks: **6**, despite `MAX_CACHING_MESSAGES = 4`. The original input remains unchanged in the recorded fixture.

Expected: allocation should respect one documented request-wide budget, including existing caller markers, or explicitly reject a body it cannot annotate within that budget. The small regression to add first is four system blocks plus array-content user turns; the existing cap test uses **string** user content and does not exercise these extra placements.

Primary implementation/test references:

- [Strategy and its helper call](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/AnthropicCachingStrategies.ts): `MAX_CACHING_MESSAGES`, `systemAndToolsStrategy`.
- [Conversation helper](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/AnthropicUtils.ts): `addCacheControlToLastTwoUserMessages`.
- [Existing strategy tests](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/AnthropicCachingStrategies.test.ts): the four-system-block cap case and nonmutation coverage.
- [Adapter conversion](https://github.com/continuedev/continue/blob/5522c6f44ca0ac3528b37244818fbfa39b5af470/packages/openai-adapters/src/apis/Anthropic.ts): `_convertBody` applies the strategy, then invokes the helper again for strategies other than `none`. That second call is not a shared-budget check.
- [Prior cap fix, PR #6937](https://github.com/continuedev/continue/pull/6937), merged August 5, 2025; later [user-turn addition](https://github.com/continuedev/continue/commit/30406a0cda0f0f642ec0e9065de6136fb21ccd14), February 25, 2026. This is a later fixture missing from the earlier cap coverage, not a claim the old PR was never merged.

The DD06 reproduction executed the pinned strategy/helper source using Node v26.13.1, import removal, `node:module.stripTypeScriptTypes` and a fresh `node:vm` context. It used synthetic data, no package installation, credentials or network requests. It did **not** run Vitest, the complete adapter dependency graph, mocked HTTP serialization or a provider request. Please treat any service-rejection or affected-release claim as outside this reproduction.

### Before filing

Search current open/closed issues and PRs for the strategy/helper names, six markers and the #6937 history. Record search date and matching records; no exhaustive duplicate search was completed here. Reproduce the fixture in the upstream unit-test environment at an explicit commit and lockfile, and retain the exact command/output. If reporting transport impact, also capture the final JSON through the actual adapter with mocked fetch. Keep this report limited to the reproduced census; do not attach speculative billing, latency or cache-hit claims. Check existing marker/TTL preservation and nonmutation when proposing a fix.

## Wrapper passthrough: hold, no issue draft prepared

The [framework review](../knowledge/deep-dive/frameworks.md) records a source-only discrepancy at OpenAI Agents SDK commit [`cecd9eb2152c5b1d617bacb7cedbec726cf7ab45`](https://github.com/openai/openai-agents-python/commit/cecd9eb2152c5b1d617bacb7cedbec726cf7ab45): native adapters forward direct `ModelSettings.prompt_cache_options` / `prompt_cache_retention`, while the inspected [`LitellmModel.acompletion` call](https://github.com/openai/openai-agents-python/blob/cecd9eb2152c5b1d617bacb7cedbec726cf7ab45/src/agents/extensions/models/litellm_model.py#L622-L680) explicitly merges extras without listing those direct fields. **Unexecuted suspicion:** this can look like a silent configuration loss when switching adapters. Neither an installed wrapper call nor final transport was executed; support intent and extras precedence were not resolved. No bug or compatibility guarantee is asserted.

Promotion requires a provider-free fixture that captures actual `acompletion` arguments for direct settings, `extra_args`, `extra_body`, conflicts and unset defaults; it must preserve ordered tools/messages. Then test the selected LiteLLM version/provider/API/endpoint through mocked HTTP and inspect the terminal body. Separate native OpenAI controls from Anthropic-compatible marker dialects. Recheck the wrapper's documented supported settings and tracker before deciding whether the result is a defect, an intentional limitation or a documentation request. Configure a supported terminal adapter/proxy before recommending a new mutating wrapper.

## Existing reports and reasons not to file

Tracker status in this table is **recorded on 2026-11-30 in the linked deep-dive notes**, not a promise of present release behavior. DD23 also reopened #30319 and observed its closed page; this did not test a fix.

| Lead | Disposition and reason |
|---|---|
| LiteLLM [#30319](https://github.com/BerriAI/litellm/issues/30319), SDK-to-proxy marker loss | **Prior closed report; duplicate risk.** Current pinned source preserves/translates markers conditionally by endpoint. Do not file the historical blanket assertion that every OpenAI-shaped route strips all markers. |
| LiteLLM [#38679](https://github.com/BerriAI/litellm/issues/38679), external-tool census | **Prior closed report; duplicate risk.** DD13 source already counts tool/external markers. No new counterexample was executed. |
| LiteLLM [#36083](https://github.com/BerriAI/litellm/issues/36083), streamed cache details | **Prior closed report; duplicate risk.** Current aggregation tests are separate evidence. Linked [PR #36089](https://github.com/BerriAI/litellm/pull/36089) was closed/unmerged; neither closure nor a proposed test proves released correctness. |
| LiteLLM [#43567](https://github.com/BerriAI/litellm/issues/43567), injection/role-relative targets | **Existing open report.** [PR #42683](https://github.com/BerriAI/litellm/pull/42683) was open/unmerged; [#42751](https://github.com/BerriAI/litellm/pull/42751) was closed/unmerged. Index and transport-survival observations were not executed here. |
| LiteLLM custom-pricing normalization; [#40277](https://github.com/BerriAI/litellm/issues/40277) Responses input basis | **Unexecuted suspicions / existing open report.** No complete pricing or bridge call-chain reproduction, actual branch arguments or measured bill. Do not file a confirmed overcharge. |
| Cline [#15167](https://github.com/cline/cline/issues/15167), [#15307](https://github.com/cline/cline/issues/15307), [PR #15174](https://github.com/cline/cline/pull/15174) | **Existing open discussion/proposal.** The note read source/tests; it did not execute the reported tool-loop wire failure. A new issue would duplicate the lead without new evidence. |
| OpenCode [#43507](https://github.com/anomalyco/opencode/issues/43507) | **Prior closed V1-only report.** Do not relabel it a reproduced defect in the reviewed V2 implementation. |
| Kilo [#12942](https://github.com/Kilo-Org/kilocode/issues/12942) / [#13022](https://github.com/Kilo-Org/kilocode/pull/13022) | **Prior closed historical mutation report.** No fresh reproduction at the pinned revision; tool/environment volatility alone is not proof of current mutation. |
| Continue tool-result-only and mixed string/array helper cases | **Recorded source results, not separate issues.** DD06 found zero markers for tool-result-only input and an older array turn marked after two newer string turns. Define the intended selection contract and check existing discussions before splitting either from the census report. |

All other miss, TTL, isolation, diagnostics, savings and quality concerns remain research leads unless a scoped request-boundary or provider experiment establishes them. See [maintainer follow-up](../knowledge/deep-dive/maintainer-follow-up.md) for preserving pins, rechecking tracker state and invalidating dependent guidance during the monthly refresh.
