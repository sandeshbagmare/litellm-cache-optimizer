# F12 ? Final acceptance and threshold review

Owner: `/root/final_acceptance`. Claimed and completed: **2026-11-29**. State: complete for lead review. Research only; no product code, provider calls or product tests. Read root AGENTS, STATUS, TASKS, knowledge index and S11/R08/R12/R19/R20. Lead serializes shared coordination files.

## Independent primary-source checks

All four sources were opened **2026-11-29**. Confidence is high for the scoped statements below, not for unexecuted product acceptance. Web retrieval time is known; origin-server freshness is not exposed by the research tool.

| ID | Exact primary source | Checked statement / locator | Confidence |
|---|---|---|---|
| A01 | https://developers.openai.com/api/docs/guides/evaluation-best-practices | ?Design your eval process? specifies objective, dataset, metrics, comparison and continuing evaluation. Examples attach their numeric criteria to particular applications. Its anti-patterns reject generic metrics and uncalibrated automated evaluation. | High, official methodology; no universal numeric threshold established |
| A02 | https://docs.pytest.org/en/stable/how-to/skipping.html | ?How to use skip and xfail? distinguishes unavailable-resource skips, expected failures and unexpected passes; skip/xfail counts are separate from passing tests. | High, official framework behavior |
| A03 | https://jestjs.io/docs/snapshot-testing | ?Tests should be deterministic,? ?Treat snapshots as code,? snapshot scope, and CI FAQ support fixed-input checks, reviewed baselines and no routine CI snapshot rewriting. This is Jest's documented behavior; the optimizer's framework-neutral policy is an inference. | High for Jest; transfer explicitly a policy |
| A04 | https://www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm | ?Analysis of paired observations? defines naturally matched measurements and within-pair differences. A before/after quality comparison must retain the matching unit to claim a paired result. | High, NIST methodology |

No provider-model, pricing, TTL or caching-limit fact is introduced by this review. Those remain under the provider notes and their source verification procedures.

## Acceptance contract after the latest addendum

The latest duplicate addendum is authoritative. Its test/CI/coverage rules are user requirements rather than externally discovered provider facts:

- In a target application, adopt its current test framework, test organization, CI and coverage policy. Do not introduce a new framework, CI pipeline or coverage threshold when absent. A ready-made example is reference material, not permission for an automatic target-repository installation.
- Add the optimization's guarding tests in the same accepted change and existing style. If there is no test framework, report the gap and leave that adoption decision to the user. Deterministic checks and opt-in live tests are separate evidence tiers.
- Record minimum cache gain and maximum quality loss before comparison; preserve an existing coverage threshold exactly when applicable. A target without coverage reports `coverage=null` with a reason, not 0% or an invented minimum. Gate integration uses existing CI only.
- Every run exports commit reference, commands, pass/fail/skip/error counts, coverage availability, cache counters and their completeness, pricing origin, and quality comparison status. Missing measurements stay null/inconclusive. An optimization without both measured cache gain and measured quality change remains unverified; coverage is an additional requirement only where measured by that repository.

These requirements are consistent with R19/R20 and S11. They do not conflict with the separately and explicitly authorized maintainer-only monthly GitHub Actions workflow. The new optimizer repository may define its own tooling; it must not project that tooling into unrelated target repositories automatically.

## Numeric fixture protocol retained

S11 already independently checks R08's arithmetic. Preserve its complete declared case: **20 total calls**, one cold write plus nineteen warm reads, 8,192 reusable fixture symbols and 2,048 dynamic symbols per call. The exact expected buckets are reads **155,648**, writes **8,192**, ordinary input **40,960**, total **204,800**. Eligible-prefix reuse is **95%** and all-input read ratio **76%**. Illustrative weights 1 / 0.1 / 1.25 give **67.4%** lower modeled input cost against the explicitly ordinary-only, zero-write baseline.

These are mathematical fixture targets, not provider tokenization, live cost, latency or answer-quality measurements. The source methodology supports declaring objectives, not those particular values (A01). R12's separate ten-call/90% example is a different fixture, not an inconsistent result. Select and label the concrete schedule rather than silently combining denominators. If a changing-prefix baseline writes each call, its write costs must be modeled; zero reads does not imply zero writes. R08/S11 already establish this boundary.

Do not use a repeated canned answer as evidence that the optimized prompt preserves real model answer quality. Separate deterministic application invariants, recorded-corpus evaluator checks and live paired model evaluation. Pair task/session/repeat and initial state before calculating quality delta (A04); preserve missing pairs and unknown grades. Cache gain cannot compensate for a failed quality gate. Existing R20 already covers order-biased judges and application-specific margins.

## Test evidence and acceptance reporting

Keep three denominators visible: deterministic contract cases, installed-LiteLLM transport cases, and real-provider capture/live cases. A fake Router or official documentation JSON example cannot satisfy real-package or recorded-real-call acceptance. Absent LiteLLM/network/verified provider credentials leaves the relevant integration cases skipped/unverified with the blocker (A02). Do not hide that deficit inside a high total deterministic pass count.

Existing fault inventory is sufficient for this scoped review: timestamp and tool-order mutations; malformed/unknown usage; explicit-zero precedence and provenance; degraded output despite good cache counters; missing measurements; dropped wrapper parameters; accepted-only/stale edit refusal; idempotence and byte restoration. Snapshot checks must retain the declared capture boundary and must not normalize away injected prefix drift (A03). Candidate baseline export is separate from human review/approval; optimizer apply and normal CI checks do not approve replacements.

## Sweep outcome and handoff

**No material new acceptance technique, source contradiction or methodology correction was found in this bounded final review.** The fresh checks corroborate S11/R08/R12/R19/R20. The latest addendum's conditional coverage language is already compatible with those notes; the bullets above make the final implementation contract explicit without changing it.

Open blockers remain known and must not be closed by this note: real LiteLLM compatibility runs, genuine provider captures/live tests, actual quality cases, measured overhead/latency and published repository/Pages verification. No global saturation claim is made; the lead must combine all fresh-sweep results.

Execution in this task: four primary pages independently reopened; product tests **0**; provider calls **0**; no benchmark result newly measured. The note's read-back is the only file verification. Proposed board update: F12 ? in review/done after lead synthesis; output `knowledge/notes/F12-acceptance.md`. No shared-file edit or commit by this agent.
