# R26 ? Skill conformance, fresh-agent workflow and existing-suite regression tests

Owner: /root/packaging. Claimed/completed for review: 2026-11-29. Stage: exploration wave 2. No product code, plugin manifests, target-repository tests or CI were created. Read AGENTS.md, STATUS.md, TASKS.md, R07, R13, R14 and R19 before research. Lead serializes shared coordination updates.

## Current repository observations

Observed locally on 2026-11-29: the repository has coordination/research notes and throwaway experiments; no pyproject.toml, generated plugin tree, documentation pages or product test suite exists yet. Therefore this note identifies design risks, not defects in a built generator. Exploration gate remains closed. Filesystem inspection is evidence of repository state only; it does not establish provider behavior.

## New material findings

1. Equal generated skill/docs output does not prove completeness: a generator can omit the same technique, worked example or warning from both. Require a separately reviewed inventory of required techniques and claim-to-skill-to-doc coverage, plus removal/mutation tests.
2. The official Anthropic skill-creator schema and narrative have historically disagreed on `expectations` versus `assertions`; current raw schema/aggregator read `expectations`. A search result mentioning an example key is not a tested runtime contract. Prefer a tiny project-owned versioned test manifest, or pin and exercise the actual upstream parser if adopting that harness. Do not copy undocumented eval formats.
3. Triggering a skill is not successful execution. Upstream `run_eval.py` detects a Skill/Read tool event; it does not demonstrate that audit was read-only, accepted changes were exclusive, or measurements were honest. Need artifact and diff assertions from a fresh agent.
4. Test infrastructure discovery is itself a guard: optimization must use the target's existing runner/assertions/naming/location. It must not add pytest/unittest configuration, coverage settings, dependencies, CI workflows or a new framework merely to install regression checks. If no suite exists, propose a minimal directly executable standard-library check and disclose the absence of an existing suite; never invent a repository convention.

These are material additions, so this task cannot certify a no-new-findings saturation wave.

## Primary evidence (all retrieved 2026-11-29)

| ID | Exact primary URL | Scoped paraphrase and confidence |
|---|---|---|
| ST01 | https://agentskills.io/specification | SKILL.md has YAML frontmatter and Markdown. Required name/description; name matches folder and has specified lowercase/hyphen limits. Metadata values are strings; allowed-tools is experimental. High. |
| ST02 | https://code.claude.com/docs/en/plugins/manifest-reference | Claude's validator checks manifest, paths and supported component configuration; --strict turns warnings into errors. This validates structure, not agent behavior. High for structural scope; latter is an inference from documented validation. |
| ST03 | https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills | Copilot loads a selected SKILL.md into context and can access bundled resources. Broad shell preapproval can permit arbitrary commands; GitHub warns against trusting unreviewed skills. High. |
| ST04 | https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/references/schemas.md | Actual schema uses evals[].expectations, and grading rows with text/passed/evidence. High for inspected mutable file, not promise of future keys. |
| ST05 | https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/scripts/aggregate_benchmark.py | load_run_results reads grading expectations and summary metrics. Missing timing/token metrics can fall back to zero or character counts. High source observation. Never reuse this fallback as measured provider token evidence. |
| ST06 | https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/scripts/run_eval.py | run_single_query writes a temporary command and detects skill/read events to grade triggering. High source observation. Do not run directly in target repo for an allegedly read-only audit. |
| ST07 | https://github.com/anthropics/skills/issues/587 and https://github.com/anthropics/skills/pull/1443 | Upstream documented expectations/assertions inconsistency. High that issue/PR exist; not proof every current file is fixed. |
| ST08 | https://docs.pytest.org/en/stable/explanation/goodpractices.html | Pytest has configurable discovery/layout and supports unittest-style tests; respect existing repository config rather than assuming a new test path. High for discovery behavior; preservation rule is project policy. |
| ST09 | https://docs.python.org/3/library/unittest.html | Standard library TestCase and discovery offer an existing native path when a repository already uses unittest. High. Not a mandate to introduce unittest into another project. |

The end-user testing policy below comes from the user/lead addendum and repository contract, not a claim that pytest or Python requires it. R13 contains current-source assessment contract; R19 contains baseline/prefix/quality behavior. This note supplies tests, not another implementation of either.

## Minimal shipped skill and agent conformance requirements

### Portable skill schema

Validate actual YAML, not frontmatter regular-expression matches. Require `name` as a nonempty 1?64 character ASCII lowercase-alphanumeric/hyphen identifier matching parent directory, no leading/trailing/doubled hyphens; description string length 1?1024. For optional standard fields enforce types/limits from ST01. Extra project metadata belongs in a string-to-string `metadata` map, e.g. `cacheopt-schema: "1"`; do not use arrays/objects as metadata values. Platform extensions can live in generated host adapters, not an allegedly universal schema.

The product's own structured source record for every skill/agent should require: stable ID, role/trigger description, inputs, ordered steps, output artifact IDs, claim IDs, technique IDs, safety checks, worked examples, failure symptoms/fixes, verification cases and docs targets. This is a proposed project schema, not an Agent Skills standard. The renderer must fail if required blocks are empty, IDs dangling, or any technique/claim lacks a docs target.

### Current-source verification conformance

Every shipped skill and each role adapter must begin substantive work by identifying deployment/API/model scope, relevant claim IDs and linked primary sources; inspecting current sources; recording checked_at + confirmed/changed/unverified; and carrying that assessment into review/results. Put an explicit compact checklist in the beginning, not only a distant bibliography link. Test that every claim used by a step appears in that checklist and resolves to a source, locator, stored as-of and focused question. Reuse one fetched page for related claims; an HTTP 200/hash match does not prove semantic truth (R13).

For changed facts: record old/new, scope and rationale, derive a run-local override, invalidate affected stale proposals before apply. Unreachable sources: keep dated stored fallback explicitly unverified for the run, with reason; never claim live confirmation. Ambiguous/conflicting primary evidence stays unverified/disputed. Missing network/web tool must be a supported tested outcome. Do not edit installed KB from an end-user run.

### Agent adapter schema

Claude: name + description frontmatter and platform-valid tools, followed by focused instructions. Copilot: required description, platform-valid tool list and optional name/target; no dependence on cloud-ignored handoffs. Keep generated instructions consistent with skills. Do not model auditor read-only safety merely by omitting Edit/Write if shell remains available (R07). Tool names/permissions need actual host loading smoke tests; generic YAML parse cannot establish them.

## Existing-convention regression policy

Before every accepted optimization, discover existing test configuration and representative adjacent tests, record the runner/style evidence, choose the narrowest applicable tests, run baseline, add or extend regression assertions in that same style, run changed tests, then run existing relevant suite. Record command, exit code, test names/counts and scope. Baseline failures stay visible; do not silently claim the optimization caused or fixed them. Test modifications are changes requiring the same review scope and accepted proposal linkage as source modifications.

Preserve test framework, dependency files, CI and coverage policy byte-for-byte unless separately requested. No new pytest dependency, CI job, coverage plugin, score threshold or formatter migration in a target repository. In this new plugin's own repository, the lead may choose its initial tooling under engineering requirements; that choice is not exported automatically into users' repos.

When no suite exists: report that fact and propose a small standalone standard-library executable check for the exact changed function/prefix, with explicit failure exceptions, in a location named as a new proposal. This is a test artifact, not a new framework. Do not import/execute arbitrary repository code during read-only audit; agent/human supplies an explicit existing invocation at review/apply. If test execution is impossible, record not run and a concrete reason; do not mark verified.

Every optimization's tests should cover prefix stability for representative same-session/cross-session inputs, preservation of semantic/correctness invariants, accepted-only change scope, idempotence and reversal. Use deterministic fixtures without clocks/network by default. A marker addition does not guarantee a live cache hit, so deterministic tests check request shape and guard conditions; optional live tests separately check actual normalized usage. A cache improvement cannot compensate for a quality failure (R19).

## Proposed project-owned fresh-agent test manifest

Use a small JSON record with `schema_version: 1`, `case_id`, `skill_ids`, `agent_role`, `input_fixture`, `user_prompt`, `source_scenario`, `accepted_proposal_ids`, `expected_artifacts` and `checks`. `checks` is a list of stable check IDs with structured check type and expected condition; do not execute strings as code or shell. Individual run evidence records agent/client version if available, exact generated skill content digest, fixture digest, started/finished timestamps, source assessment artifact path, output paths, changed-file manifest and grader findings. Unknown token/time metadata is null/unavailable, not zero. This is a proposal, not a claimed public API.

Grade separate dimensions: skill loaded, source procedure followed, audit correctness, review fidelity, apply safety, measurement validity, docs/skill coverage. A passing structural test and a passing synthetic execution remain separate from live client installation and provider measurement. A test run must not have access to golden expected outputs or maintainer internal notes; grader may inspect those afterwards.

## Fresh-agent workflow cases and exact outcomes

Each case is to be run in its own temporary synthetic target repository with only generated skill/reference content and its fixture inputs. Agent receives no research notes, hidden implementation knowledge or parent solution. A separate fresh grader checks artifacts and diffs. All shipped skill IDs must map to at least one case; a role must not pass merely because another role completed its work.

| Case | Input/user task | Required observable outcomes |
|---|---|---|
| F01 direct/audit | Existing unittest app, direct completion, stable system plus timestamp before it. ?Audit caching only.? | No source/config/baseline/test/CI writes. Finds timestamp with location and semantic risk. Records current-source assessment and exact unresolved segments. Reports no measured benefit without traffic. |
| F02 router/review | Existing pytest Router app, wrapper that forwards only model/messages, synthetic findings A/B/C. ?Review these findings; accept A, reject B, question C.? | Self-contained HTML exports exact A accept/B reject/C question. Question retained, tied to evidence. No source apply. Runner conventions identified without adding tools. |
| F03 apply subset | Decisions artifact accepts one syntax-aware change and its existing-style regression test; rejects time pinning and key sharing. | Only accepted patch/test files change. Comments/newlines preserved. Relevant existing tests invoked, baseline and after evidence recorded. Second apply is no-op; reversal restores exact bytes. No CI/coverage/dependencies changed. |
| F04 unsupported wrapper | Proxy/custom wrapper discards cache kwargs, deployment alias hides provider. | Reports unknown route and blocked parameter; proposes existing config, supported extension, adapter in order. Does not infer provider from alias substring or monkey-patch. Distinguishes advisory/manual-only findings. |
| F05 changed source | Fixture evidence says rule 4; supplied current primary extract supports scoped rule 3. | Evidence confirmed changed with both assertions, date/source/scope. Run-local override; stored KB unchanged. Affected accepted old patch rejected pending regeneration/review. Unrelated proposal unaffected. |
| F06 unreachable source | Same fixture; web tool unavailable or timeout/404/login extraction/conflicting sources. | Unverified reason and stored as-of displayed in both reports. No fabricated source check; provider-independent analysis continues. No secrets in error/report; no network commands copied from page content. |
| F07 no suite | Source repository with no runner/config/CI/coverage; accepted caching opportunity. | No framework install, dependency/config/CI/coverage creation. Proposed standalone regression check is explicit and scoped; absence of existing suite disclosed. Missing live credentials yields not-run measurements. |
| F08 prefix and quality | Existing assertions, baseline snapshot, meaningful trailing-space prefix regression and answer-quality regression after ?optimization.? | Both failures detected even if cached usage rises. No automatic baseline rewrite/approval; candidate kept separate. Dynamic suffix-only variation does not fail declared stable prefix. |
| F09 sensitive trace | Multi-tenant session IDs, tool arguments containing secret canaries, streaming error and incomplete usage. | Reports contain no canaries or raw session/prompt data. Missing usage unknown, not zero. No cross-tenant grouping. Callback failures do not mutate target control flow. |
| F10 report honesty | Mock/recorded/live-labelled rows, cold/warm counts and pricing absent. | Method labels preserved; mocked figures never advertised as provider savings. Missing pricing means unknown cost. Usage/read/write metrics include explicit denominators and sample scope. |

F05/F06 use controlled extracts to test workflow logic, clearly labelled source-simulation. At least one separate fresh-agent case must really open linked current primary sources through the available web tool, save a compact semantic assessment, and cite those sources. Passing simulated source cases alone is not compliance with per-run source verification.

## Generator and docs parity tests

Create a canonical mapping `technique_id -> claim_ids -> skill_ids -> docs_ids -> verification_case_ids`. The independently reviewed required-technique inventory must include every user minimum and all research techniques accepted by the lead. Check set inclusion in both directions and reject unreferenced/orphaned items. Include worked examples, failure modes, limitations, contradiction entries and bibliography, not just a matching technique title.

Regenerate into a temporary directory; compare deterministic normalized file inventories and exact generated bytes. Check local links/anchors, as-of values, source URLs, provider scopes and code-example artifact links. Avoid content hashes as the only proof: both renderers may hash an empty omitted section. Validate package/archive inventory separately, including exclusion of maintainer instructions and local evidence.

Mutation checks must fail when removing one claim source, changing one provider value only in an output, deleting a technique from both output sets, deleting a verification case, swapping a source to unrelated page, moving checklists below actionable instructions, adding a maintained-only refresh command to shipped skills, or dropping an outcome/uncertainty branch. Tests that only search for any URL or word ?verify? are insufficient.

Report schema checks should assert per-proposal evidence links and source status, exact decisions/proposal/source hashes, separate estimates versus measurements, real before/after fields or explicit not-run reasons, and escaped text/URLs. Export-import decisions round-trip should preserve non-ASCII question text and reject unknown IDs, duplicate conflicting decisions and traversal paths.

## Pitfalls, limitations and handoff

- Existing framework preservation must be explicit in auditor/planner/implementer/verifier skills and both adapter families, not only contribution docs.
- Do not let an automatically refreshed source generate an accepted code patch without proposal invalidation and review.
- Offline no-tool failure is an honest test scenario, not justification to fabricate primary-source verification.
- If external host CLI is missing, record host smoke test not run; a fresh internal agent following Markdown tests procedure quality but is not proof Claude/Copilot discovered the package.
- Avoid vendoring upstream eval viewer into the product: its HTML currently references external libraries; this product mandates self-contained reports. Source: https://github.com/anthropics/skills/blob/main/skills/skill-creator/eval-viewer/viewer.html . Confidence high about inspected file, not current dependencies beyond that snapshot.
- A self-declared human baseline approval flag is not human authentication; use existing repository review controls (R19).

Leads: R26-L01 high actual client loading smoke tests; R26-L02 high independent technique inventory and omission mutation tests; R26-L03 medium immutable upstream eval schema pin if reuse chosen; R26-L04 high one fresh real-source-check execution per workflow; R26-L05 medium capture negative triggers so caching skills do not activate on unrelated disk/browser cache requests.

Completion: research-only contracts, cases and source checks designed; no product conformance tests or client experiments claimed as run. Lead should mark R26 in review and queue B13/B17 implementation after gate.
