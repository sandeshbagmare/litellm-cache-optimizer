# Skills and plugins ecosystem: prompt-cache relevance and safe adoption

Inspected **2026-11-30 (Asia/Kolkata)**. Repository baseline: `fd00a1d0500556b4c7492574ac27f737997f2d76`; concurrent worktree changes outside this note were present and were not treated as published baseline. Scope: this repository's generated plugin, generator, conformance tests, recorded host review, and earlier local ecosystem surveys. Four primary format/host references were reopened below. This is a bounded inventory, not an exhaustive public marketplace census. No skill was installed, no third-party script was executed, no host model was invoked, and no provider request was made for DD20.

**Finding:** keep the existing shared-skill, dual-manifest package. Its strongest reusable feature is the evidence/review/test workflow around caching. Skill installation itself does not enable a provider cache. Before expanding the ecosystem integration, resolve the auditor tool/procedure handoff, add explicit host execution evidence, and pin any external skill source considered for reuse. Those are proposals; this note changes no product behavior.

## Evidence register and confidence

Local links identify the actual files inspected. Repository source URLs below are pinned to the baseline commit; they are source locators, not a claim that their public HTTP availability was checked during DD20. Current format references are mutable unless their URL explicitly includes a schema version.

| ID | Source and locator | Date / revision | Confidence and boundary |
| --- | --- | --- | --- |
| L1 | [Generator](../../maintainer/generate.py), `PROCEDURES`, `_body`, `generated_files`, `validate_generated`; [pinned source](https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/fd00a1d0500556b4c7492574ac27f737997f2d76/maintainer/generate.py) | Local inspection 2026-11-30; baseline above | High for generated layout and validation code. Not evidence of provider reuse or a host following instructions. |
| L2 | [Plugin guide](../../plugin/README.md), [portable manifest](../../plugin/plugin.json), [Claude manifest](../../plugin/.claude-plugin/plugin.json), [marketplace catalog](../../.claude-plugin/marketplace.json), [conformance map](../../plugin/conformance.json), [case manifest](../../plugin/verification-cases.json) | Local inspection 2026-11-30; package version `0.1.0`, stored knowledge as-of 2026-11-29 | High for files and declared coverage. A case definition is not a run receipt. |
| L3 | [Generated-content tests](../../tests/test_generated.py), independent `REQUIRED` inventory and mutation/adapter/host-guide tests; [pinned source](https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/fd00a1d0500556b4c7492574ac27f737997f2d76/tests/test_generated.py) | Local inspection 2026-11-30; baseline above | High for inspected assertions. Tests of content and file structure do not certify installed-host behavior. |
| L4 | [Host and fresh-workflow review](../../coordination/reports/REVIEW-HOST-DOCS.md), Installed tools, Actual host validation and discovery, Fresh generated-instructions workflow, Residual limits | Recorded review 2026-11-29; reread 2026-11-30 | High that the report records the scoped commands, versions and outcomes; these experiments were not rerun for DD20. External fixture files and raw host transcripts were not independently revalidated here. |
| L5 | [R07 packaging survey](../notes/R07-packaging.md), Actual skill-file survey and Contradictions; [R26 conformance research](../notes/R26-skills-tests.md); [F06 packaging sweep](../notes/F06-packaging.md) | Surveys 2026-11-29; reread 2026-11-30. R07 last-change commit `42e583cde069b73a779601fa8fa87fd0bf348550` | High for what the local notes record; inherited, unpinned evidence for external skill contents. Their exploration-era statements that no product exists are historical, not the present repository state. |
| P1 | [Agent Skills specification](https://agentskills.io/specification), Directory structure, Frontmatter, File references | Reopened 2026-11-30; published documentation, no analyzed Git SHA | High for format: `SKILL.md`, required name/description, optional bundled resources, string-valued metadata. No host execution or cache guarantee. |
| P2 | [Agent Plugins 1.0 schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json), required/properties/additionalProperties | Reopened 2026-11-30; schema version `1.0.0`, no analyzed Git SHA | High for this version: required `$schema`/name and closed top-level fields. Not an assertion that it is the newest or universally supported version. |
| P3 | [Claude manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference), Manifest file, Validate the manifest | Reopened 2026-11-30; mutable documentation, no analyzed Git SHA | High for documented manifest location, optional manifest and strict validation. Host-version execution remains a separate check. |
| P4 | [Copilot CLI plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference), CLI commands, install specifications | Reopened 2026-11-30; mutable documentation, no analyzed Git SHA | High for documented local/subdirectory plugin sources and install/list commands. Does not establish VS Code/cloud behavior or execution of this plugin. |

The fresh format checks support retaining the current minimal manifests. They do not upgrade every assertion in an older survey. A later attempt to reopen the OpenAI and Anthropic caching guides failed with a tool concurrency/rate-limit response; DD20 therefore makes no new live confirmation of those provider rules. Any caching mechanism cited below remains the dated local knowledge claim and requires its normal run-specific verification.

## What ships in this repository

The generated distribution has **10 skills, 8 role adapters, 58 claim entries, 28 technique entries and 14 case definitions**, counted from L2. All case definitions intentionally have `outcome: not_run` and describe controlled fixtures; separately recorded runs in L4 must be cited as runs, rather than turning this reusable manifest into an execution ledger. These are declared inventory counts, not measures of effectiveness. [L1–L3]

| Shared skill | Prompt-cache workflow boundary | Declared principal outputs |
| --- | --- | --- |
| [`cacheopt-audit`](../../plugin/skills/cacheopt-audit/SKILL.md) | Inspect ordering, volatility, routes and unresolved prompt segments without changing target files | `audit.json`, `verification.json`, `test-conventions.json` |
| [`cacheopt-review`](../../plugin/skills/cacheopt-review/SKILL.md) | Review evidence and preserve accept/reject/question decisions | `review.html`, `decisions.json`, `verification.json` |
| [`cacheopt-apply`](../../plugin/skills/cacheopt-apply/SKILL.md) | Apply accepted supported changes with journals and regression evidence | `results.json`, `results.html`, change journal, `test-results.json` |
| [`cacheopt-optimize`](../../plugin/skills/cacheopt-optimize/SKILL.md) | Coordinate the audit/review/apply sequence | Audit, review, decisions, results and source assessment artifacts |
| [`cacheopt-provider-caching`](../../plugin/skills/cacheopt-provider-caching/SKILL.md) | Check native provider controls against the actual route/API/model | `routes.json`, `provider-plan.json`, payload-test evidence |
| [`cacheopt-wrappers`](../../plugin/skills/cacheopt-wrappers/SKILL.md) | Trace passthrough and hidden provider/attempt boundaries | Routes, passthrough tests, `attempt-coverage.json` |
| [`cacheopt-observe`](../../plugin/skills/cacheopt-observe/SKILL.md) | Plan callback/relay observations with declared coverage limits | Usage store, dashboard, metrics, `observation-coverage.json` |
| [`cacheopt-regression`](../../plugin/skills/cacheopt-regression/SKILL.md) | Compare exact declared prefixes and controlled baseline changes | Candidate/baseline snapshots, `prefix-check.json`, test results |
| [`cacheopt-quality`](../../plugin/skills/cacheopt-quality/SKILL.md) | Keep application-quality evidence independent of caching metrics | Quality cases/results and paired-quality evidence |
| [`cacheopt-measure`](../../plugin/skills/cacheopt-measure/SKILL.md) | Plan paired trials with explicit evidence kind and missing values | Measurement plan, numeric observations and results |

`plugin/plugin.json` selects Agent Plugins 1.0. `plugin/.claude-plugin/plugin.json` supplies Claude metadata. The root `.claude-plugin/marketplace.json` points to `./plugin`; it is a catalog, distinct from the plugin's own manifest. Four Claude roles live in `plugin/agents/`; four Copilot roles live in `plugin/com.github.copilot/agents/`. Auditor, planner, implementer and verifier reuse the audit, review, apply and regression procedures respectively. There is no separate copied transformation engine in these Markdown files: the procedures invoke or describe the CLI. [L1–L2; P2–P4]

The generator combines structured `Procedure` definitions with `knowledge/claims.json`, emits both instruction and docs outputs, copies the registry into runtime/package references, and rejects missing required claim/technique coverage. Detailed claims, bibliography, techniques and source-assessment examples are bundled under `plugin/references/`; users need the entire subtree. The tests also maintain an independent technique set and intentionally remove sources, claims, cases, instructions or links. This is stronger than comparing two outputs from the same potentially incomplete renderer, although the inventories still require human review when the accepted technique set changes. [L1–L3]

## What the ecosystem contributes to caching

An interoperable skill file packages a repeatable procedure and its references; it is not a provider-side cache handle, cache key, TTL setting or request checkpoint. In this project, cache behavior comes from traced application/provider request paths and accepted CLI-supported changes, while skills help the agent discover, review, verify and measure those changes. This distinction follows from the inspected package and the limited scope of the format specifications, not a claim that every host renders skills identically. [L1–L2; P1–P4]

The useful caching hypothesis is **stable, versioned instruction material plus bounded task-specific discovery**. The local registry's `OPENAI_PREFIX`, `ANTHROPIC_ORDER`, `APPEND_ONLY_CONTEXT` and `TOOL_STABILITY` claims explain why changes to earlier instructions, tools or history can matter at their specific request boundaries. Applied to skills, this suggests recording the selected skill/adapter digest, reference versions, actual insertion point and permitted tools when diagnosing a regression. It does **not** establish a hit rate: a host may load instructions at different times, add its own context, or serialize tools differently. DD20 did not capture any host's outgoing request. [Dated claims in the local registry; source URLs and limitations are in L2's bundled claims]

The present files embed substantial claim checklists in each skill, with additional full reference files. Observed skill file sizes range from 13,790 to 26,656 bytes. These are file bytes, not tokenizer measurements or billable prompt sizes. Consolidating duplicated prose might reduce loaded context, but could also hide the required first-step evidence contract or change host loading behavior. Keep such a change as a measured proposal; do not advertise savings or remove required source checks on the strength of file sizes. [L1–L2; local filesystem inspection 2026-11-30]

## Actual external skill survey retained as leads

R07 records direct inspection on 2026-11-29 of the following 13 files under [`OnlyTerp/prompt-cache-skills`, `skills/` on mutable `main`](https://github.com/OnlyTerp/prompt-cache-skills/tree/main/skills). DD20 found no local clone or individual source files for this corpus in the target repository, and R07 records no upstream commit, file digests or license for it. The table is an inventory of **the local survey's claims**, not a new inspection of those current upstream files. No third-party code or wording is adopted. [L5, R07 lines 151–173]

| Skill IDs recorded by R07 | Useful hypothesis | Required adoption boundary |
| --- | --- | --- |
| `cline-openai-cache-key` | Stable task identity and wire verification | Verify the API's actual key semantics; reject a key as a guarantee of routing or reuse. |
| `cline-pin-timestamp` | Earlier changing time can affect a prefix | Pinning time changes semantics; require explicit review and a behavior test. |
| `cline-fix-volatile-msg`, `roo-fix-volatile-msg`, `continue-fix-volatile-msg` | Multi-turn read/write ladders need trace-level analysis | R07 records retracted marker-removal advice; do not treat a changing newest checkpoint as automatically wrong. |
| `roo-bedrock-custom-arn` | Capability declarations may omit required payload fields | Trace the provider/model and request fields; ARN spelling is insufficient. |
| `continue-enable-defaults` | Defaults affect whether a feature is used | R07 records a no-op example; resolve effective configuration before proposing a patch. |
| `continue-gemini-explicit` | Explicit cache objects require lifecycle handling | Verify token eligibility, expiry and current tariffs; reject universal economics and character-count gating. |
| `opencode-detect-openai-compat` | Adapter protocol can conceal the actual provider | Trace the actual endpoint and model metadata. |
| `opencode-bedrock-doc-blocks` | Attachment cache-point placement deserves inspection | Verify the model/API's cacheable block types before blanket exclusion. |
| `opencode-mistral-cache-key` | Missing keys are a diagnostic lead | Do not adopt the recorded universal assertion that no key means no hits. |
| `aider-1h-ttl`, `aider-cache-default-on` | Compare retention/keepalive and explicit user defaults | Recompute economics from reuse and current price; preserve review of paid/cache/privacy policy. |

R07 also records official Anthropic `plugin-dev` structure/skill-development examples and its create-plugin command, the Doubleword vendor skill, GitHub's Python MCP generator and Copilot starter. R26 records Anthropic skill-creator schema/runner examples. Their value is methodological: linked procedures/resources, deterministic validators, source-first checks and artifact grading. Their provider assertions, dependency examples and evaluation schemas are not a compatibility contract. The local notes record manifest-required versus manifest-optional disagreement, raw/rendered version disagreement, and an `expectations`/`assertions` evaluator mismatch. Pin the actual parser and exercise it if adopting a harness; copying a mutable example is insufficient. No upstream licenses or immutable revisions were added for these sources in DD20. [L5; P3 currently documents an optional Claude manifest]

This corpus review supports a hypothesis checklist, not a recommendation to install every discovered skill. Before copying any external implementation or prose, record an immutable upstream revision, license, exact file digest and reviewed dependencies; then reconcile each relevant claim with the specific agent/provider source. A missing license or source revision remains an explicit reuse blocker. [Project adoption policy inferred from L5 and the repository evidence contract]

## Validation and concrete gaps

The recorded acceptance evidence must remain separated by what it actually establishes. [L4]

| Evidence layer | Recorded result | What remains unproved |
| --- | --- | --- |
| Generated structure/content | Independent inventory and omission/drift/link tests exist in L3 | Correctness of every external assertion, actual host instruction loading |
| Claude host validator | Review records Claude Code `2.1.332`; final strict plugin and root marketplace validation exit 0 | Interactive skill execution, collision precedence, remote install |
| Copilot discovery | Review records CLI `1.0.114`; transient plugin list and ten exact skill paths discovered with exit 0 | Role execution, VS Code/cloud behavior, isolated identity in a deliberate collision |
| Fresh internal workflow | One audit followed a generated snapshot; final evidence check recorded three confirmed documentary claims, and independent target hashes stayed unchanged | Other nine skills/eight role adapters, all negative branches, host model execution |
| Provider caching/quality | No live provider experiment in that review or DD20 | Cache reads/writes, hit rate, monetary savings, inference latency and answer-quality equivalence |

**DD20-G1 — auditor procedure/tool mismatch (high confidence source observation, runtime impact unverified).** The Claude [auditor header](../../plugin/agents/cacheopt-auditor.md) allows `Read, Grep, Glob, WebFetch, WebSearch`; the Copilot [auditor header](../../plugin/com.github.copilot/agents/cacheopt-auditor.agent.md) allows `read`, `search`, `web`. In both files, procedure step 2 requires running `cacheopt audit`. The generator at lines 1098–1103 chooses those restrictions deliberately, but no explicit execution handoff is encoded in that step. Under a host that enforces those tool sets and has no separate delegated executor, the role cannot complete the command itself. L4 does not test role execution. This is a source-level capability mismatch, not an observed host failure. Prefer an explicit handoff to an authorized runner or a narrowly enforced CLI facility; do not silently broaden shell privileges merely to satisfy the prose. [L1–L2]

**DD20-G2 — host identity and behavioral coverage are incomplete (high confidence about recorded scope).** The existing strict/discovery checks are useful but do not cover all ten entry points, deliberate same-name collisions, role execution or current Codex loading. A successful internal audit is one useful workflow sample, not equivalent to a paid Claude/Copilot invocation. Keep the manifest's `not_run` fixture declarations and add separate dated run receipts where execution is performed. [L2–L4]

**DD20-G3 — external skill provenance is too weak for direct reuse (high confidence about the local evidence gap).** The thirteen targeted entries and official/vendor examples are mutable survey leads without local pinned source/license evidence. Retraction history makes automatic installation or blanket patch adoption particularly unsuitable. This is a documentation/provenance gap, not proof that any current upstream file is defective. [L5]

## Small safe-adoption proposal

This proposal is intentionally limited to the existing package and requires a separately accepted implementation task.

1. **Make one auditor handoff executable and reviewable.** Keep the read-only intent. Specify who can run the documented CLI, which target/output paths are permitted, and what artifacts return to the auditor. Add one disposable fixture for each declared host role, with actual tool declarations, client version, loaded content identity, command exit, output artifact check and before/after target manifest. A missing execution capability must produce an explicit blocked/not-run result. Pass means the intended artifacts exist and the target is unchanged; it does not mean a provider cache improved. Covers G1 and one portion of G2.
2. **Version one external hypothesis before reuse.** Start with the rolling read/write-checkpoint retraction because it challenges a tempting but unsafe volatility heuristic. Pin its source/license, inspect the agent's current implementation, and add an offline request-shape fixture with independent correctness expectations. Keep rejected/no-op transformations and unavailable runtime values visible. Use the target's existing test conventions and accepted-only review path. No automatic external skill installation or source-code patch is proposed. Covers G3.
3. **Measure instruction stability before reducing context.** Record generated skill/adapter/reference digests and host insertion behavior for a small same-task two-turn fixture. Include a negative trigger such as browser/disk cache cleanup, a changed/unreachable-source branch, and a deliberate same-name collision. Compare outgoing request shape only when a legitimate capture boundary exists; redact prompt content and keep usage/cost/latency fields unknown until actually observed. Consider shared-reference consolidation only after the required source checklist remains discoverable and the fixture passes. Extends G2 without claiming a cache win.

Reuse the existing generator, conformance map, source-assessment schema and test runner. Do not add a second knowledge base, broad skill installer, new evaluation dependency, new MCP service, global agent configuration change or provider-default change to implement this small proposal. Maintainer refresh orchestration remains outside the distributed runtime subtree. These are project scope decisions, not requirements imposed by Agent Skills or Agent Plugins. [L1–L5]

## Limits and handoff

The available evidence supports retaining the current package layout and improving its execution/provenance checks. It does not support ecosystem saturation, current marketplace ranking, universal host compatibility, security isolation from Markdown tool labels, or measured provider savings. Fresh standards retrieval did not expose origin-freshness headers. The OnlyTerp and other upstream skill contents were not refreshed or licensed in DD20. No upstream tests, host model runs or provider experiments were performed.

DD20 owns only this note. Generated pages, plugin manifests, skill instructions, source code, tests, coordination files and release metadata were not edited by its author. This inventory is not a completion receipt for its proposals.

### Lead publication follow-up

The lead accepted the narrow G1 documentation repair: the canonical auditor
procedure now hands the exact CLI command and scoped paths to an authorized
runner when its role lacks execution tools, and reports `not_run` until real
artifacts return. No shell privilege was added to either auditor header. The
regression procedure also documents the tested caller-segmented prefix analyzer.
These edits do not close G2's host-execution and collision coverage gaps or G3's
external-provenance gap. The source inventory above records the pre-repair
snapshot; actual host role execution remains unmeasured.
