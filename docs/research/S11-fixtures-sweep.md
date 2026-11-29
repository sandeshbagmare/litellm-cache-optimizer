# S11: Fixture acceptance and evidence sweep

Owner: `/root/sweep_fixtures`. Claimed and completed **2026-11-29**. State: complete for lead review. Research only; no product code or manifest. Read root AGENTS, STATUS, TASKS, and R08/R12/R16/R19/R20. Lead serializes shared coordination updates.

## Primary evidence independently checked

All sources below were opened **2026-11-29**. High confidence means the retrieved source supports the scoped statement; no provider call was made.

| ID | Source | Checked fact | Confidence |
|---|---|---|---|
| F01 | https://docs.python.org/3.14/library/unittest.mock.html#unittest.mock.patch | `autospec=True` checks available signatures; `create=True` can create absent API attributes. The docs warn this can yield passing tests against APIs that do not exist, and explain why integration tests remain necessary. | High; official language/library docs |
| F02 | https://docs.pytest.org/en/stable/how-to/skipping.html | Unavailable external resources can justify skipped tests. Pytest reports skips and expected failures separately from passes. | High; official framework docs |
| F03 | https://docs.pytest.org/en/stable/how-to/assert.html | A test must make an assertion or otherwise raise on failure; pytest exposes assertion values and expected-exception checks. | High; official framework docs |
| F04 | https://developers.openai.com/api/docs/guides/evaluation-best-practices | Evals need a defined objective, dataset, metrics and comparison; the guide calls for continued evaluation, representative/edge/adversarial cases and expert labelling. Its example thresholds are examples, not universal application gates. | High; official provider methodology |
| F05 | https://developers.openai.com/api/docs/guides/prompt-caching | Current GPT-5.6+ usage separates cache reads and charged writes. Its example with no read still reports 12,000 cache-write tokens. Explicit-only requests without breakpoints have no cache writes; changing input alone does not establish a zero-write baseline. | High for current documented model/API scope; not an observed server result |

No citations from examples have been converted into live recordings. Mutable online docs are dated evidence, not an immutable implementation pin.

## Numeric targets: independently reproduced, narrowly scoped

I executed three local Decimal/integer assertions and saved `research/S11-fixture-arithmetic.json`. Inputs are R08's declared synthetic fixture: 20 calls, 8,192 reusable symbols, 2,048 dynamic symbols, one cold write and 19 complete reusable reads. The checks passed:

- Read 155,648; write 8,192; ordinary 40,960; total 204,800.
- Eligible-prefix ratio 95%; all-input read ratio 76%.
- Illustrative input weights ordinary=1/read=0.1/write=1.25 produce 66,764.8 versus ordinary-only baseline 204,800, a 67.4% reduction.

These reproduce arithmetic, not tokenization, provider caching, latency, answer quality or an implemented harness. R08's >=95% eligible-hit and >=65% illustrative-cost target are defensible **fixture policy choices**. There is no primary source establishing these as universal thresholds. Tests and docs should retain that distinction (F04/F05).

Important clarification for the fixture implementation: encode the baseline write policy explicitly. R08's cost denominator assumes zero baseline writes, whereas a cache miss can still create a charged write (F05). A model of repeatedly written changing prefixes must emit those baseline writes and calculate its own cost instead of reusing 204,800 as ordinary input. Likewise keep 20 total calls/19 warm repeats for this exact numeric case; a separate live protocol with 20 repeats plus one cold call has a different denominator.

## Smallest measurable harness (engineering recommendation)

Keep three evidence tiers rather than implying one suite proves everything:

1. **Pure deterministic contract fixtures:** exact rendered-prefix bytes, safe transformations, usage envelopes, fault injections, cost arithmetic and evaluator checks. Declare source format and synthetic origin. These are immediately runnable without LiteLLM or network access.
2. **Installed-LiteLLM transport integration:** when the real package/version is installed, exercise direct completion/acompletion, actual Router, proxy and wrapper into a local capturing fake upstream. Capture outbound body ordering and parameter forwarding, stream usage and error semantics. Mock the remote transport, not the whole LiteLLM API; where mocks are used, use real specs and avoid creating fictional methods (F01). This proves selected-version wiring, not real-provider caching.
3. **Recorded/live provider acceptance:** real captures with exact provider/model/endpoint/version/provenance and deliberate real calls establish documented mapping and cache behavior. Official examples and hand-authored JSON are never `recorded_provider`. Mark missing access as skipped/unverified with an explicit reason (F02), and list provider coverage independently from the deterministic pass count.

Tiering is consistent with R12's static-versus-runtime boundary, R16's origin/completeness contract and R19's declared snapshot boundary; no new architecture is mandated by this note. Current repository status records LiteLLM absent, network restrictions and no verified official-provider credentials. Therefore tier 2 and tier 3 cannot currently be asserted complete. A shimming class named Router is a fixture implementation, not evidence that actual LiteLLM Router works (F01).

Use a versioned per-run metadata artifact containing commit ID, exact commands, origins, collected/executed/passed/failed/skipped/error counts, usage coverage, fixture schedule, thresholds and prices, separately reported cache and quality deltas, and coverage only where the target already measures it. A missing requested measurement stays null with a reason; zero is a measured value, not a substitute. Those are user-aligned policies already supported by R08/R16/R19/R20. Do not infer quality preservation from stable strings alone or from a mock returning an unchanged canned answer (F04 plus R20).

## Acceptance fault matrix to preserve

This is a proposed test inventory, not tests claimed executed. Names are illustrative and can match repository conventions.

| Injected fault | Required check | Required observable failure |
|---|---|---|
| Timestamp/request ID inside declared prefix | exact-prefix snapshot | mismatch; no automatic baseline update |
| Reordered tool list / JSON source bytes / whitespace | ordered-prefix snapshot at declared boundary | mismatch, even if a canonical diagnostic serializer would hide it |
| Dynamic suffix only changes | bounded-prefix control | prefix remains equal; boundary metadata unchanged |
| Read=false, negative, missing, malformed object | usage-registry contract | invalid/unavailable, never fabricated zero; request continues |
| Explicit read=0 plus stale nonzero alias | authoritative-field case | retain zero and report conflict |
| Streaming repeated cumulative usage | final-snapshot aggregation | final count once; interruption flagged incomplete |
| Wrapper drops cache parameters | real outbound transport capture | setup/forwarding failure with limitation, not cache success |
| Incorrect native/inclusive accounting | golden normalized buckets | exact expected total fails, no double count |
| Cache threshold met but answer/tool outcome degraded | independent behavioral evaluator | quality gate fails; savings cannot offset it |
| Missing evaluator or missing real usage | measurement-validity gate | unverified/inconclusive rather than pass |
| Unknown provider / future payload | registry fallback | request success preserved, cache unavailable recorded |
| Rejected/question-only/stale accepted edit | transformation authorization/precondition | no write; or explicit source-drift refusal |
| Reapply and rollback | idempotence/byte restoration | second apply no diff; rollback exact source bytes |

R16/R19/R20 already cover these fault classes. F03 provides the framework assertion mechanics, not evidence that the listed tests now exist.

## Sweep outcome

**No new cache technique or material correction to the research methodology was discovered.** The challenge confirms R08's arithmetic and R12/R16/R19/R20's evidence boundaries. Two implementation clarifications deserve explicit acceptance checks: baseline cache-write assumptions, and separate actual-LiteLLM/provider integration coverage from deterministic shim coverage. These do not resolve the recorded live-access blocker or justify claiming complete acceptance.

Open work is already represented in the knowledge base: acquire real provider captures when access exists; pin an installed LiteLLM release; run the integration tiers; preserve source-date and provenance fields. Do not close these leads merely because deterministic tests pass. Lead should decide overall exploration saturation from the full wave, not from this one bounded sweep.

## Coordination handoff

Mark S11 in review/done after lead synthesis. Output: `knowledge/notes/S11-fixtures-sweep.md`, arithmetic artifact `research/S11-fixture-arithmetic.json`. Local research execution: three arithmetic assertions passed, provider calls 0. No product tests, source transformations, network provider experiments or compatibility claims were made.
