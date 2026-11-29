# S09 Fresh refresh/runtime verification sweep

Owner: `/root/sweep_refresh`. Claimed/completed: **2026-11-29**. State: **in review**. Scope: Addendum 1 runtime source checks and maintainer refresh; no provider behavior claim, product code, manifests or architecture commitment. Lead serializes shared task-board/log changes.

## Scope and verdict

Read AGENTS.md, coordination STATUS.md and TASKS.md, and notes R13-runtime-verification, R14-maintainer, R14a-http-evidence, and R27-saturation. Independently opened four relevant primary sources and inspected the precise passages below through page fetching, not search snippets. The retrieval tool supplied crawl labels but not an origin-validation attestation; source-origin freshness remains unknown.

**No material new correction or missing technique was found within this bounded refresh/runtime-verification scope after R27.** The three R27 additions must be carried into implementation: distinct assessment/source freshness, an applicable-claim coverage denominator including transitive dependencies, and assessment anchors/real validation rather than string-presence checks. This is not a statement that the overall project, every provider, or every research lead is saturated. No live provider calls or direct HTTP transport experiments were performed.

## Independent primary-source checks

All sources retrieved **2026-11-29**. Confidence is **high for the cited specification/documented contract**, not for a particular future implementation.

| ID | Source and inspected locator | Verified result | Effect on current notes |
|---|---|---|---|
| S09-01 | [RFC 9111 section 5.1](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.1), Age; section 5.2.1, request directives | Age estimates elapsed time since generation/origin validation. Absence of Age does not establish origin contact. Request directives are advisory. | Confirms R27's separation of assessment time, representation state and unknown origin freshness. A tool's current checked-at timestamp must not become an origin-validity claim. |
| S09-02 | [RFC 9110 section 13.1.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.2), If-None-Match; section 8.8.3.2, comparison | If-None-Match uses weak entity-tag comparison; matching validators can therefore validate a cached representation without proving identical representation bytes. | Confirms R14a: an ETag/304 is transport evidence. Source-body drift and semantic claim change remain distinct. Existing baseline and assessment provenance are needed before reuse. |
| S09-03 | [GitHub workflow events reference, schedule](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule), schedule limitations and cron paragraph | Schedules may be delayed/dropped; scheduled execution uses the default branch. Public-repository schedules are disabled after 60 days without activity. The default timezone is UTC; the current page also documents an optional IANA timezone. | Confirms R14's proposed off-hour cron plus manual dispatch. Its UTC project choice remains valid. Optional timezone support is a documentary clarification, not a needed architecture or default change. |
| S09-04 | [W3C PROV-DM section 5.2.1](https://www.w3.org/TR/prov-dm/#term-Derivation), Derivation | Provenance can connect a derived entity to its source and optionally the generating activity, usage and generation. | Supports the small explicit evidence record already proposed. It does not prescribe the project's coverage algorithm or prove an assertion true merely because provenance exists. |

## Contract to preserve at the gate

The following are **project policies**, informed by the sources and already established in R13/R14/R14a/R27; they are not new provider facts or executed tests.

1. A focused runtime check begins by resolving the applicable claim set for the actual provider/model/API/deployment and all recipes, usage mappings, prices and measurement assumptions used. Unattempted applicable claims receive `unverified` with a reason. Do not report a perfect fraction over attempts while hiding missing attempts.
2. Keep `source_status` (fetched, validator unchanged, changed body, unavailable/rejected) separate from `outcome` (confirmed, changed, unverified), and from source-origin freshness. A successful request never automatically sets a semantic outcome.
3. A changed fact needs a concrete scoped replacement assertion and supporting live source assessment. A changed page digest merely opens an assessment task. Conflicting primary sources remain disputed/unverified rather than choosing whichever is convenient.
4. An unreachable source uses the stored fact with its stored date and an unverified-for-this-run label, as the user requires. It does not bypass semantic safety, privacy or accepted-diff preconditions.
5. Run-specific overrides and discrepancy reports remain in the user's run artifacts. They do not silently update the installed shared KB. An affected stale accepted plan is regenerated/re-reviewed before application.
6. The scheduled maintainer job checks availability/content staleness and opens triage issues. A full maintainer refresh performs claim-by-claim research with the required actual agent slot pool. Only that qualifying complete refresh may advance the last-successful-refresh marker; an HTTP thread pool is not a research-agent pool.
7. Installed artifacts carry enough dependency/checklist metadata to perform their own runtime checks without reaching into sibling `maintainer/` or repository-only KB paths. Artifact inventory/link tests are distinct from source-tree generation parity.

## Required implementation checks, not executed results

Preserve the existing R13/R14/R27 test cases: missing applicable row becomes unverified; an unknown source-freshness field never becomes origin-validated; changed bytes alone do not mutate a claim or refresh date; a 304 with no stored baseline remains baseline-missing; conflicting sources do not become confirmed; an omitted referenced claim fails coverage; fetched instructions are treated as untrusted data; a source/tool failure does not erase the stored fallback/date. Use a fresh agent run to test procedure usability, since structural checks cannot establish that an agent actually performed the assessment.

## Leads and handoff

No new material lead is opened by this scoped sweep. R27's existing provenance/coverage additions remain required, and provider documentation mismatches/live experiments stay with their owners. S09 is complete for lead review; output is this note. Please record task S09 `/root/sweep_refresh` as in review and append completion to LOG.md. No shared coordination file or git state was modified by this agent.
