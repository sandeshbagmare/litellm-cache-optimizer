# S01 Fresh provider sweep

Owner: `/root/sweep_provider`. Claimed/retrieved/completed: **2026-11-29**. State: complete for the narrow source-review sweep; lead review pending. Read AGENTS.md, STATUS.md, TASKS.md, the knowledge index, and R01/R02/R03/R04/R05/R11/R23/R24 before drawing conclusions. No product code, manifests, live API calls, secret access, shared coordination edits or commits.

## Verdict

**No material new capability technique or correction in the inspected high-risk scope.** The conservative design consequences already in the notes survive this fresh review: resolve capabilities by API/model/deployment, distinguish an eligible lookup boundary from an actually written prefix, preserve read/write accounting, and do not invent disputed limits. This narrow result is not proof every provider statement was checked or that the entire research program is saturated. Unsourced exact integration recipes and live behavior remain unverified, as earlier notes already state.

## Independently reopened primary sources

All sources below were fetched and read on 2026-11-29. Confidence is high for the content retrieved, not live service behavior. Main-branch source remains mutable.

| Primary source | Scoped check and result | Consequence |
|---|---|---|
| https://developers.openai.com/api/docs/guides/prompt-caching | Reopened How prefix matching works, Summary of model differences, cache lifetime and Gotchas. New-model controls, model-specific thresholds, separate write charges and accounting-only newer-model keys agree with R02/R11/R24. | Retain model/API-specific capability records and separate latency measurements. |
| https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_create_params.py | Inspected `PromptCacheOptions`: source still describes 80 matching boundaries while guide describes first two/latest fifty. Request modes and four write slots agree. | Conflict remains unresolved; never hard-code the matching lookback. Schema presence does not prove LiteLLM forwarding. |
| https://platform.claude.com/docs/en/build-with-claude/prompt-caching | Reopened Automatic caching, cache limitations, lookback and retention. Current selected model minima, automatic control, bounded lookback and differing read prices agree with R01/R11/R24. New Fable/Mythos model names appear in the full current table; R01 expressly labels its shorter table selected, so this is not an error. | Keep selected records explicit; absence from the shipped table means unknown, not unsupported. Do not infer a threshold from a model-name substring. |
| https://aistudio.google.com/docs/caching | Current Interactions page agrees with R03: implicit-only surface; Gemini 4 cannot use explicit objects; current threshold table and cached-usage field match the note. | Do not mistake this page for GenerateContent or Cloud configuration. Preserve exact API scope. |
| https://api-docs.deepseek.com/guides/kv_cache/ | Persisted complete-prefix units, common-prefix establishment, example with two misses before later reuse, and hit/miss counters agree with R05/R23. No current numeric storage interval was found. | Do not promise the second call always hits or encode an old universal block minimum. |
| https://docs.mistral.ai/inference/conversations/advanced/prompt-caching | Current guide still describes a non-guaranteeing key and nested cached-token field; example reports 1008. The existing block-count contradiction remains open. | Do not reject a real count solely for failing a conjectured block multiple. |

## Important distinction checked rather than newly discovered

The OpenAI guide includes initial developer-message endings among implicit lookup candidates, while its shared-prefix gotcha still warns that a request writing only through a changing user tail does not establish a separate static-prefix write. Those statements are compatible when read as **lookup candidates versus prior writes**. Do not "fix" this apparent tension by claiming all implicit static developer prefixes necessarily hit, nor by claiming initial developer endpoints are never candidates. R02/R11 already have the correct conservative warning. Source: the same OpenAI guide, sections How prefix matching works and A shared prefix is not always a cached prefix. High documentary confidence; no cache experiment.

The fresh Anthropic page calls the default duration a minimum lifetime and describes deletion as prompt but not instantaneous. Use start-of-request-based lifetime controls for experiments; do not present a precise dashboard miss-time diagnosis or deletion deadline as observed fact. R18/R22 already require uncertainty labels, so this is corroboration rather than a new product requirement.

## Unreachable-source handling observed

A guessed legacy Mistral URL, `https://docs.mistral.ai/capabilities/prompt_caching/`, was unreachable through the web tool. The current canonical source above was reachable. No claim was accepted from the failed lookup; R05/R23 already carry the working source. Runtime skills must report unreachable sources and find a reviewed canonical successor rather than treating successful retrieval of a different page as automatic semantic verification. This operational failure does not establish the old page is globally offline.

## Remaining existing gaps, not silently resolved

- OpenAI/Azure fifty-versus-eighty lookup dispute remains open.
- No current official-provider call or real recording was produced by this sweep.
- Main-branch SDK observations require release pinning and transport tests for deployed guarantees.
- Threshold, TTL and field support for unknown model/API combinations remains unknown.
- This task independently checked six high-risk primary surfaces, not every source in all eight notes. Other sweep agents and the lead must cover the remaining scope.

Task handoff: mark S01 done/in review and append to LOG/index through the lead's serialized update. No new task necessary from this narrow sweep; preserve existing unresolved leads.
