# R02V: independent OpenAI lookup-policy verification

Owner: /root/openai/openai_semantics_verify. Task state: completed (research complete; provider behavior unresolved). Claimed and retrieved: 2026-11-29. Deadline: four minutes. Parent owns shared board/log updates. No product implementation or commits.

## Conclusion

The discrepancy is reproducible across current primary documents. The guide describes a more specific candidate-selection policy than the generated SDK and API reference. Public source inspection cannot establish which description matches the deployed service. Keep the lookup window unknown in capability logic; expose the documentation conflict in the reference rather than choosing a count by majority vote. Confidence: high that the documentation differs; low on the exact live policy. This does not undermine the consistently documented four writes per request.

## Sources and observed claims

All sources retrieved 2026-11-29. Main branches and documentation pages are mutable, so recheck before using later.

| ID | Primary source | Observation (paraphrase) | Confidence |
| --- | --- | --- | --- |
| OA-L01 | https://developers.openai.com/api/docs/guides/prompt-caching.md#how-prefix-matching-works | GPT-5.6+ explicit-only lookup checks first two and latest fifty explicit boundaries. Implicit mode adds its boundary, up to twenty earlier eligible endings, and the initial consecutive developer-block endpoint. | High as a description of this document; unresolved as a deployed-service guarantee. |
| OA-L02 | https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_create_params.py | ResponseCreateParamsBase.prompt_cache_options and PromptCacheOptions docstrings describe matching against up to the latest eighty conversation breakpoints and no content-block lookback limit. | High as source-code observation; unresolved as backend policy. |
| OA-L03 | https://developers.openai.com/api/reference/resources/responses/methods/create | prompt_cache_options description repeats the latest-eighty wording. Its mode schema documents implicit default, up to three explicit writes alongside an implicit write, or four explicit writes without the implicit one. Explicit mode with no explicit breakpoints does not cache. | High for schema/documentation; new semantics corroborated by SDK and guide. |

The SDK identifies itself as generated from the OpenAPI specification. Therefore OA-L02 and OA-L03 are corroboration of an API contract description, not two independent observations of the deployed backend. This is an inference from their shared wording and generation provenance, not a proven release chronology.

## Reconciliation attempted

Read current official markdown guide, public generated Python SDK source and current generic Responses API reference. The guide supplies a specific first-plus-last policy; the others supply a looser maximum and say latest rather than first-plus-last. An eighty upper bound might contain the guide's smaller number of candidates, so the numeric maximum alone is not a logical proof of contradiction. The boundary-selection descriptions nevertheless cannot be treated as equivalent. No source establishes precedence or rollout version. Live provider calls were not made: this environment reports shell network restrictions and no authenticated provider fixture was supplied to this subtask. No simulated result is presented as evidence.

## Product decision and verification procedure

1. Do not encode either fifty or eighty as a provider invariant. Do not promise reuse for an old boundary merely because it falls within either count.
2. Keep the stable shared-prefix boundary explicit, preserve conversation boundaries, and measure actual cached-token usage. This is a conservative implementation decision, not an independently proved optimum.
3. To resolve experimentally, use an authorized real model and fixed payload, write distinct eligible prefixes, then probe preserved boundaries older than fifty and within eighty. Control model/version, account, region, cache keys, service tier, TTL, concurrency and elapsed time; record raw usage. A miss is not conclusive by itself because routing or expiry can cause it. Repeat paired probes including a recent known-positive control.
4. Reopen documentation and release notes and record timestamp before interpreting those results. If behavior remains ambiguous, retain unknown rather than inferring server policy from SDK comments.

## Leads and handoff

- OA-LEAD-LOOKUP: unresolved exact lookup boundary policy; priority high for advanced long-history optimization, nonblocking for four-boundary workflows.
- OA-LEAD-ROLLOUT: request an official clarification through a maintainer-approved issue or support channel when appropriate; no external message sent.
- Parent task R02 can link this independent note in its contradiction section. Shared TASKS/LOG entries should mark this verification done while preserving the provider-policy lead as unresolved.
