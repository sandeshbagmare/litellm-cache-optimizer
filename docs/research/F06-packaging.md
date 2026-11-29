# F06 Final packaging, skill parity and distribution sweep

Owner: `/root/final_packaging`. Claimed and completed: **2026-11-29**. State: complete for lead review. No product code, manifests, client configuration, shared coordination files, or commits changed. Lead owns the board and log.

## Scope and outcome

Read root AGENTS.md, coordination STATUS/TASKS/index and the relevant R07, R26, S06 and R14 research. Independently reopened the primary references below after the prefixed-ID, collision-resolution, subtree-artifact and independent-coverage requirements were added.

**No material new correction or applicable packaging technique was found within this bounded scope.** The dual-manifest plugin subtree and its existing proposed checks remain defensible. This note does not certify whole-program saturation, a complete public ecosystem survey, installed-client behavior, or release-artifact contents. Those require their own evidence.

## Fresh primary checks

All pages were fetched with the web tool on **2026-11-29**. Confidence is high about the displayed specification; source-origin freshness and actual host implementation were not independently measured. These are short paraphrases, not copied passages.

| ID | Source and locator | Reverified statement | Result |
|---|---|---|---|
| F06-01 | https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference ? plugin.json, Components, Loading order and precedence | Recognized root Agent Plugins schema selects its format ahead of legacy manifests. Portable skills occupy immediate skills/ subdirectories; Copilot-specific agents use com.github.copilot/agents/. Skills and agents are first-found-wins; project/personal collisions can hide plugin components. Agent IDs derive from filenames, skills from frontmatter names. | Agrees with R07 and S06. Product-prefixed IDs plus resolved-instruction smoke tests remain required. |
| F06-02 | https://agent-plugins.org/schemas/1.0.0/plugin.schema.json ? required, properties, additionalProperties | Version 1.0 requires $schema/name and closes the top-level object. Its metadata/extensions fields do not include configurable skills/agents component paths. | Agrees with R07/S06. Generate a conforming portable manifest rather than copying Claude fields. |
| F06-03 | https://code.claude.com/docs/en/plugins/manifest-reference ? Manifest file, Validate the manifest, Path rules | Claude manifest lives under .claude-plugin/, while skills and other component files live at plugin root. Manifest is optional, though planned explicit metadata is valid. Component paths must exist and remain contained. Strict validation converts warnings into failures. | Agrees with R07. Avoid unnecessary component-path overrides; use the real validator after generation. |
| F06-04 | https://agentskills.io/specification ? Frontmatter, File references, Validation | SKILL.md requires name/description, name matches its folder, and referenced resources are supported. Metadata values are strings; allowed-tools is experimental. References are relative to the skill root and should avoid deep chains. | Agrees with R07/R26. Do not describe portable tool labels as an enforcement sandbox. |
| F06-05 | https://code.claude.com/docs/en/plugins/marketplace-reference#git-subdir-plugin-source ? git-subdir plugin source | Official source mode selects a repository subtree; the documented partial-clone optimization depends on supporting hosts. | Consistent with R14/S06; not evidence about Copilot intermediate clone caches or every installation mode. |

F06-01 is intentionally scoped to the current documented Copilot CLI format, not every Copilot client. F06-03 does not establish that JSON schema validation equals successful skill execution. No contradiction between these references and the reviewed notes was observed.

## Existing requirements retained without a new lead

The following are project acceptance policies derived from the user brief and already specified in R14/R26/S06, rather than new platform guarantees:

1. Generate plugin skills, platform role adapters and site reference content from the same canonical claims/techniques. Preserve near-start live verification, precise source links/as-of dates, applicability and test-writing obligations in every shipped skill and agent.
2. Check regeneration for byte drift and maintain a separately reviewed required-technique/claim inventory. Two identically incomplete renderers can pass a parity comparison; parity therefore cannot be the only completeness test. Mutation tests must remove a technique, source and verification block and confirm failure.
3. Resolve every shipped relative reference inside the distributed plugin subtree. A reference to sibling knowledge/ or maintainer/ will not be available to a subtree installation. Detailed references should remain directly discoverable from the skill.
4. Inventory actual wheel, published sdist if any, and whitelist plugin archive. Reject maintainer tooling, owner refresh instructions, private traces, secrets, escaping paths and symlink targets. A full source clone necessarily includes repository-owner tooling; do not advertise clone-level exclusion.
5. Prefix agents and skills with the product identity and verify the invoked component identity in clean and deliberate-collision test profiles. Prefixing reduces accidental collisions; it cannot guarantee uniqueness. Do not overwrite users' existing configurations to force precedence.
6. Keep monthly refresh orchestration outside the installed plugin. End-user runtime source verification is separate from owner maintenance; a successful source fetch alone is not a semantic fact check.

These policies require tests after the build gate. No build artifact or generated skill exists to validate in this research sweep, and none is reported as tested.

## Remaining validation boundaries

Carry forward existing R07/R14/R26/S06 leads rather than duplicating them: actual local client version/load/invocation tests, collision-aware component resolution, real archive inventories, complete generation inventory, and fresh-agent execution on fixtures. Executable discovery from S06 is not proof a client can authenticate, load a plugin, or execute its workflow. This task did not run either client, install anything, or make provider calls.

Coordination handoff: mark **F06 in review/done after lead synthesis**, output `knowledge/notes/F06-packaging.md`, add no new lead, append this bounded no-material-delta result to LOG. Confidence: **high for the five re-opened documentation surfaces; unverified for installed-client/runtime behavior**.
