# R02 OpenAI prompt caching

Owner: /root/openai. State: completed; independent contradiction check reproduced unresolved conflict. Claimed and retrieved: **2026-11-29**. Scope: official provider docs and SDK source. Confidence refers to documentation agreement, not a live provider experiment. No provider calls were made by this research task.

## Sources

Every URL below was opened on 2026-11-29. Main-branch SDK links are moving references: preserve a commit pin when packaging the final capability release.

- O1: https://developers.openai.com/api/docs/guides/prompt-caching ? mechanics, model-family differences, routing, minimum lengths, lookup boundary conflict.
- O2: https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_create_params.py ? actual generated request parameter definitions and comments.
- O3: https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_input_text_param.py ? actual content-block breakpoint schema.
- O4: https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_usage.py ? actual cached/write token usage schema.
- O5: https://developers.openai.com/api/docs/pricing ? model/tier/context-specific billing rates.
- O6: https://developers.openai.com/api/docs/guides/prompt-caching/diagnostics ? comparison diagnostics and eligibility.
- O7: https://developers.openai.com/api/docs/guides/your-data ? application-state retention and ZDR.
- O8: https://developers.openai.com/api/docs/guides/keep-prefix-unchanged ? history-edit effects and append-only patterns.
- O9: https://developers.openai.com/api/docs/guides/function-calling ? stable tools with allowed_tools.
- O10: https://developers.openai.com/api/docs/guides/reasoning ? configuration_update, preserved reasoning, input transformations.
- O11: https://developers.openai.com/cookbook/examples/prompt_caching101 ? historical Chat Completions examples and their usage fields.
- O12: https://developers.openai.com/api/reference/python/resources/responses/methods/create ? independently rendered API request reference.
- O13: https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/chat/completion_create_params.py ? Chat request fields; API-specific lifetime support must still be verified.
- O14: https://developers.openai.com/api/docs/guides/deployment-checklist ? production guidance corroborating new cache controls and preserved history.
- O15: https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/chat/chat_completion_content_part_text_param.py ? current Chat text-block breakpoint schema.

## Claim register

| ID | Finding / compact paraphrase | Evidence | Confidence / qualification |
|---|---|---|---|
| OA01 | Current guide distinguishes GPT-5.6+ from earlier models. Newer minimum is 1,024 visible tokens; earlier minima vary with request settings. | O1, O6 | High documentary; exact model/API must match. |
| OA02 | Earlier GPT-5.5 uses implicit 2,048-token intervals; other earlier intervals vary. Earlier cached counts exclude hidden tokens and round down to 128. | O1 | High documentary; not a universal cache-token algorithm. |
| OA03 | For earlier models, stable keys aid routing. Aim around 15 requests/minute across prefixes per key; deterministically partition busier traffic. Keys do not guarantee affinity/hits. | O1, O14 | High documentary; traffic heuristic, not a hard rate limit. |
| OA04 | GPT-5.6+ keys serve optional customer accounting; automatic routing needs no optimization key. | O1, O14 | High documentary. |
| OA05 | GPT-6.2 Responses puts top-level instructions after input and bills them uncached. Reusable instructions belong in the initial developer message. | O1, O8 | High documentary; never blindly rewrite instruction hierarchy. |
| OA06 | Guide lookup candidates: first 2 and latest 50 explicit breakpoints; implicit mode adds implicit/eligible message boundaries. SDK says latest 80. | O1 versus O2/O13 | **Unresolved contradiction**; do not encode numeric lookback. |
| OA07 | GPT-5.6+ prompt_cache_options accepts implicit (default) or explicit. Implicit writes one implicit plus latest three explicit boundaries; explicit writes latest four. Explicit with no markers does not cache. | O2, O12, O13 | High documentary; maximum four writes agrees with O1. |
| OA08 | Responses ttl accepts 30m (default) or 12h as minimum coverage. prewarm=true requests cache preparation without output. comparison_response_id requests diagnostics. | O2, O6, O12 | High documentary; do not send through an unverified LiteLLM adapter. |
| OA09 | Deprecated prompt_cache_retention is in_memory or 24h. GPT-5.5/5.5-pro and newer reject in_memory; dual-mode older defaults depend on ZDR. | O2, O7, O13 | High documentary; preserve model/organization distinctions. |
| OA10 | input_text content requires type and text; prompt_cache_breakpoint is an object with mode=explicit and optional ttl=30m or 12h; omitted ttl inherits request. Exact boundary is not token-block rounded. | O3, O12 | High source/schema; not the Anthropic cache_control shape. |
| OA11 | Responses usage.input_tokens_details contains cached_tokens and cache_write_tokens; optional cache_write_tokens_details splits ttl_30m_tokens and ttl_12h_tokens. input_tokens is total input, so ordinary input = total - reads - writes. | O4, O1 | High source; validate nonnegative partitions before costing. |
| OA12 | Example standard short-context gpt-6.2-sol rates per million: input $2, cached $0.10, 30m write $2.50, 12h write $5; long-context rates differ. | O5 | High retrieved price table, not a permanent default. |
| OA13 | Cache write is its own total rate, not a surcharge. Calculate each input partition at its own rate; do not charge writes twice. | O5, O1 | High; output/tool fees remain additional separate dimensions. |
| OA14 | Responses diagnostics support GPT-5.6+. Set prompt_cache_options.comparison_response_id to a recent same-organization response. Read prompt_cache_diagnostics plus actual cached_tokens. Comparison does not load history or change caching. | O6, O2 | High documentary; feature must be enabled where required. |
| OA15 | Data controls permit prompt KV state in encrypted GPU-local storage with maximum 24h retention; ttl minimum is distinct. GPT-5.5/5.5-pro in_memory errors. | O7, O2 | High documentary; do not equate ZDR with no application state. |
| OA16 | Editing earlier tool results, developer messages, or replacing history with summaries changes the prefix. New frontier models can discard subsequent reasoning, causing rework and potential quality effects. Prefer append-only updates. | O8, O10 | High; never promise caching optimization is semantics-free. |
| OA17 | Changes to tools/text.format or pre-GPT-6.2 instructions may alter prefix. Audit input_transformations for prefix_mismatch. | O8, O14 | High documentary; recording should omit sensitive prompt payloads. |
| OA18 | Keep tools stable; restrict callable subsets through tool_choice={type:allowed_tools, mode:auto, tools:[...]} instead of deleting definitions. | O9 | High official recommendation; evaluate effect on behavior/permissions. |
| OA19 | Supported GPT-6+ single-agent Responses accepts appended configuration_update for reasoning effort/format while request-level effort stays unchanged. Replay updates in original position. Automatic truncation and standalone compact reject histories with updates. | O10 | High documentary; requires API/model-specific support. |
| OA20 | Historical Chat Completions cookbook reports usage.prompt_tokens_details.cached_tokens and preserves image detail settings. Its example model/time is historical, so its old universal limits do not establish current limits. | O11 | High example observation; no evidence of current live availability. |
| OA21 | Chat request-level prompt_cache_options.ttl supports only 30m; its content-text breakpoint schema lists 30m or 12h. Treat Chat 12h overrides as unresolved/unsupported until independently tested; Responses explicitly supports 12h. | O13, O15, O1 | High schema observation; medium runtime inference. |

## Design consequences and implementation techniques

These are project design inferences from the claims above, not observed speedups.

1. **Split capability records by API and verified model family.** An OpenAI provider-wide automatic-only record would be wrong. Keep unknown models conservative and refresh from official docs before planning provider parameters. Exact source: OA01/OA07/OA10. Avoid guessed minima or mapping every model to 1,024.
2. **Introduce explicit static-prefix boundary proposals for supported newer APIs.** A reusable instruction block and unique per-call suffix need an eligible boundary, not only matching text. Treat changing request modes as a reviewed change. Source: OA07/OA10 and O1 gotchas; validation should verify transmitted payloads and real usage.
3. **Treat key sharding as model-dependent.** Earlier routing guidance does not justify adding random keys to every request; new optional accounting keys need clear isolation scope. Source: OA03/OA04. Do not include secrets/user identifiers in report text.
4. **Usage normalization must retain write partitions.** A measure that only compares read hit rate can report apparent improvement while 12h writes increase actual cost. Source: OA08/OA11/OA12/OA13. Use captured model/tier/date rates; preserve unknown cost rather than invent pricing.
5. **Preserve history before optimizing hit rate.** Proposed reordering and compaction can alter meaning or reasoning reuse, so never apply them automatically under a claim of semantic equivalence. Source: OA16/OA17. Review risk and evaluation results explicitly.
6. **Prefer supported incremental settings/tools over prefix rewriting where available.** allowed_tools and configuration_update are candidates for deliberate app refactors, not generic AST reorder rules. Source: OA18/OA19.
7. **Diagnostics augment benchmark observations.** Diagnostic comparison is optional, requires no raw prompt export, and does not itself cause a hit. Source: OA14. Report received versus missing usage separately.

## Worked payload shape (source-validated, NOT live-tested)

Derived from OA07/OA08/OA10. This is the **native OpenAI Responses** shape, not proof that litellm.completion accepts or translates it. A real stable policy must meet the verified model minimum.

```python
request = {
    "model": "gpt-6.2-sol",
    "prompt_cache_options": {"mode": "explicit", "ttl": "30m"},
    "input": [
        {"role": "developer", "content": [{
            "type": "input_text",
            "text": stable_policy,
            "prompt_cache_breakpoint": {"mode": "explicit"},
        }]},
        {"role": "user", "content": current_question},
    ],
}
```

No instruction wording is reduced. Whether separating blocks preserves the application's behavior must be evaluated before accepting a transformation.

## Measurement recipe (proposed experiment, not a result)

Use identical model/API/tier/settings/region and a sufficiently long stable policy. Record cold baseline and repeated unique-suffix requests, then introduce an explicit boundary. Capture total/read/write-by-TTL tokens, time to first token, total time, request errors, and input cost with dated rates. Keep output length controlled, randomize experimental ordering using isolated key cohorts where appropriate, and report first-request write cost separately from warm reads. Repeat below-minimum and early-prefix-change controls. No current run supports a numeric speedup claim.

## Contradictions / limitations

- **C-OA-01 unresolved**: O1 guide says first 2/latest 50 explicit lookup candidates; O2/O13 source says latest 80. R02V independently reproduced the conflict and found the API reference also says 80; API reference and generated SDK likely share a specification lineage, so their agreement does not establish deployed behavior. See R02V-openai-lookup.md. Maximum four cache writes is consistent. Treat lookup count as uncertain and omit from capability automation pending resolution.
- **C-OA-02 training-hypothesis correction**: old assumptions automatic-only, fixed 1,024/128 limits, retention incompatible with ZDR, keys always improve routing are not valid blanket statements under current docs. Current sources win; this is a memory correction, not a dispute between current primary sources.
- Documentation is not a provider experiment. Shell networking failed in the parent environment. No claim that a live API accepted these new parameters is made.
- O2/O3/O4/O13 are moving source branches, not installed-version evidence. Check installed LiteLLM/OpenAI support and transport payload before applying new fields.

## Open leads / handoff

- L-OA-01 high: pin OpenAI SDK source commits and experimentally adjudicate lookup-window conflict (R02V independent research complete; unresolved). Web access to GitHub commits/API endpoint failed in this task, so commit pin is not yet verified.
- L-OA-02 high: verify LiteLLM native Responses/Chat passthrough for prompt_cache_options, prompt_cache_breakpoint, prewarm and write-token details; separate legacy adapter support from provider support.
- L-OA-03 medium: explicit-only/implicit transition experiments and interior-message extension controls; not executed here.
- L-OA-04 medium: model/tier/context-length pricing refresh and organization-retention eligibility; avoid baked prices.
- L-OA-05 medium: test provider-specific append-only additional_tools/allowed_tools and compaction/update compatibility before recommending app rewrites.

Task update for lead: R02 researched official guide, SDK schemas, pricing, data controls, diagnostics and agentic APIs; output is this note. No shared coordination edits and no commits by this agent. Sources and contradictions supplied; no product code and no fabricated measurements.
