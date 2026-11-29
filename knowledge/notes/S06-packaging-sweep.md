# S06 Packaging saturation sweep

Owner: /root/sweep_packaging. Claimed/completed for review: 2026-11-29. Research stage, no product code or manifests. Read AGENTS.md, coordination STATUS/TASKS and R07/R14/R26 before independent source checks. Lead serializes shared records.

## Result

The `plugin/` subtree with separate generated host manifests remains defensible. **This sweep found one material installation-validation gap:** a valid installed Copilot plugin can have its skills or agents silently shadowed by an existing project/personal component. Add a collision check and verify which instructions loaded. This is a new acceptance-test requirement, not a reason to change the underlying packaging architecture.

No actual plugin exists yet in this exploration snapshot, so this note does not claim manifest validation, installation, parity, archive exclusion or live-client execution passed. A documentation/source review is not a host smoke test.

## Primary sources independently opened

All sources were retrieved with the web tool on **2026-11-29**. Confidence is high about the retrieved specifications, not about an untested client/version. Mutable documentation and schema URLs need runtime verification in future runs.

| ID | Exact URL and locator | Scoped finding |
|---|---|---|
| PS01 | https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference#loading-order-and-precedence ; source lines 448?486 | Skill names and agent IDs use first-found-wins loading. Existing project or personal entries can suppress a plugin entry; IDs derive from agent filenames. |
| PS02 | https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference ; `plugin.json`, Agent Plugins 1.0 components, and file locations | Recognized portable schema values select portable handling; root manifest takes precedence over legacy manifests. Skills use fixed `skills/`; custom agents use `com.github.copilot/agents/`. Copilot accepts repository-subdirectory and local-path installs. |
| PS03 | https://agent-plugins.org/schemas/1.0.0/plugin.schema.json ; required and additionalProperties | Canonical schema requires `$schema` and `name`; top-level extra properties are disallowed. Its author object also rejects extra properties. Validate the generated portable manifest against this exact schema, rather than treating successful JSON parsing as schema compliance. |
| PS04 | https://code.claude.com/docs/en/plugins/manifest-reference ; Manifest file, Validate the manifest, Fields | Claude manifest is optional at `.claude-plugin/plugin.json`; its other components live under plugin root. Manifest `agents` accepts file paths, not directory paths. Strict validation promotes warnings to failures. Unknown top-level fields may be stripped; successful loading need not mean all intended settings were honored. |
| PS05 | https://code.claude.com/docs/en/plugins/marketplace-reference#git-subdir-plugin-source | `git-subdir` checks out the selected subtree; HTTPS/SSH can request partial clone from supporting hosts. This supports sibling maintainer separation for this source mode. It does not prove every source mode or intermediate cache excludes all sibling files. |
| PS06 | https://setuptools.pypa.io/en/latest/userguide/datafiles.html ; include_package_data and exclude_package_data | `pyproject.toml` defaults package-data inclusion on; matching exclude-package-data patterns win over inclusion. Explicit src package discovery and artifact inspection remain necessary; do not assume an exclusion in a plugin manifest controls a Python distribution. |
| PS07 | https://agentskills.io/specification ; Directory structure, Frontmatter, Progressive disclosure | Skills use a SKILL.md with required name/description and may bundle references. Names match their parent folders; metadata is a string-to-string map. Allowed-tools remains experimental, so it is not a portable security boundary. |

PS01/PS02 paraphrases together are deliberately concise; see R07 for the broader existing component-format survey. PS03's closed-schema requirement and Copilot's reported-and-ignored unknown fields describe different layers, not permission to generate invalid manifests. Generate the conforming subset. PS04's current manifest path and validation guidance agree with R07. The linked Claude `/plugins/commands` URL failed through this web tool; no new fact was derived from it.

## New delta: collision-aware client validation

R07/R26 already require real host smoke tests. They did not explicitly account for name/ID shadowing. PS01 means even a successful install/list operation cannot establish that the generated auditor or skill was the instruction set used.

Proposed engineering choice: prefix platform agent filenames and names with a product-specific namespace, for example `cacheopt-auditor`, `cacheopt-planner`, `cacheopt-implementer`, and `cacheopt-verifier`. Keep skill names specific rather than generic `audit` or `review`. Prefixes reduce collisions but do not guarantee uniqueness. Do not remove or overwrite an existing component to make the plugin win.

Add these checks after the gate:

1. On a clean temporary client profile, load the local plugin and verify a product-specific marker/content digest in the invoked instructions and resulting artifacts. Capture client version and resolved component path when the host exposes them.
2. In a separate fixture profile, install a deliberately same-named personal/project component. Confirm the collision is reported by our setup/diagnostic instructions and does not get mistaken for successful product execution. Do not alter a real user's configuration to create the fixture.
3. Run the same audit/review/apply workflow and inspect source diffs and artifacts; plugin list alone is insufficient.
4. If the client cannot reveal resolution, report installation as present but execution identity unverified. An internal fresh agent following exported Markdown does not prove host discovery.

These are project tests proposed from PS01, not tests executed during research.

## Maintainer exclusion and parity recheck

No material correction to R14/R26. Maintain two independent checks:

- **Artifact boundary:** build a whitelist plugin archive rooted at `plugin/`, and enumerate the actual archive and wheel. Reject `maintainer/`, owner refresh instructions, credentials, local captures and symlink/path traversal escapes. Check sdist separately if it is published; a complete source clone naturally retains owner tooling, and must not be advertised as excluding it. Artifact inventory is observed evidence; a config exclusion is an intention.
- **Content coverage:** a generated skill/site byte comparison catches divergence, while an independently reviewed required-technique/claim inventory catches omissions shared by both renderers. Every shipped agent and skill must carry the near-start source check and references; owner monthly refresh steps stay out of shipped instructions. All skill references must resolve within the distributed subtree, not to sibling knowledge files that a subtree install lacks.

Those checks are design requirements already present in R14/R26, corroborated by PS03?PS07. No archive/wheel exists to inspect yet. Exact Copilot intermediate clone behavior remains unverified; prefer a whitelist release artifact when the strict claim is that installed content contains no maintainer tooling.

## Local observation and handoff

A local `Get-Command claude,copilot` check on 2026-11-29 returned `claude.exe` at `C:/Users/bagma/.local/bin/claude.exe` and `copilot.ps1` at `C:/Users/bagma/AppData/Roaming/npm/copilot.ps1`. Only executable discovery was performed: versions, sign-in, policy, loading and operation are untested. The lead can attempt local offline manifest/client smoke tests after the gate rather than automatically classifying the clients as absent.

Shared update for lead: S06 in review, output this note. New lead S06-L01 high: collision-aware host resolution tests and product-prefixed agent IDs. Carry existing R07/R26 client loading, artifact inventory and complete technique coverage leads forward; do not duplicate them. This sweep is not a no-material-findings saturation result because PS01 adds a concrete missing installation test.
