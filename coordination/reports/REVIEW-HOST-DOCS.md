# Fresh host, generated-workflow and docs acceptance review

Reviewer: `/root/review_host_and_docs`. Review date: 2026-11-29.
Ownership: this report, ignored screenshot/evidence artifacts, and an isolated fixture outside the product repository. No product source changes or commits.

## Scope and evidence boundaries

Read `AGENTS.md`, `DESIGN.md`, coordination status/task records, R07, R13 and R26. The review distinguishes host structural validation, host component discovery, a fresh internal agent following generated content, actual provider measurements, and browser rendering. None substitutes for the others. No paid model/provider requests are authorized or performed by this review.

## Installed tools and actual supported checks

Observed command output on 2026-11-29:

| Tool | Installed version | Safe acceptance command supported by its help | Scope |
|---|---|---|---|
| Claude Code | 2.1.332 | `claude plugin validate ./plugin --strict --json` | Actual host manifest/component structure validator; not model execution or skill effectiveness. |
| Codex CLI | 0.172.0 | `codex plugin --help`, `codex plugin list --help`, `codex plugin marketplace --help` | No standalone plugin validator or `--plugin-dir` was exposed. Marketplace/install/list are distinct commands. No paid `exec` or review run was made. |
| GitHub Copilot CLI | 1.0.114 | `copilot --plugin-dir ./plugin plugin list --json` | Transient external-plugin discovery without installing into the user's persistent configuration. Its plugin help exposes install/list/enable/etc., no `validate` subcommand. |
| Playwright CLI | 0.1.24 | Named isolated browser session, resize, eval, screenshot | Browser render and link checks. |
| Python / optional adapter dependency | 3.14.8 / LiteLLM 1.111.1 | `.venv/Scripts/python.exe -m cacheopt --help` with repository `src` on `PYTHONPATH` | Actual current CLI parser. No provider calls. |

The CLI help for `optimize`, `apply` and `verify` matches the checked README entry points: optimize takes an explicit output directory, apply takes the reviewed audit/decisions and optional verification record, and verify is a local template/check workflow.

## Primary-source verification of acceptance methods

Retrieved and semantically inspected through the web tool on 2026-11-29. These are high-confidence statements about documented formats/commands only; they do not establish behavior on untested hosts. Web retrieval did not expose origin-cache freshness headers, so origin freshness is unknown.

* Claude manifest reference: <https://code.claude.com/docs/en/plugins/manifest-reference>, sections Manifest file and Validate the manifest. It identifies `.claude-plugin/plugin.json`, default root component layout and authoritative validation; the installed CLI separately confirms `--strict` and `--json`.
* Copilot CLI plugin reference: <https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference>, CLI commands, Loading order and precedence. It documents list/install and read-only transient plugin mounts; installed `plugin list --help` gives the exact `--plugin-dir` example. The reference states JSON list output is a flat array. No unlisted validation command is invented.
* Agent Skills specification: <https://agentskills.io/specification>, frontmatter/name/metadata sections. Required name/description and a name matching its parent directory remain supported; metadata values are strings. This is schema evidence, not discovery or execution evidence.
* The former Codex skills URL <https://developers.openai.com/codex/skills/> redirected to <https://learn.chatgpt.com/docs/build-skills>. The redirect was observed; it is not treated as evidence of a Codex plugin validator. Installed command help remains the method inventory for this review.

## Actual host validation and discovery

* Initial `claude plugin validate ./plugin --strict --json` exited 1: no manifest errors, but the missing `author` warning correctly failed strict mode. The generator owner added project attribution. A fresh rerun exited 0 with `success: true`, `strict: true`, no manifest errors/warnings, and a provided inventory of 10 skills and 4 Claude agents. The validator also issued optional marketplace README advice and a nonblocking directory-profile icon finding; no directory-submission profile was requested.
* After the generator owner added the sourced repository-local catalog, `claude plugin validate . --strict --json` separately exited 0: `success: true`, marketplace manifest, no errors/warnings. The catalog uses `source: ./plugin`, resolved from the repository root. Current official [marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference) and [create-marketplace walkthrough](https://code.claude.com/docs/en/plugins/create-marketplace) were retrieved on 2026-11-29 to verify the local schema and documented add/install/list loop. Registration/install were not executed and no persistent Claude settings were changed. This validation does not establish remote publication or installation. The standalone `plugin/LICENSE` was independently hashed and is byte-identical to root `LICENSE` (`7b5c0119b904914da48c9f91c5bc7d1197dd163069f860888c806d907fbfd15c`).
* With process-local `COPILOT_HOME` pointing into the isolated review directory and auto-update disabled, `copilot --plugin-dir <repository>/plugin plugin list --json` exited 0 and returned the product as an enabled external plugin at version 0.1.0. `copilot --plugin-dir <repository>/plugin skill list --json` separately exited 0 and returned all 10 `cacheopt-*` skills as enabled, with exact paths under this repository's `plugin/skills/`. Inherited personal skills still appear in this host's wider inventory despite a disposable settings directory; only the product rows are counted here.
* Codex loading, interactive slash-command execution, Copilot role-agent execution, VS Code/cloud surfaces and same-name collision precedence were not tested. No CLI model execution was used. The supported result is Claude structural validation plus Copilot plugin/skill discovery, not a claim that every workflow executes in every host.

## Browser and local-link QA

Read and applied the full Playwright CLI skill and its run-code/session references. Used named isolated session `cacheopt-host-docs`, Playwright CLI 0.1.24 and locally installed Chromium 159.0.8154.6. The default Chrome path was absent; configured the existing Playwright Chromium executable instead. The browser blocks `file:` navigation, so served only `docs/` on `127.0.0.1:38971` for the review.

| Viewport | Closed details client/scroll width | All 99 details expanded client/scroll width | Result |
|---|---:|---:|---|
| 1440 x 1000 | 1440 / 1440 | 1440 / 1440 | Fits; no content outside the viewport except deliberate internally scrollable tables. |
| 390 x 844 | 390 / 390 | 390 / 390 | Fits after the long-link wrapping fix; no outside-table overflow. |

The initial expanded mobile pass measured 390 / 846: raw primary-source URLs outside tables widened the page. The generator owner added ordinary-link wrapping. Fresh browser measurements and screenshot inspection confirm the fix, including a long raw GitHub source URL. Overview typography, navigation wrapping, source verification instructions, table containment and disclosure controls are readable. The table wrappers retain deliberate internal horizontal scrolling on narrow screens.

Independent HTML parsing found 673 links and 269 local links/assets, with zero missing local paths/fragments and zero duplicate IDs. A separate Markdown scan covered 543 local path references across `docs/` and `plugin/`, with zero missing files. This is a path check, not an assertion that every external website is reachable or every Markdown fragment is valid. Browser checks found zero broken images and no missing same-document anchors. The only observed console error was the server's automatic `/favicon.ico` request returning 404; the page does not declare an icon resource.

Visually inspected screenshots are retained under ignored `artifacts/host-docs/`: `desktop-overview.png`, `desktop-workflow.png`, `mobile-overview.png`, `mobile-workflow.png`, and `mobile-source-wrap.png`.

## Executable verification instructions

The initial instructions described semantic record fields but did not tell a fresh user which exact retrieval/method values the validator requires. The isolated fresh agent reproduced `semantic_assessment_required` without reading implementation code, preserving the failure artifact. The generator owner added the shared, linked `references/verification.md` with exact public CLI commands and confirmed/changed/unverified field guidance. The final additive pass uses that generated guide only.

An independent test also copied the guide's deliberately unverified JSON sample into `verification_template(['OPENAI_PREFIX'])`. The initial sample omitted its immutable `provider` field and yielded `invalid_provider`. After the generator owner included `provider: openai`, a fresh call to `validate_verification` returned no record errors and the honest counts 0 confirmed / 0 changed / 1 unverified. A no-tool example should be unverified, not falsely confirmed or malformed.

## Fresh generated-instructions workflow

An independent `fork_turns: none` agent received only a generated plugin snapshot, a synthetic target, the user task and the installed CLI invocation. It was explicitly barred from product implementation/tests/maintainer notes, this report, the baseline manifest and reviewer prechecks. All run artifacts live outside the target at `C:/Users/bagma/Documents/cacheopt-host-docs-fixture-20261129-9b71/fresh-agent/`. The target uses a direct LiteLLM call and an existing mocked unittest; no target code or tests need execution during audit.

The initial source-reading closure assessed 13 relevant documentary claims: 12 confirmed, 0 changed, and 1 unverified because provenance/skill references do not themselves mandate the project's dependency-coverage algorithm. No changed or unreachable source scenario was invented. The actual static audit produced one call site and two findings, inventoried unittest and unavailable measured coverage, and made no provider measurement. Its machine-applicable evidence denominator is three claims (`REGRESSION_BOUNDARY`, `AST_BYTE_COORDINATES`, `TELEMETRY_EXCLUSIONS`), which is distinct from the broader instruction-methodology closure.

The first record attempt remained incomplete: `verify check` exited 2 with 0 confirmed / 0 changed / 3 unverified and semantic-field errors. An offline review exited 0 and displayed that limitation. These artifacts remain intact. A separate final generated snapshot includes the runnable guide. The second pass fetched four actual primary pages (RFC 8785, Python AST, Python tokenize, OWASP Logging), recorded real timestamps/digests/resolved URLs, inspected their scoped assertions, and left origin freshness unknown. `second-pass-check.json` reports `valid: true`, `complete: true`, 3 confirmed / 0 changed / 0 unverified, denominator 3; both `verify check` and `review` exited 0. Documentary confirmation is not a live cache/quality result.

Generated snapshot inputs used and independently recorded by the fresh agent:

* Audit skill SHA-256: `73e8acd6aa2591b622e50143e62647bad1d0ec1702e6f0f6c53272d277ddf662`.
* Runnable verification guide SHA-256: `b5c08c6406f31e0cf59750b8cc0575b765c9b0e3cd0cea5bc210d3b487c98a89`.

The completion manifest was independently read back, including the standalone `audit.json`, `verification.json` and `test-conventions.json`, command/exit evidence and initial/final reviews. An independent hash comparison against the fixture's pre-run baseline confirms exactly three target files and an exact manifest match: no added, deleted or modified target files. Target tests/modules and provider calls were not executed. The existing runner/test style was inventoried, with explicit not-run reasons and unavailable measured coverage.

Fresh-agent report SHA-256: `467a45c746b8e5e3f546a6767bd14a86fbde1ce08d95b33bc08b55161939094a`. Completion-manifest SHA-256: `9a1ba9c4e164e8bdb4a73a39b7a0cebd31e4b808ba208e2cb0383c85ac9804d7`. Both files are in the external run directory above. The final review is `second-pass-review.html`. This exercises the audit skill through a fresh internal agent, not paid Claude/Copilot workflow invocation and not all ten skills or eight adapters.

## Residual limits and disposition

No unaddressed host-manifest, broken-local-path or mobile-overflow failure remains in the reviewed payload. The fresh audit and evidence handoff execute without hidden implementation reads once the generated verification guide is included. The initial strict-validator, mobile-layout and JSON-example defects and the initial instructions' semantic-schema gap were fixed by the generator owner and independently retested here.

The fresh run also identified the phrase "Before analysis, commands" as impossible to apply literally: scope discovery requires read-only file access, and the verification-template CLI needs an audit input to enumerate findings. The generator owner clarified the shared first step to permit minimal read-only file/audit scope and dependency discovery, while requiring semantic assessment before provider-rule reliance, recommendations or edits. The revised audit skill was read back directly (SHA-256 `b37d99f26260b8ab2fc7ae73e26338839f34bb3d7d30f40235118cc8b4879b05`). It expressly gives no permission to execute target code. The earlier snapshot hashes above identify the behavioral execution actually performed; that source execution was not falsely relabelled as a new run after this wording clarification.

Unknown-wrapper/no-suite fixtures, changed/unreachable-source behavioral scenarios, all other skills/roles, collision precedence, host model execution, provider cache/latency/cost/quality effects and public remote installation remain untested in this review. None is reported as passing. A failed source-tool concurrency attempt followed by successful genuine public retrieval is recorded as recovered tool failure, not fabricated source unreachability. The one broader unverified methodology assertion remains visible in the fresh report rather than being upgraded by HTTP availability or CLI acceptance.

Review cleanup: the named browser was closed and the loopback docs server was stopped after QA. No commits or product-source edits were made by this reviewer.
