# S05 ? Fresh regression and quality-gate sweep

Owner: `/root/sweep_regression`. Claimed and completed: **2026-11-29**. State: in review. Research-only; no product code, installed tests, provider calls, or CI changes. Lead serializes shared coordination records.

## Scope and outcome

Read `AGENTS.md`, current coordination status/task board and the complete R19, R20 and R26 notes. Independently reopened seven primary sources through the web tool on 2026-11-29, including snapshot documentation, statistical references, the evaluation paper, official agent-evaluation guidance and repository-review controls.

**No material new technique or correction within this bounded scope.** The specific proposed contracts below remain supported. This is not a claim that all research, every provider or runtime experiments are saturated; the lead must combine it with the other fresh sweeps. The source origin's real-time freshness is not exposed by the web tool. Retrieval time records this assessment, not proof that each origin server was contacted directly.

## Independent evidence checks

All URLs in this table were opened independently on 2026-11-29. Confidence is high for what the retrieved primary document states; product recommendations are explicitly deductions or user policy.

| ID | Exact primary URL and locator | Retrieved evidence and result |
|---|---|---|
| S05-E01 | https://jestjs.io/docs/snapshot-testing ? Snapshot Testing with Jest; Best Practices; CI FAQ | Snapshots cover only the data supplied to a particular test. The document recommends version control, normal code review, deterministic inputs and inspecting root causes before regeneration. CI does not normally create/update snapshots without explicit update control. Corroborates R19 P01, explicit bounded prefix tests and separate baseline review. Does not prove Jest authenticates a human or establish exact Python/LiteLLM transport bytes. |
| S05-E02 | https://docs.pytest.org/en/stable/explanation/goodpractices.html ? Conventions for Python test discovery; Choosing a test layout | Discovery can use testpaths or explicitly supplied paths/node IDs and can be customized; unittest-style tests are supported. Corroborates inspecting actual repository conventions. The rule against adding a framework, CI or coverage policy comes from the latest user addendum, not pytest. |
| S05-E03 | https://www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm ? Analysis of paired observations | Before/after observations on the same objects are paired; analysis uses each pair's difference. Corroborates R20 Q04. This reference does not validate an arbitrary task/session sampling model or supply universal quality margins. |
| S05-E04 | https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html ? paired parameter; DegenerateDataWarning; Notes | paired=True resamples common indices. Degenerate BCa distributions can produce undefined interval endpoints. Corroborates keeping pairing, analysis method and inconclusive states explicit; no inferred confidence interval from a single score. The inspected page identifies itself as SciPy 1.18.0; adopting that package/version is not required. |
| S05-E05 | https://www.anthropic.com/research/demystifying-evals-for-ai-agents ? The structure of an evaluation; grader discussion | The official article separates tasks, trials, graders and environment outcomes, and explains variation across trials. Corroborates R20's distinct deterministic checks, model grading, stateful outcomes and repeated trials. It is practitioner guidance from the provider, not proof of quality for this project's not-yet-built optimizer. |
| S05-E06 | https://arxiv.org/abs/2306.05685v4 ? abstract and version record | The primary MT-Bench paper studies position, verbosity and self-enhancement biases plus reasoning limits. Its agreement figures apply to studied settings. Corroborates calibrated/blinded judge use and rejects importing the paper's agreement number as this product's accuracy. |
| S05-E07 | https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches ? About branch protection rules; settings | Branch protection can require reviews/checks, with documented bypass behavior. Corroborates R19's statement that a self-declared CLI approval flag is not authenticated human review. Repository controls must be intentionally configured and verified; they cannot be assumed or silently added to a target repository. |

No quotations copied; entries are short paraphrases. R19/R20/R26 contain broader evidence and proposed failure matrices. These independent checks do not replace their other sources.

## Challenges attempted and disposition

1. **Could canonicalizing JSON or masking volatile fields count as exact prefix stability?** No. R19 already requires a declared capture boundary and preserves order/whitespace within it. Snapshot scope limits support this conservative distinction. Exact provider request/token equivalence remains unclaimed unless captured at that boundary.
2. **Could regenerating a failing snapshot be treated as an optimization fix?** No. R19 already separates check/candidate/review and forbids automatic authoritative baseline updates. Snapshot review documentation agrees. An approval flag still cannot identify a human.
3. **Could a higher cached-token score offset a quality regression?** No. R20 already separates application invariants, quality and performance. A critical outcome failure must remain failed; stochastic quality needs a declared rubric, paired data and a predeclared margin.
4. **Could no significant difference be advertised as quality equivalence?** No. R20 already explicitly rejects that conclusion and retains missing/degenerate results as inconclusive. The fetched statistical guidance supplies no universal margin or sample count.
5. **Could no framework/CI in the user's repo justify adding one automatically?** No. The latest user addendum and R26 require preserving existing conventions and reporting that gap. Ready-made examples may be documentation artifacts without installing them into a target repo.
6. **Could passing the same generator's docs/skills parity check establish complete coverage?** No. R26 already demands an independently reviewed requirement inventory and omission/mutation tests. No additional test harness format needs adoption based solely on upstream examples.

## Build hand-off

Keep the existing R19/R20/R26 tests and policies; no new implementation task is required by this sweep. Minimum acceptance evidence still includes explicit prefix boundary/key identity, read-only ordinary snapshot checks, separately reviewed candidates, deterministic faults caught, quality/cache validity reported independently, missing-data failures, and no target CI/framework/coverage changes without separate user scope. Do not claim these tests have run until implementation executes them.

Pending experiments and host tests were not dismissed: live paired quality/cache behavior, actual plugin skill execution, exact provider transport capture and target-suite integration remain execution-stage work. No numeric quality preservation, coverage or cache improvement was measured here.

## Coordination update for lead

Mark S05 in review/done after checking this note; append a fresh-sweep completion entry to LOG and add its link to the KB index. Outcome: no material delta in regression/quality/baseline/CI scope; seven independently reopened primary sources. No shared files edited and no commit attempted by this agent.
