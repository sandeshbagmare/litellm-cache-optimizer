# Generator guide follow-up

Date: 2026-11-29. Run: `8a74c112c8c3464789be763a519c6ed1`.
Owner: `/root/build_generated`. Scope: two confirmed presentation gaps from R09/R12.

Read `AGENTS.md`, current coordination status, `R09.md`, `R12.md`, the relevant
generator templates and the bundled LiteLLM adapter's explicit collection boundary.
Changes are confined to canonical prose in `maintainer/generate.py`, regression tests in
`tests/test_generated.py`, and this report. Core behavior, manifests, the registry and its
58 claim / 28 technique identifiers are unchanged.

## Observation boundary correction

The first observe procedure step, after the required current-source assessment and before
callback setup, now states that the bundled adapter collects final logical requests only
through final success/failure hooks. Deployment-attempt hooks remain no-ops; per-attempt
usage and batch-line accounting are unsupported by that adapter. Native batch-envelope
normalization is a separate helper. Broader attempt/batch recipes require the user's own
integration. The later batch procedure is explicitly scoped to a separately implemented
batch-line observer.

This follows R12's independent scope challenge and the local adapter module's documented
boundary. It documents existing behavior; it adds no attempt hooks, batch ingestion or new
observations. The same canonical paragraph reaches the observe skill, workflow reference
and website rendering.

## Host route correction and evidence

The installation guide now shows `/litellm-cache-optimizer:cacheopt-audit`, identifies the
eight role adapters as four Claude plus four Copilot, and explains the supported OpenAI
portable root-manifest/fixed-skills-directory route. The existing manifest already has
that layout. A Codex compatibility overlay remains optional; no manifest was added.
Actual Codex loading and execution remain explicitly unverified.

R09 supplied the exact official sources and local inventory. The following narrow source
sections were also reopened through the web tool for this follow-up on 2026-11-29:

- [Claude skills reference](https://code.claude.com/docs/en/skills), **Choose where skills
  load** and **How a skill gets its command name**: plugin skills use the qualified
  plugin/skill command form.
- [OpenAI plugin packaging](https://developers.openai.com/plugins/build/plugins),
  **Plugin structure** and **Create a plugin manually**: root `plugin.json` is the portable
  entry point, fixed `skills/` identifies skills, and the separate Codex manifest is an
  optional compatibility fallback for OpenAI-specific settings.
- [OpenAI skills guide](https://developers.openai.com/plugins/build/skills), **Create a
  skill** and **Define the workflow boundary**: skill directories contain `SKILL.md` and
  the guide should make workflow inputs, outputs and inference boundaries clear.

Confidence is high for these displayed documentation sections. Source-origin freshness
remains unknown. Documentary support is separate from installed-client identity,
activation and outcome evidence; no new host execution is claimed.

## Regression evidence

Both new tests were observed RED before the prose edit: the observe guide lacked the
request-only boundary, and the host guide lacked the namespaced Claude invocation.
After the edit, both passed. They exercise the actual in-memory Markdown/HTML renderers,
including the position of the caveat before callback setup and the supported-layout /
unverified-execution distinction.

| Command | Observed outcome |
| --- | --- |
| `python -m pytest tests/test_generated.py -q -k 'adapter_limits or supported_layout' -p no:cacheprovider` before edit | 2 failed, 30 deselected |
| Same focused command after edit | 2 passed, 30 deselected |
| `python -m pytest tests/test_generated.py -q -p no:cacheprovider` | 31 passed, 1 skipped, 32.76 seconds |
| `python -m ruff check maintainer/generate.py tests/test_generated.py` | All checks passed |
| `python -m mypy --strict maintainer/generate.py` | Success, no issues in one source file |

The skip is the existing Windows symlink-creation privilege case. No broad product suite
was run for this prose-only task. Generated content and links were exercised in memory
and temporary test directories. Repository `plugin/` and `docs/` outputs were not rewritten;
the lead owns the single generation/check after the registry and new coverage note are ready.

**Provider calls: 0. Paid calls: 0.** No host installation, account/configuration change,
commit or publication was performed by this follow-up.

## Rendered navigation and dated coverage follow-up

The lead's later crawl established that the referenced local files existed, but technique
and claim fragments still pointed to Markdown downloads. A successful file response does
not make its fragment a rendered website destination. This follow-up fixes the HTML path
only; plugin and source Markdown references remain portable, and unfragmented Markdown
downloads remain available.

HTML technique links now use their existing detail-namespace/title heading IDs, including
`#t_static_prefix-preserve-a-stable-prefix`. Each rendered claim card receives an explicit
body ID, which its HTML links target. The renderer derives both kinds of destination from
the same registry identifiers/titles used to construct the cards. Tests independently parse
the resulting DOM IDs and enclosing card labels, check every rule-link occurrence, and
confirm all 58 claim targets. A valid fragment pointing at the wrong card fails the check.

The overview also promotes the existing dated report at
`research/V01-user-verification-2026-11-29.html` when its canonical note is present. The link
is outside accordions, includes the date and all-28 coverage label, and is absent when the
fixture has no note. No new report-generation mechanism was added.

Closed-card behavior was checked separately using the installed Playwright CLI with an
isolated, nonpersistent Chromium session. An actual fragment click into closed detail content
changed `open` from false to true, set the expected hash and made the target visible.
The observed user agent was HeadlessChrome/158.0.0.0 on Windows. The temporary browser was
closed afterwards. This is bounded native-fragment evidence, not a claim about every browser;
the existing HTML mechanism needs no added navigation script or visual redesign.

Observed navigation-specific RED/GREEN:

| Command / check | Outcome |
| --- | --- |
| `python -m pytest tests/test_generated.py -q -k 'site_rule_links or dated_coverage' -p no:cacheprovider` before fix | 2 failed, 1 passed, 32 deselected |
| Same focused command after fix | 3 passed, 32 deselected |
| Complete generator test file after fix | 34 passed, 1 skipped, 37.25 seconds |
| Focused command after strengthening all-occurrence/all-claim DOM assertions | 3 passed, 32 deselected, 1.61 seconds |
| Owned Ruff check and strict mypy | Both pass |

The single skip remains the existing Windows symlink-creation privilege case. No broad
product suite or repository regeneration was performed. The lead still owns the serialized
generation, full root check and deployed-page verification. Provider/paid calls remain zero.

## Bundled CLI registry generation recovery

The later root offline gate recorded 727 passed, 5 skipped, one live test deselected and
two failures in the unchanged capability registry parity tests. Its original evidence
remains in `artifacts/followup/offline_tests.txt`. The generator's 169-file check passed
because its expected inventory omitted `src/cacheopt/data/knowledge.json`; therefore it
could not detect that the CLI still bundled the pre-refresh facts and different line endings.
Site/plugin parity did not establish CLI data parity.

The production fix is one additional `put` next to the plugin registry copy in
`generated_files`: include `src/cacheopt/data/knowledge.json` as the exact raw bytes of
`knowledge/claims.json`. The same source now supplies CLI, plugin and site JSON through the
normal generator. Existing expected-file validation consequently detects stale bundled CLI
data, including semantic changes and newline differences. No capability assertion or
runtime lookup behavior was changed, and `tests/test_capabilities.py` remains untouched.

The new parameterized regression mutates a fixture's Azure assertion and adds a fixture-only
scope limitation, once with LF and once with CRLF source bytes. It verifies exact bytes in
all three distributed JSON copies and the CLI file written in a temporary distribution.
It then replaces only that temporary CLI copy with stale bytes and verifies that read-only
`--check` reports that single path while preserving the stale file. Both cases were observed
RED for the missing bundled-copy inventory entry, then GREEN after the one-line fix.

| Command | Observed outcome |
| --- | --- |
| `python -m pytest tests/test_generated.py -q -k registry_refresh_updates -p no:cacheprovider` before fix | 2 failed, 35 deselected |
| Same focused command after fix | 2 passed, 35 deselected, 7.93 seconds |
| `python -m pytest tests/test_generated.py -q -p no:cacheprovider` | 36 passed, 1 skipped, 35.74 seconds |
| Owned Ruff check | All checks passed |
| `python -m mypy --strict maintainer/generate.py` | Success, no issues in one source file |

The existing Windows symlink-creation privilege case remains the sole generator skip.
Only temporary distributions were generated during this recovery. The repository's bundled
data was not manually copied or regenerated by this agent; the lead retains the serialized
170-output regeneration and will run the actual repository capability suite afterwards.
Its two pre-regeneration failures are not represented as passing. The broad root suite was
not replayed. Corrected Azure facts and new limits will reach the package through that exact
source copy, with the existing semantic and byte parity assertions retained. Provider and
paid calls remain zero.

## User coverage HTML rendering follow-up

Live visual inspection found that the new V01 coverage report inherited the archival escaped-Markdown renderer. Root added a failing real-output table/link regression plus an archive-preservation control: 1 failed / 1 passed before the fix, 2 passed after. Only V01 now uses the existing safe Markdown renderer. Its source Markdown remains byte-for-byte unchanged, and all historical archival pages retain their prior rendering. Serialized generation/check covers 170 outputs; exactly one generated HTML file changed, with one table and 29 rows (header plus 28 techniques). The other 169 outputs and all three verified package archives are unchanged. Ruff and strict generator mypy passed. Full hosted CI and only the changed live page remain subsequent gates. No source research, benchmark, package build or install stage was replayed.
