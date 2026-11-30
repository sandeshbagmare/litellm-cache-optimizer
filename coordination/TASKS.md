# Task board

ID | Title | Owner | State | Dependencies | Output
---|---|---|---|---|---
R01 | Anthropic | /root/anthropic | in progress | bootstrap | knowledge/notes/R01-*.md
R02 | OpenAI | /root/openai | in progress | bootstrap | knowledge/notes/R02-*.md
R03 | Google Gemini Vertex | /root/google | in progress | bootstrap | knowledge/notes/R03-*.md
R04 | Bedrock Azure | /root/cloud | in progress | bootstrap | knowledge/notes/R04-*.md
R05 | Other providers | /root/other_providers | in progress | bootstrap | knowledge/notes/R05-*.md
R06 | LiteLLM source issues | /root/litellm | in progress | bootstrap | knowledge/notes/R06-*.md
R07 | Agent ecosystem packaging | /root/packaging | in progress | bootstrap | knowledge/notes/R07-*.md
R08 | Measurement methods | /root/measurement | in progress | bootstrap | knowledge/notes/R08-*.md
R09 | Coding agent sources | /root/oss_agents | in progress | bootstrap | knowledge/notes/R09-*.md
R10 | Academic and serving caches | /root/papers | in progress | bootstrap | knowledge/notes/R10-*.md
R11 | Independent adversarial semantics | /root/adversarial | in progress | bootstrap | knowledge/notes/R11-*.md
R12 | Safety static analysis adjacent caches | /root/architecture | in progress | bootstrap | knowledge/notes/R12-*.md
R10b | SGLang source deep read | /root/papers/sglang_source | in progress | R10 | knowledge/notes/R10b-sglang-source.md
R13 | Runtime source verification addendum | /root/runtime_verification | in progress | bootstrap | knowledge/notes/R13-runtime-verification.md
R14 | Maintainer refresh addendum | /root/maintainer | in progress | bootstrap | knowledge/notes/R14-maintainer.md
B13 | Shipped skill and agent verification + report outcomes | unassigned | queued | exploration | pending
B14 | Maintainer-only monthly refresh and Actions staleness | unassigned | queued | exploration | pending
R16 | Usage registry edge cases | /root/measurement | in progress | wave1 | knowledge/notes/R16-*.md
R17 | Gateway callback transports | /root/litellm | in progress | wave1 | knowledge/notes/R17-*.md
R18 | Dashboard metric semantics | /root/maintainer | in progress | wave1 | knowledge/notes/R18-*.md
R19 | Prefix regression snapshots | /root/architecture | in progress | wave1 | knowledge/notes/R19-*.md
R20 | Quality evaluation methods | /root/papers | in progress | wave1 | knowledge/notes/R20-*.md
R21 | Provider routing catalogue | /root/other_providers | in progress | wave1 | knowledge/notes/R21-*.md
R22 | Observability privacy threat model | /root/adversarial | in progress | wave1 | knowledge/notes/R22-*.md
R23 | Fresh Google fact check | /root/google | in progress | wave1 | knowledge/notes/R23-*.md
R24 | Fresh OpenAI Anthropic fact check | /root/cloud | in progress | wave1 | knowledge/notes/R24-*.md
R25 | Observability prior art | /root/oss_agents | in progress | wave1 | knowledge/notes/R25-*.md
R26 | Plugin and regression skill tests | /root/packaging | in progress | wave1 | knowledge/notes/R26-*.md
R27 | Runtime evidence saturation | /root/runtime_verification | in progress | wave1 | knowledge/notes/R27-*.md
B15 | Observability gateway callback dashboard | unassigned | queued | exploration | pending
B16 | Prefix and quality regression suite | unassigned | queued | exploration | pending
B17 | Existing-convention optimization guard tests | unassigned | queued | exploration | pending
F01 | Fresh final independent sweep final_semantics | /root/final_semantics | in progress | wave2+sweeps | knowledge/notes/F01-*.md
F02 | Fresh final independent sweep final_usage | /root/final_usage | in progress | wave2+sweeps | knowledge/notes/F02-*.md
F03 | Fresh final independent sweep final_transport | /root/final_transport | in progress | wave2+sweeps | knowledge/notes/F03-*.md
F04 | Fresh final independent sweep final_security | /root/final_security | in progress | wave2+sweeps | knowledge/notes/F04-*.md
F05 | Fresh final independent sweep final_quality | /root/final_quality | in progress | wave2+sweeps | knowledge/notes/F05-*.md
F06 | Fresh final independent sweep final_packaging | /root/final_packaging | in progress | wave2+sweeps | knowledge/notes/F06-*.md
F07 | Fresh final independent sweep final_literature | /root/final_literature | in progress | wave2+sweeps | knowledge/notes/F07-*.md
F08 | Fresh final independent sweep final_flows | /root/final_flows | in progress | wave2+sweeps | knowledge/notes/F08-*.md
F09 | Fresh final independent sweep final_refresh | /root/final_refresh | in progress | wave2+sweeps | knowledge/notes/F09-*.md
F10 | Fresh final independent sweep final_dash | /root/final_dash | in progress | wave2+sweeps | knowledge/notes/F10-*.md
F11 | Fresh final independent sweep final_evidence | /root/final_evidence | in progress | wave2+sweeps | knowledge/notes/F11-*.md
F12 | Fresh final independent sweep final_acceptance | /root/final_acceptance | in progress | wave2+sweeps | knowledge/notes/F12-*.md

## Build task supersession
Old B13-B17 placeholder labels superseded by IMPLEMENTATION_PLAN.md identifiers below. All R/S/F research rows are reviewed complete; F03/F07/F11 refinements integrated.

B02 | sourced capabilities | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B02.md
B03 | read-only static scanner | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B03.md
B04 | accepted-only AST transformations and rollback | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B04.md
B05 | offline HTML review/results plus per-run claim verification | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B05.md
B06 | extensible usage normalization registry | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B06.md
B07 | bounded SQLite observer and real optional LiteLLM callback | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B07.md
B08 | local HTML dashboard and Prometheus exporter | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B08.md
B09 | trusted local transparent streaming HTTP relay | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B09.md
B10 | exact declared-prefix and paired quality regression helpers | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B10.md
B11 | source/config routing and integration detection | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B11.md
B12 | one-command reproducible synthetic benchmark and opt-in live harness | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B12.md
B13 | generated end-user plugin, docs site, role adapters and conformance | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B13.md
B14 | maintainer-only twelve-agent refresh, staleness workflow and issue creation | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B14.md
B15 | standard-library in-tree PEP517 backend | lead-assigned owner | in progress | gate57f1e46 | coordination/reports/B15.md

## Final implementation gate
Historical tables above are superseded by IMPLEMENTATION_PLAN.md IDs. Research R/S/F reviews complete; B01-B15 implementation and independent scope reviews complete. Root local gate722passed0failed6skipped; see VALIDATION.md/json. Public push, remoteCI and Pages are pending root publication.

Public closure: hosted code2983385 fullCI run46234943748 passes bothPythonversions; Pages46234943751 succeeds; anonymousHTTP200/byteparity rootverified. B16 security/hostreviews recorded in REVIEW-SECURITY.md and REVIEW-HOST-DOCS.md. No implementation tasks pending; deliberate unverified live/hostscope remains in VALIDATION.

## User-requested verification and research follow-up (2026-11-29)
Lead /root claims full claim review, live Pages/link/coverage verification, public all-technique report, canonical factual corrections if supported, and publication. Refresh board maintainer/runs/2026-11-29; twelve actual independent research workers plus focused site verification. Preserve previous evidence; advance no successful-refresh marker unless its full gate passes.


2026-11-29T09:36:45.199800+00:00 D01 documentation layout | /root | in progress | pinned LangChain shell; complete content preservation | coordination/plans/2026-11-29-documentation-layout.md

PBR01 five public agent repository cache checks | /root/public_repo_benchmarks | in progress | native subagents, real request paths, no available provider API; root publishes honest benchmark page | benchmarks/public-repos/

SEO01 install pinned Claude SEO skill, full before audit, safe SEO fixes, after audit/publication | /root (seo_install owns install) | in progress | GitHub Pages only; visible copy/facts/design frozen; external-only limits disclosed | artifacts/seo/

## Final closure (2026-11-29)

D01 | Documentation shell and preservation | /root | complete | Generated shell, responsive QA, and independent content parity | artifacts/langchain-redesign/content/after-seo.json
PBR01 | Five public repository benchmark cases | /root/public_repo_benchmarks | complete | Offline request-boundary evidence; provider/cache/quality fields remain null | benchmarks/public-repos/REPORT.md
SEO01 | GitHub Pages technical/content/schema/AI-search audit | /root | complete | Before/after audit, metadata, JSON-LD, sitemap, robots/llms discovery, social tags | artifacts/seo/after/AFTER-AUDIT.md

## Deep dive program: open-source agent prompt caching (2026-11-29)

DD00 | Program bootstrap, source inventory, and coordination | /root | complete (bounded scope) | Existing research and published site remain authoritative baseline | coordination/DEEP-DIVE-PLAN.md
DD01 | Evidence-based repository selection and activity/licence matrix | /root/repository_matrix | complete (bounded scope) | DD00 | knowledge/deep-dive/repository-selection.md
DD02 | Cline source/history/tests deep dive | /root/repo_cline | complete (bounded scope) | DD00 | knowledge/deep-dive/cline.md
DD03 | Codex CLI source/history/tests deep dive | /root/repo_codex_cli | complete (bounded scope) | DD00 | knowledge/deep-dive/codex-cli.md
DD04 | OpenCode source/history/tests deep dive | /root/repo_opencode | complete (bounded scope) | DD00 | knowledge/deep-dive/opencode.md
DD05 | Aider source/history/tests deep dive | /root/repo_aider | complete (bounded scope) | DD00 | knowledge/deep-dive/aider.md
DD06 | Continue source/history/tests deep dive | /root/repo_continue | complete (bounded scope) | DD00 | knowledge/deep-dive/continue.md
DD07 | Roo Code source/history/tests deep dive | /root/repo_roo | complete (bounded scope) | DD00 | knowledge/deep-dive/roo-code.md
DD08 | Kilo Code source/history/tests deep dive | /root/repo_kilo | complete (bounded scope) | DD00 | knowledge/deep-dive/kilo.md
DD09 | Goose source/history/tests deep dive | /root/goose_review | complete (bounded scope) | DD00 | knowledge/deep-dive/goose.md
DD10 | OpenHands source/history/tests deep dive | /root/openhands_review/openhands_source_review | complete (bounded scope) | DD00 | knowledge/deep-dive/openhands.md
DD11 | Gemini CLI source/history/tests deep dive | /root/repo_gemini_cli | complete (bounded scope) | DD00 | knowledge/deep-dive/gemini-cli.md
DD12 | Crush source/history/tests deep dive | /root/repo_crush | complete (bounded scope) | DD00 | knowledge/deep-dive/crush.md
DD13 | LiteLLM source/history/tests deep dive | /root/continue_litellm_notes | complete (bounded scope) | DD00 | knowledge/deep-dive/litellm.md
DD14 | OpenAI Agents/LangChain/LlamaIndex framework comparison | /root/frameworks_local_fallback | complete (bounded scope) | DD00 | knowledge/deep-dive/frameworks.md
DD15 | Prefix stability analyzer and CI command | /root | complete (bounded scope) | DD00 | src/cacheopt/prefix.py, tests/test_prefix.py
DD16 | Cache invalidation map and provider matrix | /root/invalidation_research/provider_docs | complete (bounded scope) | DD00 | knowledge/deep-dive/invalidation.md
DD17 | Head-to-head mock-provider benchmark and economics | /root/head_to_head_benchmark | complete (bounded scope) | DD00 | knowledge/deep-dive/head-to-head.md
DD18 | Parallelism, routing, gateways, MCP, self-hosted serving | /root/serving_research | complete (bounded scope) | DD00 | knowledge/deep-dive/serving.md
DD19 | Security, privacy, quality, observability, diagnostics | /root/safety_research | complete (bounded scope) | DD00 | knowledge/deep-dive/safety-observability.md
DD20 | Skills/plugins ecosystem inventory and review | /root/ecosystem_inventory | complete (bounded scope) | DD00 | knowledge/deep-dive/skills-ecosystem.md
DD21 | Saturation/reverse-source audit and newcomer sufficiency | /root/source_saturation_audit | complete (bounded scope) | DD00 | knowledge/deep-dive/audit.md
DD22 | Cross-cutting docs, matrix, catalogue, adoption plan | /root | complete (bounded scope) | DD01-DD21 | knowledge/deep-dive/cross-cutting.md
DD23 | Upstream draft issues and monthly maintainer refresh integration | /root/upstream_refresh_drafts | complete (bounded scope) | DD01-DD21 | upstream/, maintainer/

Deep-dive publication closure: remote commit `87d11f9` confirmed. Project checks `46312259872` passed on Python 3.11 and 3.14; Pages `46312259876` succeeded. Anonymous GETs verified exact bytes for 28 changed served files, closed two source 404s and retrieved all eight targeted rate-limit retries with HTTP 200. DD00-DD23 are complete within their stated source, draft, diagnostic and publication boundaries. This editorial closure retains those receipts. No completed research or experiment was restarted; provider and native-host limitations remain explicit, and full monthly-refresh success stays null.

## Real inference measurement and IDE-page visibility follow-up

MEAS01 | Measure genuine local cold/warm cache behavior and answer quality | /root | complete: bounded local study | 87 retained requests; corrected method valid, quality fails | benchmarks/local-inference/
MEAS02 | Inspect local runtime, model and hardware capability | /root/local_inference_recon | complete | Read-only preflight; portable setup subsequently validated | coordination/reports/MEAS-recon.md
MEAS03 | Review a real-model measurement design | /root/measurement_harness_review | complete | Native timing/counter boundaries and quality requirements | coordination/reviews/MEAS01-protocol.md
IDE01 | Make OpenCode and other agent/IDE caching reviews visible | /root/ide_page_visibility | complete (bounded local scope) | Source generator and focused navigation tests; preserve article contents | maintainer/generate.py

MEAS04 | Implement minimal native streaming measurement harness | /root/measurement_harness_review | complete | 20 parser/transport/summary tests; executed runner SHA bound | benchmarks/local-inference/run.py

MEAS05 | Independently review protocol and actual results | /root/local_inference_recon | complete | Corrected controls, paired hashes, arithmetic and failed quality verified | coordination/reviews/MEAS01-protocol.md
IDE02 | Independent navigation and mobile fix review | /root/source_saturation_audit | complete (bounded local scope) | Scoped source diff and recorded browser outcomes | coordination/reviews/IDE02-review.md

MEAS06 | Bind public measurement exports to original captures | /root/measurement_harness_review | complete | Three static tests reconstruct all four raw capture hashes | tests/test_local_inference.py

MEAS07 | Review measured-results page and publication boundaries | /root/local_inference_recon | complete | Reviewed note digest e846c790; numerical and scope corrections closed | coordination/reviews/MEAS07-page.md
MEAS08 | Verify and publish the combined release | /root | local gates complete; hosted verification follows commit | 837 passed, 6 skipped; build/lint/type/parity passed | artifacts/real-inference/publication.json

MEAS09 | Inspect new results page and deployed navigation | /root/ide_page_visibility | local QA complete; deployed check follows commit | Only new page and changed deployment checked | coordination/reviews/MEAS09-site.md
