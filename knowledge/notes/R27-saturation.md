# R27 Runtime evidence saturation: material gaps found

Owner: /root/runtime_verification. Claimed/completed: 2026-11-29. State: in review. Research only; no product code or manifests. Scope: fresh review of R13/R14 and current KB against Addendum 1. Lead serializes shared coordination updates.

## Review scope and verdict

Read coordination STATUS/TASKS/KNOWLEDGE_BASE and inspected current notes R07 packaging, R08 measurement, R12 architecture, R13 runtime verification, R14 maintainer, R14a HTTP evidence, R15 Anthropic integration, R16 usage registry and R17 transports, plus R02V independent OpenAI reconciliation. This was a focused addendum provenance saturation pass, not a claim that every provider fact was reverified. The index was inspected in full; some wave2 notes remained in progress. Three material gaps below require contract/test additions. Therefore this is **not** a no-new-findings saturation result.

## S27-01: distinguish checking now from knowing the source is current at origin

**Primary fact, high confidence; retrieved 2026-11-29:** [RFC 9111 section 5.1](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.1) explains that Age is an estimated time since generation or origin validation, and absence of Age does not prove the origin was contacted. [Section 5.2.1](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.1) defines request cache directives as advisory. Thus requesting no-cache is not proof that an opaque retrieval tool fetched origin content. The RFC governs HTTP semantics; it does not establish how the particular agent web tool operates.

**Observed boundary:** the research web tool returns page content and crawl labels but did not supply complete response headers or an origin-validation attestation to this task. That is an observation of this run, not a general guarantee about every future tool. A search snippet is not equivalent to fetching the linked page, and neither should be described as direct provider experimentation.

**Gap beyond R13/R14a:** they separate semantic assessment from fetching/digests but do not explicitly preserve the distinction between assessment time, fetched representation time and origin freshness. A run could set checked_at=now and imply provider docs were validated at origin at that moment, despite having only a search index snapshot.

**Proposed project policy:** add retrieval_method (page_fetch, search_snapshot, local_snapshot), checked_at, retrieved_at when known, source_revision/content_digest when available, source_freshness (origin_validated, cache_age_known, unknown), and observed_source_date if independently supplied. Do not invent headers or crawl times. A semantically confirmed assertion can carry unknown source freshness; the report calls it confirmed against the source retrieved in this run, with freshness unknown. Search-only evidence remains limited/unverified for a changed high-impact provider rule until the linked primary page or equivalent official source can be opened. Prefer a focused actual page fetch over broad repeated searching. This adds honest precision without making ordinary public source verification impossible.

**Tests:** a tool result without freshness metadata must not gain origin_validated; a fresh assessment timestamp cannot change snapshot age; search-only evidence cannot masquerade as a page fetch. Unreachable pages retain stored-fact fallback and label per user requirement. A 304 cannot erase missing assessment provenance (R13/R14a still apply).

## S27-02: report coverage needs a denominator and dependency closure

**Primary supporting facts, high confidence; retrieved 2026-11-29:** [Agent Skills specification](https://agentskills.io/specification#optional-directories) allows referenced documentation, while its Progressive disclosure section explains that resources load when needed. [W3C PROV-DM](https://www.w3.org/TR/prov-dm/#term-Derivation) distinguishes a result derived from used entities and supports linking the producing activity and primary source. These establish format/provenance building blocks, not the exact coverage algorithm below.

**Gap in proposed reports:** three tables of confirmed, changed and unverified claims can be accurate for recorded rows yet omit a provider fact used through a referenced recipe, price calculation, usage adapter or wrapper recommendation. Checking each SKILL.md has at least one URL does not detect this. R15's diagnostics distinction and R16's usage details demonstrate that nested implementation facts matter as much as headline provider cache settings. Counting only attempts lets unattempted claims disappear.

**Proposed project policy:** before work, resolve the transitive dependency set for the specific skill/provider/model/API/deployment and techniques being used. Record applicable_claim_ids before checks. Every applicable claim gets exactly one final outcome; an unattempted check becomes unverified with reason not_attempted or tool_unavailable. Not-applicable facts remain outside the denominator but their scope exclusion is inspectable. Report coverage as confirmed/changed/unverified counts over total applicable claims and include any unresolved dependency identifiers. The per-change table links the exact applicable claims, including measurement formulas, pricing assumptions and API-preservation facts. It must not present universal all-facts-current status merely because a subset passed.

Keep generated dependency metadata with the distributed skill/reference bundle, not only in the repository KB that installed users may not have. Validate the actual release artifact resolves its relative reference links without reaching into maintainer/ or knowledge/ siblings. This closes the gap between repository generation parity and installed usability; R07/R14 already supply the artifact audience boundary.

**Tests:** put an unsourced threshold in a referenced provider recipe, remove a transitive measurement claim, or omit an evidence row for an applicable claim; validation/report coverage must fail or visibly mark unverified. A skill requiring no provider rule still includes the runtime verification step and states why no provider fact applies. Test both agents' direct facts and facts in their referenced checklists. Unrelated provider claims need not be fetched for a focused run.

## S27-03: exact evidence anchors and schema validation are distinct checks

**Primary fact, high confidence; retrieved 2026-11-29:** [W3C Web Annotation Data Model section 4.2.4](https://www.w3.org/TR/annotation-model/#text-quote-selector) describes selecting text with an exact fragment and surrounding prefix/suffix for disambiguation. [Section 4.2.5](https://www.w3.org/TR/annotation-model/#text-position-selector) warns positional selection is brittle when content changes. [Section 4.3.1](https://www.w3.org/TR/annotation-model/#time-state) describes a source time/version and persistent copy. This product need not implement JSON-LD or the complete annotation standard.

**Primary fact, high confidence for the named dialect; retrieved 2026-11-29:** [JSON Schema 2020-12 validation sections 7.2.1 and 7.2.2](https://json-schema.org/draft/2020-12/json-schema-validation#section-7.2.1) distinguish annotation and assertion vocabularies. Format validation under Format-Annotation is disabled by default; assertion checks are syntactic, not proof that a URI exists or its statement is true. The source is the official published JSON Schema dialect document, not a general claim covering every validator/version.

**Gap:** a section label and valid-looking URL are weak locators when docs contain multiple model tables or changed navigation. A JSON field with format=date-time may not actually be validated by the chosen implementation. Neither a well-formed URL nor a complete evidence JSON schema proves semantic verification.

**Proposed project policy:** keep a concise evidence paraphrase, exact heading/function, model/API scope and optional small quote/context anchor with representation digest or immutable revision. Avoid bulk quotations. Broken or ambiguous anchor matching becomes requires_assessment, not automatic fact-change. Validate dates/ordering and HTTPS source syntax explicitly using the chosen implementation's actual checks; reject impossible/future successful verification times relative to the run policy. A proposal evidence record must refer to an existing claim and concrete source assessment. Keep actor/method labels honest: agent-assessed, human-assessed, deterministic pattern check or experiment. The file is a record of the assessment, not a cryptographic attestation that an agent really browsed.

**Tests:** same heading containing separate model rules cannot match the wrong row; an insertion before an anchored paragraph does not silently redirect a positional citation; malformed dates, empty evidence, unknown claim IDs and later-than-report timestamps are rejected according to the declared policy. A URI syntax pass never sets confirmed. Fresh-agent skill execution remains required to test instruction usability.

## Provider contradiction reconciliation correction

R02V contains a useful nuance for the central contradiction log: a latest-eighty upper bound might include a smaller candidate set, so the counts alone are not a logical contradiction. The descriptions of selection (first two plus latest fifty versus latest eighty) are not interchangeable, and no observed source establishes server precedence. Use documentation mismatch/unresolved lookup policy wording, not a claim that source inspection proved one server behavior false. This is a reconciliation of already independently retrieved sources, not a new live experiment.

Primary references from R02V, independently opened during R13 on 2026-11-29: https://developers.openai.com/api/docs/guides/prompt-caching#how-prefix-matching-works and https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_create_params.py . Confidence high that current descriptions differ; exact backend lookup remains unresolved. Do not create a new experimental result from this note.

## Closed or dismissed leads

- Closed as design boundary: monthly byte-digest/ETag checks do not advance successful semantic refresh (already strong in R14/R14a).
- Dismissed as unnecessary infrastructure: full W3C PROV RDF/JSON-LD implementation. Small explicit JSON evidence records cover the user's traceability need; cited standards inform fields.
- Dismissed as impossible-to-prove generic promise: no evidence record can guarantee truth solely by structural validation. Report the method, source and uncertainty rather than market a self-verifying file.
- Still open, high: provider documentation mismatch resolution and actual deployed behavior; dedicated R02/R24 tracks own it.

## Handoff for lead

Mark R27 in review and link this output. Add S27-01/02/03 to the B13 acceptance contract; B14 uses the same source-state metadata where available but remains maintainer-only. No new product module is required solely for these findings: they are evidence/report fields and validation cases. All specified tests are proposed, not claimed executed. No remote commit or provider call occurred.
