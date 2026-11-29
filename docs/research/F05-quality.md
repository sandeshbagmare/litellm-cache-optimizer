# F05 ? Final bounded quality and measurement review

Owner: `/root/final_quality`. Claimed and completed for lead review: **2026-11-29**. Read AGENTS, coordination status/tasks/index, R19, R20, S05, S11 and S07 before assessment. Research only; no product code, test-framework change, CI change, provider call or model quality experiment. Lead serializes shared records.

## Outcome

**No material new technique or correction within this bounded regression, evaluation and comparison-contamination scope.** The four primary sources below were independently opened through the web tool on 2026-11-29. Their retrieved content corroborates the existing contracts. This is one scoped final sweep, not proof of whole-program saturation or provider compatibility. Source-origin freshness is not exposed by this tool; the date records retrieval/assessment, not a guaranteed direct origin-server contact.

## Independently checked primary evidence

| ID | Exact primary source and locator | Finding and disposition | Confidence |
|---|---|---|---|
| F05-E01 | https://arxiv.org/html/2611.22238v1 ? section 2, Own-cache accounting / Concurrent conditions share caches; appendix O | The authors identify cross-condition prefix warming as a cost-comparison bias. Their previous-prompt token-overlap accounting is explicitly idealized and excludes expiration/eviction. Corroborates S07: isolate experimental arms where supported and disclose residual interference. Do not relabel overlap estimates as returned provider cache usage. | High for the paper's stated method/limitations; no reproduction here. |
| F05-E02 | https://www.anthropic.com/research/demystifying-evals-for-ai-agents ? Structure of an evaluation; Step 4 stable environment; Step 5 graders | The guide separates trial, transcript and final environment outcome, recommends clean trial environments, calibrated graders, deterministic checks where suitable, and an Unknown verdict for insufficient information. Corroborates R20: a plausible final answer cannot substitute for the intended state change, and missing evidence cannot pass a requested quality gate. | High for the retrieved official guide; application-level inference is stated as policy below. |
| F05-E03 | https://jestjs.io/docs/snapshot-testing ? snapshot scope; best practices; CI FAQ | Snapshots concern supplied test data. The guide recommends version control/review, deterministic inputs and examining failures before regeneration; CI does not ordinarily write snapshots without an explicit update option. Corroborates R19/S05: declare capture boundaries and keep ordinary checks read-only. | High for Jest; Python helper and human-review policies are project choices. |
| F05-E04 | https://www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm ? Analysis of paired observations | Before/after observations from the same objects form pairs and are compared through within-pair differences. Corroborates R20's matched-case design, rather than comparing unrelated aggregate scores. | High for the scoped statistical definition; this does not prescribe a universal sample count or quality tolerance. |

## Existing build contracts to retain

These are previously recorded engineering policies supported by the sources above and the user's addendum, not claims that implementation or live verification has happened.

1. Define the artifact being compared: exact rendered prefix bytes, a declared ordered structured representation, or captured transport bytes. A source/template snapshot does not establish the final provider request. Do not hide timestamp, whitespace or order drift through snapshot normalization.
2. Freeze corpus, case identity, initial state, permissions and repeats before paired comparisons. Preserve missing/failed pairs in the denominator and report them as incomplete/inconclusive. Keep deterministic application invariants separate from model-judge judgments and cache metrics.
3. Retain the explicit baseline cache-write policy from S11. A declared arithmetic fixture is not proof of provider economics or answer quality. Cost, tokens and latency remain separate measurements; quality and cache gates cannot compensate for one another.
4. Maintain an experimental cache-state/isolation record. Sequential execution alone is not evidence of cache isolation: it can retain warmed state. A documented isolated namespace, controlled fresh state or an explicitly limited comparison protocol is needed. If isolation cannot be established, disclose uncertainty instead of inventing a correction from idealized overlap.
5. Keep baseline candidate creation separate from ordinary tests and optimizer apply. A CLI acknowledgement cannot authenticate a human. Repository review controls are the stronger policy boundary. Use the target repository's existing framework, CI and coverage rules.
6. Label synthetic fixtures, recorded provider outputs, actual LiteLLM transport integration and live provider experiments separately. An unchanged canned answer validates only the fixture/evaluator, not live quality preservation. Zero executed live calls means live acceptance remains unverified.

## Recommended acceptance checks already covered by existing notes

No additional technique is queued from this review. Preserve the planned tests for altered timestamp/tool order; missing quality output or usage; degraded answer despite cache gains; duplicate tool side effects; stale/missing baseline; judge order disagreement; and incomplete pairs. S11's synthetic arithmetic remains a declared fixture target, not this sweep's measurement. The eventual test run must supply actual pass/fail/skip counts and measured scope before success claims.

## Coordination handoff

Set F05 to in review, output `knowledge/notes/F05-quality.md`, after lead review. Scope outcome: no material delta; four current primary surfaces independently retrieved; provider calls **0**, model quality trials **0**, product tests executed **0**. No shared coordination files or commits modified by this agent. Live paired quality/cache behavior and installed-client execution remain existing execution-stage leads, not dismissed requirements.
