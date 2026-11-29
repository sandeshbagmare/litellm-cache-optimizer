# R14 ? Maintainer refresh and staleness automation

Owner: /root/maintainer. Task claimed: 2026-11-29. Status: completed research, ready for lead review. Retrieval date for all sources below: 2026-11-29. No product code or manifest was written. The lead owns TASKS/LOG/LEADS edits and commits.

## Findings with evidence

| ID | Verified finding | Evidence | Confidence and implementation implication |
|---|---|---|---|
| M01 | GitHub schedule uses POSIX cron; default time zone is UTC. Scheduled workflows run on the default branch and may be delayed or dropped under load. Public repositories can have schedules disabled after 60 days without activity. | [S1], schedule section, paraphrase. | High. Monthly cron `17 6 1 * *` is a proposed project choice, not a provider fact. Add `workflow_dispatch` and document manual rerun. Never imply an exact monthly SLA. |
| M02 | `GITHUB_TOKEN` is usable for API requests; job `permissions` can grant `contents: read` and `issues: write`. GitHub recommends least privilege. | [S2], minimum-permission guidance and issue creation example; [S3], permissions table. | High. Fetch source content without credentials; expose token only to the issue-publishing step. No repository-content write permission needed for staleness alerts. |
| M03 | Create-issue REST endpoint requires Issues write permission and returns 201 on creation; disabled issues can return 410. Issue endpoints can include pull requests. | [S4], create/list issue sections, paraphrase. | High. Validate API response, report publish failure, and deduplicate an existing bot-owned staleness issue. Do not report an issue as opened on a failed call. |
| M04 | Conditional authenticated GitHub GETs can use ETag/Last-Modified, returning 304 for unchanged representations; correctly authorized 304s do not count against primary API rate limit. | [S5], conditional requests section. | High. Store validators and request provenance for GitHub discovery feeds. A 304 is not semantic re-verification of a caching claim. |
| M05 | GitHub releases API lists releases, not every plain Git tag; public published releases are readable without authentication. | [S6], list releases. | High. Refresh checks both release notes and source/issue history, rather than assuming release feed exhaustiveness. |
| M06 | GitHub current secure-use guidance recommends workflow dependency lockfiles where adopted, with full-length commit SHA references as fallback; untrusted inline expressions and privileged untrusted checkout are risks. | [S7]. [S8] details lockfile coverage and exclusions. | High. Small staleness workflow uses reviewed default-branch scripts and pinned official actions (or verified lockfile if supported). No `pull_request_target`. Treat fetched pages as inert data. |
| M07 | Explicit src package discovery and package-data/exclusion settings determine Python artifact contents. | [S9], examples and wheel inclusion formula. | High. Put maintainer tooling outside `src/`; verify actual wheel/sdist inventories, not just config. |

### Evidence scope

These are tooling facts, not claims about provider caching. The complete monthly research procedure is a project requirement/design choice below. HTTP snapshot and secure-source-fetching details are separately investigated in R14a. No website was fetched by shell experiments: outbound network in this environment was unavailable. Web research supports the documentation claims, but no GitHub Actions deployment was run by this agent.

## Proposed maintainer-only workflow (not an installed plugin feature)

**Layout proposal, subject to exploration gate:**

- `maintainer/REFRESH.md`: owner's exact run procedure, success conditions, pool rules, outputs and troubleshooting.
- `maintainer/refresh.py`: one repository-only command to create a dated refresh run, scan source/feed changes, and produce the claim work queue and report skeleton; full verification is agent-orchestrated.
- `maintainer/refresh/SKILL.md`: owner's orchestration skill, outside the end-user skill discovery trees.
- `maintainer/sources.json`: explicit source manifest with canonical HTTPS URL, provider/topic, linked claim IDs, expected checks, optional feed URL, prior snapshot digest, retrieval timestamp, parser version and redirect provenance. Claim content itself stays in the shared knowledge base.
- `maintainer/reports/YYYY-MM-DD-refresh.md` and `.json`: committed reports; individual research notes remain in `knowledge/notes/`.
- `maintainer/state.json`: `last_successful_refresh`, previous run ID and result; one generated banner datum feeds README and docs.
- `.github/workflows/monthly-staleness.yml`: UTC monthly schedule plus manual dispatch; runs a source-change detector and opens/updates one actionable issue. It never silently rewrites provider rules.
- A dedicated plugin distribution subtree/whitelist archive should omit all `maintainer/` content. Python artifact exclusion alone is insufficient to prove agent-plugin exclusion. A full source clone necessarily includes repository owner tooling; describe installation artifacts precisely.

**Single owner invocation proposal:** `python maintainer/refresh.py begin --slots 12` creates/resumes the full research queue and opens the orchestrator brief. The script must not pretend that twelve ordinary HTTP workers are twelve research sub-agents. An agent with delegation support runs the owner skill, keeps at least twelve actual research agents active while independent work remains, reads each returned note, replenishes freed slots and records active IDs. If delegation is unavailable, produce an explicitly incomplete refresh report and leave the successful-refresh date unchanged. The existing platform describes 101 available slots in this session; do not hardcode that session capacity for future refresh environments.

### Full refresh procedure and stop condition

1. Read root AGENTS.md and all live coordination files, preserve outstanding work, then append a new dated refresh stage/queue without discarding historical research. Claim before work; lead serializes shared files.
2. Fetch every claim's primary sources and source/feed manifest. Every claim gets a task or documented batch linkage, even if its source digest did not change. A changed digest is a lead, not proof the claim changed. A matching digest is not proof the original interpretation was correct.
3. Start at least twelve narrow research agents covering: Anthropic, OpenAI, Google/Vertex, AWS, Azure, other provider discovery, LiteLLM source/releases, LiteLLM open/recently closed cache issues, coding-agent source, papers, practitioner/source leads, and adversarial independent verification. Refill until the queue is exhausted. Separate independent verification is mandatory for high-impact cache semantics and key/routing changes.
4. Each note records claim IDs, old/new assertion, exact URL, retrieval date, source excerpt/paraphrase, model/version/deployment scope, confidence, suggested code/doc changes, new leads, and whether an experiment is needed. Research new model names rather than rejecting unfamiliar names. Record inaccessible links as unverified, preserving prior evidence.
5. Chase feed/new-model leads, follow citations, resolve disagreements via independent primary-source adjudication, and run experiments where credentials/platform permit. No synthetic result is relabeled live.
6. Update the canonical knowledge base first. Regenerate user skills, agent definitions, capability data and documentation from that same data. Every changed fact carries its new as-of date. Preserve uncertainty instead of inventing constants.
7. Fresh agents try to disprove every changed or high-risk claim and follow the changed skills on fixtures. Re-run generation parity, source completeness, package-content exclusion, unit/E2E/type/lint and optional live integration checks.
8. Produce committed JSON and Markdown change reports. Required sections: changed claims, new techniques/providers/models, unreachable/removed sources, contradictions and resolutions, dismissed leads/reasons, experiments/methods, updated files, skipped checks/blockers and agent/wave/slot history.
9. Mark `last_successful_refresh` only after required verification is complete, outputs committed and the defined success policy is met. A lightweight unchanged-source check cannot advance it. README and docs show ?Not yet completed? if no qualifying full refresh exists; the initial research verification date is a separate datum.

### Lightweight staleness job

The scheduled job creates **staleness observations**, not corrected facts. For each allowlisted source: finite timeout/body limit; validate HTTPS and every redirect; reject private/local addresses and unexpected hosts; record final URL/content type/status/digest; treat 404/410, TLS/network failures, rate limiting and anti-bot pages as explicit outcomes. Source bodies never execute, configure permissions or become shell expressions. Keep GitHub authorization restricted to api.github.com, never forward it to arbitrary source URLs or redirects.

Compare to the last accepted source snapshot. Emit changed, missing, unreachable, not-yet-baselined and unchanged entries, each linked to affected claim IDs. Avoid updating the accepted baseline in this lightweight job: otherwise a changed page could become ?unchanged? without owner review. Open/update a monthly bot-owned issue with run URL, counts and the report artifact link; do not paste unrestricted fetched HTML into an issue. Escape/truncate snippets. Deduplicate by stable marker plus year-month, not by mutable arbitrary issue title. Publish only structured local report contents using an API client or `gh --body-file`, never shell interpolation of fetched text.

**Recommended permissions:** `contents: read`, `issues: write`; all others absent. Checkout only trusted default-branch content. No provider API keys are needed for the staleness job. Fetch and issue publication may be separated to minimize token exposure. Pin official actions to reviewed commits unless the repository has actually onboarded the documented dependency-lockfile mechanism. A skipped, delayed or failed run is visible as pending/error, not success.

## Required meaningful tests for implementation

- Fixture server results: unchanged body, modified body, 404, 410, redirect, forbidden private redirect, timeout, oversized body, anti-bot HTML and malformed encoding.
- A source with changed digest triggers a finding but does not mutate a fact or last successful refresh date.
- 304 only reuses an existing baseline; missing baseline cannot become verified.
- Issue API returns 201 vs 403/410; existing marked issue is updated without duplication; fetched text with shell syntax stays data.
- Wheel, sdist and plugin archive contain no maintainer directory, refresh skill, scheduled workflow or owner report. Test actual archive paths.
- Every knowledge claim appears in the full-refresh task coverage report; unknown/unreachable claims prevent false completeness.
- README/docs banner values derive from the same successful-refresh state and generation test.

## Open leads / task update summary

R14a independently verified HTTP conditional/digest and secure-fetching boundaries; its note is complete and reviewed. In particular, If-None-Match uses weak comparison; a 304 does not guarantee byte identity. R07 returned exact subtree installation sources, independently reopened here: Claude source type `git-subdir` selects a repository subdirectory [S10]; Copilot supports `OWNER/REPO:PATH/TO/PLUGIN` [S11], without a verified guarantee about all intermediate cache contents. Prefer a whitelist release archive to make the installed artifact exclusion directly testable. Lead should add R14a/R07 as dependencies to B14. No blocker for building maintainer-only scaffolding after the exploration gate; remote workflow execution/publication cannot be verified until network/auth works.

Contradiction found in current GitHub issue page: its list introduction says only open issues, while parameter reference permits `state=closed|all`. Prefer explicit `state=all` with updated-since filtering and inspect returned state; do not assume intro is exhaustive. This is a minor doc inconsistency, not reason to skip closed bugs. Source [S4].

## Sources

All retrieved 2026-11-29. Quotes above are short paraphrases except syntax/field names.

- S1: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule ? cron, default branch, scheduling limitations.
- S2: https://docs.github.com/en/actions/tutorials/authenticate-with-github_token ? token use, issue example, least privilege.
- S3: https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#permissions ? explicit workflow/job permissions.
- S4: https://docs.github.com/en/rest/issues/issues ? issue create/list states, permissions/status codes and PR distinction.
- S5: https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api#use-conditional-requests ? ETag/Last-Modified/304 and API conditional-request guidance.
- S6: https://docs.github.com/en/rest/releases/releases#list-releases ? release feed scope and public access.
- S7: https://docs.github.com/en/actions/reference/security/secure-use ? inert untrusted data, restricted privileged triggers, immutable action dependencies.
- S8: https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles ? current lockfile coverage, action identity and reusable-workflow exclusions; no assumption of availability on this account.
- S9: https://setuptools.pypa.io/en/latest/userguide/datafiles.html ? package discovery/data inclusion and exclusion; actual artifact inventory remains the check.

- S10: https://code.claude.com/docs/en/plugins/marketplace-reference#git-subdir-plugin-source ? plugin subtree source; fetched 2026-11-29.
- S11: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference#plugin-specification-for-install-command ? Copilot subdirectory installation specification; fetched 2026-11-29.
