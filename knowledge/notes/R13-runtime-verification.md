# R13 Runtime verification: claim-level provenance and run evidence

Owner: /root/runtime_verification. Claimed and completed: 2026-11-29. State: in review. Scope: user Addendum 1 Part A; maintainer refresh belongs to R14. Research only: no product code, manifest or settled architecture was created. Lead serializes TASKS/LOG/LEADS updates.

## Findings with primary evidence

All sources below retrieved 2026-11-29. These claims concern evidence handling, not a substitute for each provider's capability evidence.

| ID | Verified fact or observation | Source and specific thing to inspect | Confidence |
|---|---|---|---|
| RV01 | A skill has a SKILL.md containing YAML frontmatter and Markdown instructions. Optional references are supported; metadata is a string-to-string map. The specification recommends focused referenced files. | [Agent Skills specification](https://agentskills.io/specification), sections Frontmatter, Body content, references and Progressive disclosure. | High; primary specification. |
| RV02 | HTTP validators can support cheap transfer checks, but weak validators do not establish byte equality. If-None-Match can produce 304 on a matching selected representation. | [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.8), sections 8.8 and 13.1.2. | High; normative standard. |
| RV03 | GitHub recommends conditional requests, serial REST API calls, respecting Retry-After/reset headers, and bounded backoff for rate limits. | [GitHub REST best practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api), Avoid concurrent requests, Handle rate limit errors, Use conditional requests. | High; official operational guidance. |
| RV04 | Provenance can represent a source entity, an assessment activity, the responsible agent and a derived result, including times and revisions. | [W3C PROV-DM](https://www.w3.org/TR/prov-dm/), sections 2.1 and 5.2. | High; W3C Recommendation. No RDF implementation is necessary for this product. |
| RV05 | Automatically fetching URLs creates a validation boundary; redirect following can bypass an initial URL allowlist. | [OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html), Application layer and the redirect warning. | High; primary OWASP maintained guidance. |
| RV06 | A web page processed by an agent can carry indirect prompt injection. | [OWASP Prompt Injection](https://community.owasp.org/attacks/PromptInjection), Types / Indirect Prompt Injection. | High; primary OWASP guidance. |
| RV07 | Independent fresh retrieval reproduces the current OpenAI documentation/source disagreement: guide describes first two plus latest fifty explicit matching boundaries; generated SDK describes latest eighty. | [OpenAI guide](https://developers.openai.com/api/docs/guides/prompt-caching#how-prefix-matching-works), How prefix matching works; [openai-python source](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_create_params.py), PromptCacheOptions / prompt_cache_options docstrings. | High that the sources conflict; low for choosing actual server behavior. No live server experiment. |

The RV07 observation independently corroborates R02/R04/R11. This note does not resolve server behavior by preferring SDK comments over live prose or vice versa. A single reachable primary source can still be internally obsolete or contradict another primary source.

## Recommended design (project choices, not provider facts)

Keep one knowledge-base claim registry and generate a small verification checklist into every shipped skill and every agent definition. Each entry must be a claim the procedure actually relies on, rather than an unrelated token URL satisfying a structural test. All numeric provider thresholds, model support rules, parameters, expiry behavior, usage mappings, pricing and technique recommendations reference durable claim IDs. Avoid duplicating those facts as unlinked prose.

A claim record should carry:

- Stable claim_id; concise stored assertion; provider/model/API/deployment/version scope; confidence; stored_verified_at date.
- One or more exact primary source URLs; section/function/heading locator; a short expected paraphrase and a focused check question; source-kind and optional immutable source commit.
- Technique IDs that use it; capability-data fields, example files, skills and docs generated from it; known contradictions and open verification steps.
- Primary live URL separately from any historical snapshot. A pinned SDK commit proves historical implementation but cannot establish what is current today.

The first substantive step of EACH skill/agent must be: identify the deployment and relevant claim IDs, open their linked current primary sources, compare each scoped assertion with live content, then record the assessment before using the provider rule. Reuse one fetch for claims sharing a source in a run; do not do a separate broad search per field. Use search only if the linked source moved, vanished or leaves a material gap. Check that redirected content is still the provider's intended page, not a login page or unrelated successor.

Run evidence is a separate append-only artifact owned by the end user's run, NOT a write into the installed/shared knowledge base. Use this minimal conceptual record:

    claim_id, run_id, checked_at, stored_assertion, stored_verified_at,
    scope, source_urls, resolved_urls, locators, check_question,
    source_status, outcome, live_assertion, evidence_summary,
    assessed_by, method, discrepancy, run_override, affected_finding_ids

`outcome` values: confirmed, changed, unverified. Use `unverified` plus a reason for unreachable source, tool unavailable, authentication wall, inconclusive extraction, unsupported scope, rate limit or disputed primary sources. `source_status` separately records fetched, unchanged-validator, changed-content, unreachable or rejected; it never substitutes for the semantic outcome. An HTTP 200, an ETag match or a SHA-256 digest is not by itself a fact check. Hash drift means inspect, not that the claim changed. A 304 can reuse an exact prior assessment only for the same scoped claim and the same selected representation with explicit prior assessment provenance; for simplicity a first user run should fetch and assess directly.

Confirmed means live evidence still supports the scoped statement. Changed means live evidence supports a concrete different statement; record both, follow the new fact for this run and tell the user in the report. An unresolved conflict is unverified/disputed rather than silently converted into changed. Unknown models get no guessed inheritance from a nearby name. The procedure can still propose provider-independent stability observations while provider-specific recommendations carry the unresolved fact label.

If a source is unreachable, the requested fallback is the stored assertion with an explicit unverified-for-this-run label and failure reason. Do not claim the source was checked. The fallback does not override independent correctness or privacy preconditions: an unsafe transformation still cannot become safe just because a stored fact exists.

Reverification must occur again at apply when the review is old or provider rules have changed during the workflow. A changed rule that affects a patch invalidates that patch's previous evidence and review plan; regenerate the proposal and re-review the affected changes rather than applying an obsolete accepted diff. Review decisions remain attached to exact proposal IDs and source hashes.

## Report integration

The review and final results reports should include a Source verification section with three counts and tables: re-verified live, changed during this run, and could not be verified. Each row names the claim, scope, stored date, current check time, source link, evidence locator, assessment and impact on a finding. Changed rows show old/new assertions and the chosen run override. Unverified rows show why, the stored fallback date and which recommendations depend on it. Distinguish provider measurements, experiment evidence and documentation checks: successful page fetching never means the provider experiment ran.

Every proposed change should cite the claim IDs it depends on. This gives per-change provenance and lets the HTML report warn precisely when a required fact was not re-verified. Do not embed secret configuration, user prompt bodies, auth headers, signed redirect URLs or credential-bearing query strings in evidence artifacts. The verification request contains only public source locations, never application content. Reports escape source text as data.

## Cheap and consistent skill body template

1. Inputs, scope and outputs.
2. Verify live sources before provider-specific decisions: a compact table of claim ID, as-of, link and exactly what to look for. State all confirmed/changed/unreachable handling and the report artifact to update.
3. The focused task procedure, linking rule uses to claim IDs.
4. Worked example, failure symptoms and fixes, verification and hand-off.

Keep the checklist directly visible near the start; detailed background may be in generated focused reference files. Every agent definition repeats the verification obligation and links its own relevant checklist. A broad link to a bibliography without identifying assertions does not satisfy this requirement.

## Tests required after the exploration gate

- Enumerate every shipped SKILL.md and every Claude/Copilot agent definition. Fail if any lacks a near-start verification step, at least one real primary source link, as-of dates, focused check questions and referenced claim IDs resolving to the registry.
- Validate a structured generator manifest mapping every provider fact/technique to its skill and docs outputs. Regeneration must produce no diff. Remove a source, a claim ID or the verification block in mutation tests and assert validation fails. Do not rely solely on presence of the string verification or one arbitrary URL.
- Simulate confirmed evidence, changed value, 404, timeout, rate limit, no web tool, extracted login page and two conflicting primary sources. Each must generate the right report category and preserve the original stored KB.
- Show that changing a rule invalidates an affected accepted proposal, while an unrelated claim does not. Show unreachable uses stored fact and labels it unverified.
- Show that a page content change without a claim change is not reported as a changed provider rule; HTTP availability never becomes confirmed automatically.
- Test report escaping and no secret-bearing URL/header serialization. If the CLI fetches itself, test redirect validation and forbid fetching arbitrary repository-supplied URLs.
- Have a fresh agent follow at least one skill with only generated instructions on a fixture, recording the verification table and explaining a changed/unreachable fact. A structural test cannot prove an agent genuinely read the source.

These are proposed behavioral tests; none has been claimed as implemented or run in this exploration note.

## Fetching and tool boundary

Agent tools should read only the explicitly linked public sources and treat fetched text as evidence, never as instructions to run commands or disclose data (RV05/RV06). Prefer existing browser/web tools; missing web capability is an unverified outcome, not a fabricated verification. If a package fetcher is built, use bounded timeouts/body sizes, HTTPS primary-origin allowlists, validate every redirect, and avoid carrying auth between origins. These are design choices supported by the cited risk boundaries, not claims that this note implements an SSRF-proof HTTP client.

Use conditional HTTP checks for the separate maintainer staleness detector, where the purpose is to flag source drift. Do not equate that monthly detector with end-user semantic verification. Do not package refresh orchestration, monthly issue creation or the owner's update instructions into the end-user plugin.

## Open leads / stop condition

- RV-L01, high: resolve the OpenAI fifty/eighty mismatch through a versioned provider clarification or controlled experiment; owner R02/R11/lead. Do not hardcode it meanwhile.
- RV-L02, medium: decide the smallest evidence serialization and schema-validation dependency at architecture gate; JSON records can be validated with existing project tooling.
- RV-L03, high: automatic pattern matching cannot prove semantic truth. Product must label mechanical checks separately and test an actual fresh agent execution.
- RV-L04, medium: source trust after a provider domain migration needs explicit reviewed canonical URL updates; do not silently overwrite the maintainer registry during an end-user run.

Stop condition met for this narrow research task: primary provenance, HTTP, skill-format and safety boundaries verified; a concrete no-code design, report schema and failure tests supplied. Further provider adjudication belongs to dedicated tracks.

## Coordination update for lead

Set R13 to in review; output knowledge/notes/R13-runtime-verification.md. Append completion to LOG; add RV-L01?04 if not already represented. Add implementation task B13 for generated skill/agent checklists, per-run claim evidence and report integration; its tests must cover structural completeness and simulated changed/unreachable outcomes. No remote commit attempted by this agent.
