# DD23: monthly maintainer follow-up

Prepared **2026-11-30 (Asia/Kolkata)**. This is a concrete integration checklist for the next maintainer research run, using the existing [refresh procedure](../../maintainer/REFRESH.md), [maintainer-only skill](../../maintainer/refresh/SKILL.md), [source allowlist](../../maintainer/sources.json), [claim registry](../claims.json) and reviewed-note publication path. **It does not implement or execute a monthly refresh.** No canonical claim, baseline, state marker, installed skill, generated page or workflow is changed by this note.

Evidence comes from the dated deep-dive notes linked below and local inspection of `maintainer/refresh.py`, `staleness.py`, `generate.py`, the prior run report and `maintainer/state.json` on 2026-11-30. Confidence is high for that local architecture and for what the source notes record; this handoff is not an independent re-execution of their experiments or a fresh verification of every upstream claim. Provider usage, cost, inference latency and answer quality remain unmeasured.

## Preserve the existing refresh contract

Resume prepared runs rather than overwriting their boards. A new full run still uses `python -m maintainer.refresh prepare --root . --run maintainer/runs/YYYY-MM-DD` with the actual UTC date, twelve real concurrent starting workers, fresh independent review and the existing result/report schemas. Add work to those areas; do not replace research with HTTP workers or invent a second refresh scheduler. The earlier [2026-11-29 report](../../maintainer/runs/2026-11-29/summary.md) explicitly retained an unverified assertion and was partial. `last_successful_refresh` is still null in the inspected state; DD23 must not advance it.

The scheduled staleness probe only detects transport/body drift and opens triage. It neither verifies the source claims nor proves that an unchanged immutable commit is still the upstream implementation. Preserve the allowlisted HTTPS/no-redirect/token isolation boundaries. Add a source to `sources.json` only through the existing claim-backed review path; store noncanonical repository observations in dated source notes and run reports rather than inventing provider claim IDs or bypassing the validator.

## Add the deep-dive source pins to the research inventory

The following is a **starting register inherited from notes retrieved 2026-11-30**, not a claim that every pin is the latest release or that all candidates were covered. Each linked note contains the primary permalinks and its confidence/limitations. Record old and new revision, canonical remote/branch, release/package mapping, retrieval method/date, exact file locators/digests and source-origin freshness on the next pass. Keep a source HEAD separate from a published or installed package version.

| Review | Recorded upstream revision | Monthly comparison focus |
|---|---|---|
| [Cline](cline.md) | `d92f9393acec3f7f6d8b2bdf59f2c7e1d23ccb87` | SDK checkpoint selection, tool-result wire tests and #15167/#15174 state. |
| [Codex CLI](codex-cli.md) | `4999d8167b3c3c3204e3fd2c32779740952c5e9c` | Prompt construction, history/settings changes, native key/options and catalog-cache distinction. |
| [OpenCode](opencode.md) | `684a894cfa95618a117b90fb92ea8b482f49a9d8` | Shared manual/automatic marker budget, provider lowering and V1/V2 report scope. |
| [Aider](aider.md) | `5dc9490bb35f9729ef2c95d00a19ccd30c26339c` | Checkpoint construction, warming policy and activity/release evidence; an old commit alone is not archive evidence. |
| [Continue](continue.md) | `5522c6f44ca0ac3528b37244818fbfa39b5af470` | Two Anthropic paths, six-marker fixture, mixed content and input nonmutation. |
| [Roo Code](roo-code.md) | `b867ec9145750d0ae1ff7f02d35406e9bf2a0b16` | Archived reference, provider-specific markers and persisted checkpoint positions. |
| [Kilo](kilo.md) | `a070c104494e3fec0ad40bddbfccbfe45e828873` | Environment/approval exclusions, route-specific tail placement and key opt-out. |
| [Goose](goose.md) | `c546eaa1cd02696e4cd628e203df51429e158175` | Resolve `block/goose` to `aaif-goose/goose`; shared provider-type lowering and history completeness. |
| [Gemini CLI](gemini-cli.md) | `60f8082b14ffa7f10b608270232f3f57b5abbec8` | Retry suffix placement, cache-availability scope and absent-usage zero defaults. |
| [Crush](crush.md) | `1885fe612321930f3220061e6e4d2d09274cfe88` | Fantasy dependency pin, provider-option survival, license and UI-cache distinction. |
| [LiteLLM](litellm.md) | `505f16fe8c6c6bb01ac64bd330b7c816ddcb7aab` | Final transport census, normalized input basis, affinity and open/closed issue provenance. |
| [OpenAI Agents SDK](frameworks.md) | `cecd9eb2152c5b1d617bacb7cedbec726cf7ab45` | Native settings versus LiteLLM extension passthrough; run/session key policy. |
| [LangChain / LangGraph](frameworks.md) | `fbe26955936c0af7c0c5616ca62ebbbf0f0de216` / `3e3dbd42c5329dd404669ccd923c005c814bee3a` | Independently versioned integrations, middleware and final provider conversion. |
| [LlamaIndex](frameworks.md) | `40d4f79eb9d8f68430692d0cc156483ca2d7f4f6` | Adapter-specific CachePoint support, whole-request census and convenience usage. |

Retain multiple reviewed pins when their scopes differ: [invalidation](invalidation.md) used Crush `3141f4fcb66aae1bf184e5b50bf5ed82c4d757f9` and Fantasy `b6c54ab7a0cfb7c2e81bbafd66b61f4ee4783d88`, while the separate Crush note uses the revision above. Reconcile the difference through a source diff; do not silently rewrite a citation to a newer SHA. The original OpenHands invalidation example is a UI type/fixture surface. The completed [OpenHands review](openhands.md) separately pins aligned SDK `v1.64.1` at `5f1430ebbec30747efe0d0e5e041fb7be36d782e` and traces selected formatting and option code. The complete deployed conversion path and Canvas backend adoption remain unverified. SGLang source is now pinned at `f1016500efcd0f67f5be80ff87bdede6a4025447` in [serving](serving.md); rolling vLLM documentation and third-party skill surveys retain their stated version/license limits.

## Archive, ownership and license drift

Assign this check within the coding-agent research area, independently reviewed by the adversarial area. Retrieve primary repository metadata and root plus applicable subdirectory LICENSE/NOTICE at both old/new revisions. Record archived/read-only/renamed/transferred status and observed date separately from last-commit age. Keep old source pins accessible as historical evidence when a project is archived; do not present them as maintained integrations or create an issue on a read-only repository.

The [Roo note](roo-code.md) records archival on May 15, 2026. The [Goose note](goose.md) records a canonical-remote redirect. The [Crush note](crush.md) records FSL-1.1-MIT with future MIT terms, so do not flatten it to a current MIT/open-source reuse assertion. The [LiteLLM note](litellm.md) distinguishes root MIT scope from its separately licensed enterprise directory; the [Codex note](codex-cli.md) records a separate NOTICE. These are dated source observations, not legal clearance. Missing license evidence in the [external skill survey](skills-ecosystem.md) remains a reuse blocker; do not copy code/prose or install a discovered skill merely because its name is relevant.

## Concrete work within the existing twelve areas

| Existing research area | Added checks and required evidence |
|---|---|
| Anthropic, OpenAI, Google, Bedrock, Azure, other providers | Reassess the provider/API/model-scoped rows in the invalidation map against current official contracts: marker/order/minimum rules, expiry versus renewal, explicit-resource deletion/update, lookup contradictions, keys and diagnostic eligibility. Preserve unresolved conflicts. Assign all applicable direct/transitive canonical claims, including `ANTHROPIC_MARKERS`, `ANTHROPIC_ORDER`, `ANTHROPIC_AUTOMATIC`, `OPENAI_MARKERS`, `OPENAI_MODES`, `OPENAI_KEY_SCOPE` and provider-specific usage/TTL claims. |
| LiteLLM source/releases | Compare endpoint-conditional preservation, injection census, role/index handling, usage normalization and per-attempt affinity. Pin installed dependencies for any executed transport fixture. Treat inspection of tests as inspection until their command/result is retained. |
| LiteLLM issues | Recheck lifecycle, linked PR merge state and actual fix commit/release for the [upstream disposition ledger](../../upstream/deep-dive-drafts.md). A closed issue or unmerged PR is not proof of a deployed fix. Record duplicate/dismissal reasons as well as new leads. |
| Coding-agent source | Refresh the register above, archive/license status, final converters, lockfiles, prompt/history/tool mutation and framework passthrough. Retain the exact changed source range rather than assuming similarly named helpers are equivalent. |
| Papers / serving | Pin the deployed vLLM/SGLang engine and route, then separate prefix-key compatibility, resident KV, eviction, worker affinity and response caches. Source algorithms do not become hosted-provider controls. |
| Practitioner leads | Follow any new report to primary source and a bounded reproduction. Reassess mutable skill examples; record why unlicensed, duplicate, unsupported or unexecuted proposals were not adopted. |
| Independent adversarial verification | Re-run changed/high-impact fixtures with distinct assessment/review actors: Continue whole-body count, wrapper final-body survival, malformed/missing usage, tool-only loops, compaction, permissions and changed dependencies. Keep privacy/quality invariants independent of cache ratios. |

For each result use the existing assertion, scope, outcome, actor, distinct reviewer, primary URL, focused locator/evidence, dates, revision/digest, confidence and limitation fields. Supplement the run's existing report sections with repository/pin/license changes, issue dispositions and experiment receipts. An unavailable source or unattempted applicable claim stays in the denominator and leaves the full refresh incomplete.

## Two different invalidation workflows

**Knowledge and accepted plans:** when evidence changes, identify every affected claim and direct/transitive technique, procedure, adapter and accepted proposal. Update the canonical inputs first; invalidate affected verification/acceptance and obtain fresh review even if application source hashes stayed the same. For published deep-dive prose, the lead must obtain independent review of the final UTF-8/LF note text and update its review digest before generation. A digest only binds reviewed bytes; it does not prove provider behavior or source truth. Retain old notes/reports rather than overwriting history.

**Runtime caches:** use the [invalidation map](invalidation.md) to label application-prefix divergence, provider matching/expiry/resource lifecycle, local KV residence and response-cache invalidation separately. For a changed instruction, tool, permission, history summary, media, route or model, retain correctness and inspect the final serialized request. Marker removal, a new key, a cold mock partition or a missing read counter does not prove that a provider entry was purged. Unknown usage remains unknown; routing affinity and UI caching must not enter the provider-hit numerator.

## Preserve and refresh mock economics honestly

When its protocol, fixtures or source dependencies change, re-run the document harness in [DD17 head-to-head](head-to-head.md) with its network denial. Otherwise retain the completed experiment and verify its receipt instead of repeating it. Retain the generated JSON, exact command, Python version, source-file hashes, deterministic payload digest and assertion count in the dated run's experiment evidence. The original receipt records eight arms, 160 paired fixture cases, 358 assertions and zero provider calls; its payload SHA-256 is `b18a7933277eb0ba90fbaf096c0b5aa719eb9bde158517094d0862c2c872e31b`. These are recorded results, not a new DD23 run. Unexpected drift requires explanation, not merely a new golden digest.

Keep mock tariffs/units separate from dated provider prices and native tokenizer counts. Recheck cold writes, disjoint input buckets, input-only cost arithmetic, output/storage/warming/retry exclusions, per-partition state and the independent negative quality controls. DD17 models no TTL, eviction, capacity or concurrent write readiness; those remain proposed extensions. Its stable-first 67.4% illustrative input reduction and dynamic-first 20% increase cannot become measured provider savings, agent rankings or latency claims. Recompute break-even only under explicit rates and all relevant cost categories.

Any live comparison is a separate authorized experiment with pinned model/deployment/API/SDK, spend/call bounds, captured native usage provenance, explicit cold/warm limitations and paired task-quality evidence. Keep unavailable invoice cost, inference latency, provider reads/writes and production quality null. Do not replace those nulls with mock outputs or elapsed local interpreter time.

## Closure through existing tools

The lead updates canonical knowledge and reviewed-note digests, regenerates with `python -m maintainer.generate --root .`, then runs the checks in REFRESH.md, including generation parity, full pytest, strict typing, Ruff, build, archive exclusion and fresh skill execution. Confirm source/publication links and rendered changed pages through the existing site workflow; no hand-edited generated facts or second knowledge base. Use real hashed reports and wheel/sdist/plugin artifacts in the existing result schema. Run `python -m maintainer.refresh finish` only after its complete gates are satisfied, then regenerate and recheck freshness banners as documented. A partial run preserves the prior success marker and reports its remaining blockers.
