# R07 ? Packaging, agent customizations and skill survey

Owner: /root/packaging. Claimed: 2026-11-29. State: research complete, in review.
Retrieved/as-of: 2026-11-29. Scope: current primary specifications, official authoring docs, actual upstream skill files. No product code or manifests were created.

## Recommended packaging decision (proposal, not yet architecture commitment)

Use a dedicated `plugin/` distribution subtree, separate from `maintainer/`, research and application source. Within it, share `skills/<name>/SKILL.md` across Claude Code and Copilot. Generate both a portable root `plugin.json` using Agent Plugins 1.0 schema and `.claude-plugin/plugin.json` for Claude Code. Generate platform-specific agents from a shared role definition: `agents/<role>.md` for Claude; `com.github.copilot/agents/<role>.agent.md` for Copilot portable plugins; optionally `.github/agents/<role>.agent.md` as an exported repository adapter. Keep knowledge source outside the distribution subtree; generate its needed reference material into skills and docs. The CLI remains independently pip-installable; skills call that CLI rather than embedding divergent transformation code.

This is a design recommendation inferred from S01/S02/S07/S08/S09, not a provider or ecosystem guarantee. Validate actual adapters on installed clients before claiming compatibility. A single legacy `.claude-plugin/plugin.json` can also serve Copilot CLI, but Copilot VS Code support varies: two small generated manifests offer an explicit portable skills baseline. Root `plugin.json` with the exact recognized schema takes precedence for Copilot; legacy manifest component-path fields do not carry into portable schema. Do not put `skills`, `agents`, or `mcpServers` component fields in portable `plugin.json`.

### Proposed distribution layout

```text
plugin/
  plugin.json                         # Agent Plugins 1.0, Copilot portable loader
  .claude-plugin/plugin.json           # Claude loader, generated metadata
  skills/
    cache-audit/SKILL.md
    cache-review/SKILL.md
    cache-apply/SKILL.md
    cache-optimize/SKILL.md
    classify-volatility/SKILL.md
    provider-caching/SKILL.md
    breakpoint-placement/SKILL.md
    cache-key-strategy/SKILL.md
    wrapper-detection/SKILL.md
    flow-analysis/SKILL.md
    measurement/SKILL.md
    safe-transformation/SKILL.md
    .../references/                    # generated, sourced detailed procedures
  agents/auditor.md                    # narrow Claude-specific tool identifiers
  agents/planner.md
  agents/implementer.md
  agents/verifier.md
  com.github.copilot/agents/           # generated Copilot-specific tool identifiers
    auditor.agent.md
    planner.agent.md
    implementer.agent.md
    verifier.agent.md
maintainer/                            # no installed runtime instructions
knowledge/                             # shared evidence source
src/                                   # Python package
```

The command names above are product design choices. Current Claude docs merge slash commands into skills; a separate commands directory duplicates instructions unnecessarily. Commands are the four workflow skills. Copilot repository prompt-file exports may be added if a tested host needs manual VS Code entry points; never promise cloud prompt-file support based on VS Code documentation.

## Verified claim register

Every source below was retrieved 2026-11-29; confidence is high for its own documented surface and lower for cross-surface behavior until installation tests. Paraphrases are intentionally short. Mutable `main` references are survey evidence, not version-pinned runtime contracts.

### S01 ? Claude manifest and paths

URL: https://code.claude.com/docs/en/plugins/manifest-reference

Paraphrase: Manifest, when present, lives at `.claude-plugin/plugin.json`. `name` is its only required field. Default skills and agents directories are at plugin root; a custom `skills` path adds to default scanning. Component paths must begin `./`, exist, and remain inside plugin root. `claude plugin validate ./plugin --strict` is the authoritative manifest check; strict warnings fail CI. A root `CLAUDE.md` in a plugin is not loaded as context. Confidence: high. Implication: keep installed behavior in skills; keep paths contained; avoid symlink dependencies outside installed subtree.

### S02 ? Claude skills and commands

URL: https://code.claude.com/docs/en/skills

Paraphrase: Commands have merged into skills, while old `.claude/commands` files continue working. Plugin skills default to `<plugin>/skills/<name>/SKILL.md` and invoke as `/plugin-name:skill-name`. Skills follow Agent Skills with Claude extensions for invocation control, shell injection, and subagent execution. Confidence: high. Implication: phase commands are skills; portable content should avoid relying on extensions in its core steps.

### S03 ? Agent Skills specification

URL: https://agentskills.io/specification

Paraphrase: A skill directory contains `SKILL.md`; optional scripts, references and assets are permitted. Required frontmatter includes `name` and `description`. Names are 1?64 characters, lowercase alphanumerics/hyphens, no leading/trailing/consecutive hyphens, and match parent folder. Confidence: high. Implication: use ASCII kebab-case names for interoperability and validate generated frontmatter.

### S04 ? Copilot skill installation

URL: https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills

Paraphrase: Copilot project skills can live in `.github/skills`, `.claude/skills`, or `.agents/skills`; personal skills in `~/.copilot/skills` or `~/.agents/skills`. The file must be `SKILL.md`, with required name/description. Current docs offer `gh skill` in CLI 2.90.0+, preview status; `gh skill preview OWNER/REPO SKILL` inspects before install, and `gh skill install OWNER/REPO SKILL` installs. Skills are not GitHub-verified. Confidence: high, version-specific. Implication: do not depend on preview command availability; clone/copy and CLI fallback remain useful.

### S05 ? Copilot custom agents

URLs:
- https://docs.github.com/en/copilot/reference/custom-agents-configuration
- https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/create-custom-agents

Paraphrase: Repository profiles are `.github/agents/<name>.agent.md`; YAML frontmatter sets description, optional name, tools and target, followed by instructions. Required description; omitted tools means all tools. Cloud ignores IDE `argument-hint` and `handoffs`; model/environment support varies. Agent body limit documented as 30,000 characters. Confidence: high for documented configurations. Implication: explicitly restrict tools and encode handoffs in prose/structured artifacts, not only VS Code fields.

### S06 ? Claude custom agents and restriction caveat

URL: https://code.claude.com/docs/en/sub-agents

Paraphrase: Claude agent Markdown uses YAML name/description and optional tool restrictions. Current tool name is `Agent`, replacing `Task` in v2.1.63 with aliases retained. Removing Write/Edit does not make an agent read-only while Bash remains available. Confidence: high. Implication: auditor uses file-reading/search tools; if running read-only CLI requires shell, disclose that shell is capable of writes and enforce audit immutability in package code/tests. Do not claim prose or tool-deny labels are a sandbox.

### S07 ? Copilot portable plugin format

URL: https://docs.github.com/en/copilot/reference/plugin-and-marketplace-reference

Paraphrase: Agent Plugins defines root `plugin.json`, portable `skills/NAME/SKILL.md`, root `mcp.json`, and namespaced client-specific directories. The canonical Agent Plugins 1.0 schema is `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`; CLI also recognizes 1.1.0. Compatible surfaces differ; client-specific components are not portable. Confidence: high. Implication: document exact tested surfaces instead of claiming all Copilot clients support every component.

### S08 ? Copilot CLI plugin loader

URL: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference

Paraphrase: `copilot plugin install OWNER/REPO:PATH/TO/PLUGIN` installs a repository subtree; local paths also work. Portable manifest is selected by its exact recognized schema URL; skills location is fixed. Copilot-specific agents live in `com.github.copilot/agents/`; portable schema cannot configure paths. `copilot plugin list` checks installation. Confidence: high for docs; actual installation untested here. Unknown Agent Plugins versions are rejected rather than silently becoming legacy plugins.

### S09 ? VS Code primary authoring reference

URL: https://code.visualstudio.com/docs/agents/reference/agent-plugin-reference

Paraphrase: Agent Plugins manifest requires `$schema` and name and supports version/description/author metadata. Client extensions are separate from portable components. Confidence: high. Relevant distinction: host-specific automation templates are not a portable Agent Plugins 1.0 component. Avoid these for this product.

### S10 ? Claude distribution and versioning

URL: https://code.claude.com/docs/en/plugins/create

Paraphrase: `claude --plugin-dir ./plugin` loads a local directory for one session. `/reload-plugins` refreshes edited plugin files. Default layout includes skills and agent directories; new plugins should prefer skills over commands. Confidence: high; runtime untested here.

URL: https://code.claude.com/docs/en/plugins/publish

Paraphrase: Published marketplace distribution supplies installation by name and version updates; folder/zip sharing needs no marketplace but supplies no automatic update channel. Confidence: high. Recommendation: a self-hosted repository marketplace plus downloadable archive gives explicit provenance; do not imply official marketplace acceptance.

### S11 ? Subdirectory distribution and cache scope

URL: https://code.claude.com/docs/en/plugins/marketplace-reference

Paraphrase: In a marketplace entry, a relative source such as `./plugin` resolves from marketplace root. `git-subdir` plugin source takes URL/path/ref/SHA and checks out only that subtree, using partial clone on supporting HTTPS/SSH hosts. Archive source accepts HTTPS URL and SHA-256. Marketplace git clones may contain repository files outside installed plugin subtree; do not equate excluding a file from the wheel with excluding it from a marketplace checkout. Confidence: high for documented fetch behavior; no runtime test. Use an allowlisted release archive or subtree distribution to keep maintainer instructions out of installed plugin content.

### S12 ? AGENTS.md

URL: https://agents.md/

Paraphrase: `AGENTS.md` is ordinary Markdown with setup, testing, conventions and project context; no required fields. Nested nearest instructions specialize subprojects; explicit user instructions take precedence. Confidence: high as format guidance; runtime agents differ. Recommendation: root contract should state evidence freshness, single generated source, tests and accepted-only transforms, and distinguish maintainer workflow from target-repository operations.

### S13 ? Python quality and packaging

URLs:
- https://docs.astral.sh/ruff/configuration/
- https://mypy.readthedocs.io/en/stable/config_file.html
- https://packaging.python.org/en/latest/guides/writing-pyproject-toml/

Paraphrase: Ruff supports common configuration for formatter/linter in pyproject; mypy supports `[tool.mypy]`; Python project metadata/build-system/console scripts belong in pyproject. Confidence: high. Recommendation (project choice): one Ruff toolchain, strict mypy, src layout and console entry point, with the supported Python range verified against available dependencies and CI. Do not copy sample old version pins from third-party skills.

## Actual skill-file survey (evidence, not provider facts)

The following actual upstream skill content was read through raw GitHub URLs. This is inspection, not execution. Shell networking and registry installs were unavailable in this research environment, so installing to a live skills directory was not verified. Do not claim every public skill was exhaustively surveyed: discovery is unbounded and current corpus has no complete authoritative index.

### Official Anthropic plugin-dev skills

- https://github.com/anthropics/claude-plugins-official/blob/main/plugins/plugin-dev/skills/plugin-structure/SKILL.md
- https://github.com/anthropics/claude-plugins-official/blob/main/plugins/plugin-dev/skills/skill-development/SKILL.md
- https://github.com/anthropics/claude-plugins-official/blob/main/plugins/plugin-dev/commands/create-plugin.md

Observed: procedures, progressive references/examples, deterministic helper scripts and validators provide a useful pattern. The structure skill still calls plugin manifest required; S01 calls it optional. Prefer current live docs/validator over this older v0.1.0 skill. User requires deeply detailed procedures: retain complete instructions and realistic examples in generated references, clearly linked by each skill, rather than trimming away necessary evidence.

### Prompt-cache-skills (13 targeted skills inspected)

Base URL: https://raw.githubusercontent.com/OnlyTerp/prompt-cache-skills/main/skills/

Append each path below for the exact file:

| File | Observed topic / useful lead | Adoption decision |
|---|---|---|
| `cline-openai-cache-key/SKILL.md` | Stable task-derived key, wire verification; claims Chat Completions key invalid and key guarantees same pod | Reject unsupported provider claims; independently verify key API and routing |
| `cline-pin-timestamp/SKILL.md` | Detect changing time in prefix; pin at task start | Useful finding; not auto-safe: pinning changes time semantics |
| `cline-fix-volatile-msg/SKILL.md` | Retracts old volatile-message fix after rolling read/write ladder and monorepo changes | Important adversarial lead: do not remove newest write point blindly |
| `roo-fix-volatile-msg/SKILL.md` | Same ladder correction; model-specific block budgets | Re-verify against actual upstream source and current provider docs |
| `roo-bedrock-custom-arn/SKILL.md` | Declared supports-cache with missing cacheable fields | Wrapper metadata audit lead; no broad ARN inference without proof |
| `continue-fix-volatile-msg/SKILL.md` | Retracts harmful rolling-marker patch | Re-verify current caller path and source comments |
| `continue-enable-defaults/SKILL.md` | Default config claims; illustrative diff is no-op | Do not adopt code or claim; demonstrates need to resolve runtime defaults |
| `continue-gemini-explicit/SKILL.md` | Cache object reuse; chars/4 threshold heuristic, no expiry renewal, claims strictly better | Reject unsafe universal economics and heuristic gating; use actual token count/expiry/cost |
| `opencode-detect-openai-compat/SKILL.md` | Underlying route differs from adapter protocol | Useful lead; do not infer capabilities solely from substring model names |
| `opencode-bedrock-doc-blocks/SKILL.md` | Attachment cache-point placement errors | Verify model/API-specific cacheability; blanket skipping may discard valid caches |
| `opencode-mistral-cache-key/SKILL.md` | Claims no key means never hits | Reject until provider primary verification; key is not universal enablement |
| `aider-1h-ttl/SKILL.md` | Longer TTL versus paid keep-alive tradeoff | Recompute per tariff/reuse; old beta/header assumptions not authoritative |
| `aider-cache-default-on/SKILL.md` | Defaults influence adoption | Never silently change paid/cache/privacy policy without review |

Confidence: high about inspected file content; provider and upstream behavior claims are unverified here. Mutable main content and cached snapshots can disagree. Re-check exact commit before any patch.

### Other actual skills inspected

- https://raw.githubusercontent.com/doublewordai/doubleword-skill/main/SKILL.md ? official vendor skill v3; live-doc-first discovery, explicit key readiness and safe upload steps worth adopting as structure. Prompt cache mechanics stay with provider track. GitHub rendered preview and raw version differed, so prefer raw pinned revisions and record hashes; never assume one display is current.
- https://raw.githubusercontent.com/github/awesome-copilot/main/skills/python-mcp-server-generator/SKILL.md ? current typed tools/in-memory test workflow; domain-specific SDK APIs not applicable to this package. Adopt tests/typing principle, not extra MCP server architecture.
- https://github.com/github/awesome-copilot/blob/main/skills/github-copilot-starter/SKILL.md ? simple project tooling advice; examples include old Python/linter pins. Adopt repository-specific conventions, not those version choices.

## Risks and verification procedure

1. Generate portable skill content and platform adapters from a shared structured source; generated-content check must compare outputs and fail on edits or missing claim IDs/sources.
2. Use `plugin/` as containment boundary. Archive allowlist excludes maintainer/, credentials, local traces and private prompts. Confirm archive tree before publishing.
3. Run Claude validator on the subtree and skill frontmatter validation. A passing JSON parser is not proof the client loaded a skill.
4. In fresh Claude session with `--plugin-dir`, invoke audit/review/apply and check CLI artifacts; test no edits during audit and accepted subset only during apply.
5. In Copilot CLI, install local subtree, list it, invoke workflow and confirm skills/agents loaded from the expected location. Add a VS Code manual smoke-test matrix if not executable in CI. Do not state unsupported hosts tested.
6. Keep audit tools narrow. Any shell-capable agent can write; package must enforce read-only audit and transformations need a validated decisions artifact.
7. Reports/decisions are untrusted inputs. Never interpolate target paths, prompt text or decision question text into shell commands.
8. Pin releases by commit/tag and record observed client versions. Automated checks should re-fetch specification source references without automatically executing downloaded skills.

## Contradictions to log

- Official plugin-dev structure SKILL says manifest required; current live manifest reference says optional. Resolution: current doc and authoritative validator win; ship explicit manifest anyway for metadata.
- Some caching skill names/older instructions classified rolling newest-message markers as a bug; updated actual skills retract that fix after source/wire investigation. Resolution: do not classify volatility alone as proof marker placement is wrong; model multi-turn reads/writes.
- Third-party Continue enable-defaults example has identical before/after fallback expression, conflicting with its stated purpose. Resolution: inspect runtime config/source and require non-no-op tests; no claim accepted.
- Doubleword rendered GitHub page snapshot differed from raw current SKILL version. Resolution: use immutable content/version hashes when producing deliverables.

## Open leads / stop condition / handoff

- L-R07-01 high: live-install validation across Claude Code, Copilot CLI and VS Code; dependent on build and installed tools/network.
- L-R07-02 high: whether direct Copilot subtree fetch physically excludes sibling maintainer files; source says subtree install, not complete fetch/storage isolation. Prefer archive whitelist where guarantee matters.
- L-R07-03 medium: official VS Code Diagnose Prompt Caching page linked from authoring docs; assign source implementation/measurement researcher.
- L-R07-04 medium: Agent Plugins 1.1 versus 1.0 latest cross-client support. Choose 1.0 portable baseline absent a needed 1.1 feature; reverify support during release.
- L-R07-05 dismissed as unbounded: claim to have inspected every skill/plugin in public ecosystems. Publish search scope and exact inspected list instead; absence of authoritative complete registry prevents exhaustive proof.

Completion summary: exact current packaging and distribution contracts researched, dual-manifest shared-skill proposal produced, 13 targeted caching skills plus official authoring/quality examples inspected, contradictions and install limitations recorded. Lead should add task state in review and these leads to shared files. No product code, manifest, external installs, commits or shared coordination rewrites performed.
