# Installation and host validation

The Python CLI and instruction subtree are separate deliverables. Install the Python project
in an explicitly selected environment; optional LiteLLM is only needed for that integration.
The plugin is self-contained: copy/distribute the entire `plugin/` subtree, including references.
Never install only a SKILL.md and discard its local references.

## Sourced host layouts

The portable root `plugin.json` uses Agent Plugins 1.0. Claude metadata is at
`.claude-plugin/plugin.json`; skills share `skills/cacheopt-*/SKILL.md`. The package includes
four Claude role adapters under `agents/` and four Copilot role adapters under
`com.github.copilot/agents/`.
These layouts follow the dated sources below, not an assertion that every host was tested.

- [Agent Plugins schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json): version 1.0 fields.
- [Claude manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference): manifest, default paths and strict validation.
- [Claude skills reference](https://code.claude.com/docs/en/skills): Choose where skills load; How a skill gets its command name.
- [Copilot CLI plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference): installation, components and loading precedence.
- [OpenAI plugin packaging](https://developers.openai.com/plugins/build/plugins): Plugin structure; Create a plugin manually.
- [OpenAI skills guide](https://developers.openai.com/plugins/build/skills): Create a skill; Define the workflow boundary.
- [Agent Skills specification](https://agentskills.io/specification): frontmatter, names and bundled references.

Stored source as-of: 2026-11-29. Recheck these exact sections before host configuration.
For Claude, run `claude plugin validate ./plugin --strict`, then load the local plugin using
the current client's documented local-plugin option. For Copilot CLI, verify the documented
local path install command before running `copilot plugin install ./plugin`, then inspect
`copilot plugin list`. Record actual client versions, validation output and resolved paths.

## Resolve identity, not just installation

In a clean disposable Claude profile invoke `/litellm-cache-optimizer:cacheopt-audit`
and inspect the loaded content digest/path
where exposed. In a second disposable profile add a deliberately same-named project/personal
component and check precedence. Product-prefixed names reduce collisions but do not prevent them.
Do not overwrite real user configuration to force our component to win. If the host cannot
show loaded identity, report installation present but execution identity unverified.

On supported OpenAI plugin surfaces, the existing root `plugin.json` is the portable entry
point and the fixed skills/ directory identifies bundled skills. A separate
`.codex-plugin/plugin.json` is an optional compatibility fallback for OpenAI-specific settings;
the existing portable package needs no additional manifest for this documented route.
Actual Codex loading and execution remain unverified here. Follow the host's current sources,
preserve bundled references and record actual host/version results. Generic YAML/JSON checks
are not installed-host tests.

## Portable entry points

Use cacheopt-optimize for an end-to-end request, cacheopt-audit for a read-only audit,
cacheopt-review for decisions, cacheopt-apply for accepted supported changes,
cacheopt-provider-caching for native controls, cacheopt-wrappers for route passthrough,
cacheopt-observe for callback/relay measurements, cacheopt-regression for exact prefixes,
cacheopt-quality for behavior gates, and cacheopt-measure for paired trials.
Every entry starts with its current-source assessment; never infer a successful fact check
from installation, a valid URL, matching content digest or a successful page fetch.

## Optional local Claude catalog from the source checkout

The repository root contains `.claude-plugin/marketplace.json`, whose entry resolves
`./plugin` relative to the repository root. This catalog is separate from the standalone
plugin subtree. From a complete source checkout, the documented local loop is:

```sh
claude plugin validate . --strict --json
claude plugin marketplace add .
claude plugin install litellm-cache-optimizer@litellm-cache-optimizer-local
claude plugin list
claude plugin details litellm-cache-optimizer
```

Marketplace add/install changes the selected client's settings; choose the intended profile,
or an isolated disposable profile for acceptance tests. Listing alone does not prove the
intended skill instructions ran. No remote marketplace or published install URL is implied.

Sources semantically rechecked 2026-11-29:
[Claude marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference),
Marketplace file / Top-level fields / Relative source, and
[create a marketplace](https://code.claude.com/docs/en/plugins/create-marketplace), local test loop.
Reverify these current sections before changing host configuration.
