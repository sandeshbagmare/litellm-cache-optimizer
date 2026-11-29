# F09 Final fresh runtime and maintainer refresh review

Owner: `/root/final_refresh`. Claimed and completed: **2026-11-29**. State: **in review**. Research only; no product implementation, manifest, shared coordination edit, commit or provider experiment.

## Scope and finding

Read root AGENTS.md, the coordination STATUS/TASKS/KNOWLEDGE_BASE index, and R13-runtime-verification, R14-maintainer, R27-saturation and S09-refresh-sweep. Independently fetched and inspected four primary specifications/references listed below. The retrieval tool supplied crawl labels, not an origin-validation attestation; source-origin freshness remains **unknown**.

**No material new gap or correction was found within the bounded runtime-verification and maintainer-refresh scope after the R27 additions.** This result supports that scope only: it does not certify all provider facts, all open leads, actual future implementation correctness or whole-program research saturation.

R27 already closes the substantive risks relevant to this brief: an applicable-claim denominator with transitive dependencies, separation of assessment time from source freshness, scoped evidence anchors and real date/URL validation. R13 already requires changed-rule impact invalidation and re-review of the affected accepted plan; R14 keeps the monthly staleness probe separate from a successful full research refresh. No replacement contract is proposed.

## Independent checks

All four sources were retrieved **2026-11-29** using page fetching rather than search-only snippets. Confidence: **high for these published source contracts**. The coverage algorithm, outcomes, safety preconditions and refresh success policy remain explicit project design decisions, not requirements invented by these standards.

| Check | Exact primary URL and locator | Source result, paraphrased | Reconciliation |
|---|---|---|---|
| F09-01 | https://www.rfc-editor.org/rfc/rfc9111.html#section-5.1 ; Age, especially the final paragraph; section 5.2.1 request directives | Age concerns elapsed representation generation/validation time; a missing Age header does not establish origin contact. Request directives cannot prove what an opaque tool actually fetched. | Confirms R27 and S09. Keep `checked_at`, retrieval method, representation date/revision where known and `source_freshness` distinct. Do not manufacture `origin_validated`. |
| F09-02 | https://www.w3.org/TR/annotation-model/#text-quote-selector ; sections 4.2.4, 4.2.5 and 4.3.1 | A text quote selector can carry exact text with surrounding context. Positions alone are brittle; state can identify a resource version/time. | Confirms the evidence-anchor proposal. This informs a small record; it does not mandate JSON-LD, prove semantic truth, or turn a failed text match into a changed fact. |
| F09-03 | https://www.w3.org/TR/prov-dm/#term-Derivation ; section 5.2.1 | Derivation can link generated and used entities with an optional activity, usage and generation path. | Confirms provenance fields and dependency linkage as suitable building blocks. Merely listing URLs does not establish that a result depends on them or that a claim was checked. The applicable dependency closure remains project policy. |
| F09-04 | https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule ; schedule note and cron description | Scheduled workflows use the default branch, can be delayed/dropped under load, and public-repository schedules can be disabled after 60 days without activity. | Confirms R14/S09: monthly scheduling is an alerting attempt, not an SLA or proof of semantic refresh. Preserve `workflow_dispatch` and visible failures. An unchanged-source job cannot advance `last_successful_refresh`. |

The published GitHub page currently also documents optional timezone configuration. S09 already records this; the chosen UTC schedule needs no change.

## Build contract to retain

These are previously established project acceptance requirements, restated for the lead rather than new research findings:

1. Resolve direct and referenced claim dependencies for the actual provider/model/API/deployment before the skill uses a rule. Enumerate `applicable_claim_ids` first. Give every applicable ID one final outcome; a missed check is explicitly unverified, not absent from the denominator.
2. Distinguish transport/source availability, assessed semantic outcome and source-origin freshness. A fetched page, body digest, ETag or 304 cannot set `confirmed` by itself.
3. Preserve a focused locator and scoped assertion. A source-body/anchor change opens reassessment. A concrete differently supported assertion records old/new values; conflicting primary sources remain disputed/unverified.
4. A changed rule invalidates only proposals whose direct/transitive evidence depends on it. Regenerate and re-review those proposals; never apply stale accepted patches because their source hash is unchanged. Unaffected proposals need not be invalidated.
5. If a source is unreachable, retain the dated stored fallback and visibly mark it unverified for this run. This cannot waive independent privacy, correctness or accepted-diff requirements.
6. Keep end-user overrides in their run evidence. Shared KB updates and the monthly >=12-actual-agent research process remain owner-only under `maintainer/`. A fetch worker pool is not an agent research pool.
7. Ship the claim/checklist dependency metadata needed at runtime inside the plugin artifact. Test release artifact inventory and relative references separately from source-tree parity.

## Verification expectations and limits

No proposed test was executed in this research task. Existing B13/B14 tests should exercise: missing applicable evidence rows, transitive omitted claims, unknown origin freshness, changed-page/same-claim, changed relevant versus unrelated claim, source failure fallback, 304 without prior assessment, ambiguous anchors, invalid dates, and end-user versus maintainer artifact separation. Fresh-agent skill execution remains required after generation; a structural test cannot prove actual browsing or useful reasoning.

No new lead is opened. Existing provider documentation mismatches, live experiments and full monthly refresh completion stay with their existing owners. Lead may mark F09 in review, link this note and append completion to LOG.md. Local research does not imply remote publication or a completed maintainer refresh.
