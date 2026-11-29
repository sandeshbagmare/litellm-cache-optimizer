# DD21/DD22 newcomer and generated-page review

Reviewed **2026-11-30 (Asia/Kolkata)** by `/root/newcomer_visual_qa`.

**Final verdict: PASS within the declared local review scope. Newcomer content is sufficient within its source/offline boundaries, and V1 is resolved through the scoped table correction and incremental confirmation below.** No implementation, generated document, manifest, benchmark, dependency, provider configuration or shared coordination file was changed by this reviewer. Only this report and ignored QA artifacts were written.

## Material finding

### V1 (resolved): dense deep-dive tables break ordinary words and numeric values

At the initial review, the existing reading column constrained the DD17 11-column executed-results table to **702 px at a 1440 px desktop viewport** and **560 px at both 390 px and 320 px mobile viewports**. Its desktop header cells were only 45–88 px wide and 114 px high. Mobile header cells were 41–63 px wide and 181 px high. The inherited `overflow-wrap:anywhere` permitted internal breaks in the labels and values rather than preserving readable column widths inside the existing scroll container.

Observed examples in the rendered page:

- Desktop: `204,800` breaks as `204,8` / `00`; `0.24576` breaks as `0.2457` / `6`; the `Cache`, `Write units` and `Partitions` headers fragment.
- Mobile: the `Cache` header appears as five vertically stacked letters. Horizontal scrolling works but cannot repair the narrow columns themselves.
- The repository-selection first column is about 65 px wide on mobile and splits `coding` into `codin` / `g`. The invalidation first column is about 61 px wide and splits `Layer` and `Application prefix` into fragments.

**Requested fix:** give the new deep-dive tables readable intrinsic/minimum column widths and retain overflow inside their existing `.table-scroll` wrappers; preserve numeric values on one line. Scope the repair to these new pages and avoid a global layout or copy change. Then inspect the same three affected tables at desktop/mobile. There is no document-wide overflow defect to fix.

Evidence: `artifacts/deep-dive/dd21-visual/head-to-head-1440-table-1-header.png`, `head-to-head-390-table-1-header.png`, `repository-selection-390-table-0-header.png`, `invalidation-390-table.png`, and `focused-report.json`.

## Newcomer sufficiency and contradictions

I read the final available repository-selection, OpenHands, maintainer-follow-up and upstream-draft documents, then the new cross-cutting synthesis. The cross-cutting opening supplies an actionable reading sequence; its adapter matrices, technique checks and accepted/deferred/rejected roadmap make the long source reviews usable without implying that every agent has been modified.

| Newcomer question | Evidence and assessment |
| --- | --- |
| What was compared? | Selection and cross-cutting give disjoint **20 primary repository** cohorts, **17 selected scoped implementations** plus historical/source-available/conditional cases, and the separate SDK supplement yielding 21 source repositories. They explicitly avoid calling these twenty active open-source coding agents. |
| What does OpenHands establish? | The OpenHands review pins Canvas and aligned SDK `v1.64.1`, records sampled prompt/marker/key/retention source behavior, and keeps actual backend adoption and complete deployed conversion unverified. The current selection and synthesis agree. |
| What should I change first? | Cross-cutting begins with exact route/version/source inventory, semantics/privacy boundaries and existing controls, then request-boundary and quality checks; live provider/serving work is deferred to a separate bounded protocol. |
| Is there a confirmed upstream defect or measured saving? | The Continue draft remains a source-function census report with duplicate search, upstream regression execution and final transport left before filing. Wrapper passthrough is held as an unexecuted suspicion. DD17 remains mock arithmetic with no agent ranking or provider/quality claim. |
| How is this kept current? | The maintainer handoff preserves the twelve-area refresh, independent review/digests, existing schemas and null success marker. It separates body drift from claim verification, source pins from installed releases, and knowledge invalidation from runtime-cache lifecycle. |

During the first read, selection and maintainer text still described the OpenHands backend as unpinned. Concurrent source-owner updates resolved this: the current selection acknowledges the aligned SDK supplement, and the current maintainer paragraph explicitly separates that completed sampled source trace from the unverified complete deployed path. This is **resolved**, not an outstanding absence finding. The same maintainer paragraph now acknowledges the pinned SGLang supplement rather than treating every serving source as rolling.

No further material contradiction was found in this assigned document set. This is a newcomer/provenance consistency review, not a fresh independent revalidation of all upstream code, licenses, issue states or provider contracts. Normalized UTF-8/LF SHA-256 identities of the five reviewed inputs are retained in `artifacts/deep-dive/dd21-visual/reviewed-source-hashes.json`; later content changes need scoped review.

## Browser and navigation evidence

Used the preexisting cached Playwright module and Chromium; no package installation or dependency edit. Both QA scripts start an owned temporary loopback-only static server at the project's `/litellm-cache-optimizer/` deployment prefix and close their server/browser in `finally`. Browser contexts deny nonlocal requests. No provider or external model calls were made.

- `node artifacts/deep-dive/dd21-visual-qa.cjs` exited 0. Inspected index, Cline, invalidation, DD17 and repository selection at **1440×1000**, **390×844** and **320×844**: **15 viewport cases**.
- **0 document-width overflows**, **0 main-width overflows**, **0 JavaScript page errors** in those cases. This does not establish table legibility; V1 is based on separately opened screenshots and cell measurements.
- Main content visibly contains the individual note title. The product H1 remains part of the established shell. Cline and DD17 first views were opened and visually inspected, along with the index and affected table captures.
- Each exercised page's final TOC link navigated to an existing target. Index → Cline navigation reached the correct review. At 390 px, menu open, Escape close and return focus passed.
- The overflow wrappers scrolled to their rightmost extent at 390/320 px. At 390 px, focused wrappers also accepted ArrowRight and moved 40 px in this Chromium version; absence of an explicit `tabindex` was not reported as a failure.
- `node artifacts/deep-dive/dd21-focused-qa.cjs` exited 0. Its corrected fetch/DOM route check covers **22 current deep-dive HTML files and 208 unique site-local links/fragments**, with **0 missing routes or anchor targets**. It includes cross-cutting navigation but not a full visual audit of every new page.

The first script's route summary misclassified same-document fragment navigations because Playwright returns no navigation response for a hash-only change. Those null statuses are a **QA-harness limitation, not broken site routes**. The second script fetches each local path and parses its IDs independently; use `focused-report.json` for the authoritative route result. The first script remains useful for its viewport, interaction and screenshot evidence.

## Publication-path checks

The current generated pages use **69 unique repository fallback URLs** for public source/evidence. Each target resolves to an existing, nonignored local file. The target inventory is retained in `publication-paths.json`; this checks the publication input, not remote HTTP availability.

The DD17 `published evidence` link now resolves structurally to `benchmarks/deep-dive/results.json`, which exists outside the ignored artifacts tree. I compared its bytes directly with `artifacts/deep-dive/dd17-head-to-head.json`: **identical**. This is receipt/publication parity, not an experiment rerun. The maintainer upstream-ledger link points to the existing nonignored `upstream/deep-dive-drafts.md` source.

The lead must include the intended new nonignored source/evidence files in the publication commit and perform deployed Pages/remote route verification after publishing. No claim is made here that a currently uncommitted path already exists on public `main`.

## Handoff limits

No benchmark rerun, upstream test execution, provider experiment, source crawl, external availability check, full repository test/build/lint/type gate, package build or publication was performed. Existing research and benchmark stages remain intact. The local browser evidence is Chromium at three declared viewports; it is not proof of every browser, assistive technology, touch device or deployed byte parity. The initial visual hold is superseded by the scoped closure below.

## Scoped V1 closure, 2026-11-30

The lead added `deep-dive-table` only to the new note tables and gave their cells an **8 rem minimum width**, then regenerated. I reran **only the three affected table instances** (DD17 results, first invalidation table and first selection table) at **1440, 390 and 320 px**: nine table checks. This did not repeat the fifteen-case baseline or the route crawl.

The DD17 results table expanded to **1408 px**, keeping its eleven columns inside the existing scroll wrapper. Range measurements found **zero broken header words and zero numeric tokens split over lines at all three widths**; opened screenshots show values such as `204,800`, `0.24576`, `0.0667648` and `67.4%` intact. The invalidation `Layer`, `Application prefix` and other first-column labels also stopped fragmenting. All nine checks retained **zero page or main-content overflow**. All seven wrappers that actually overflowed accepted focus/ArrowRight and reached their rightmost extent. The two nonoverflowing desktop wrappers did not require focus or scrolling; an early harness flag for that condition was not a site defect. This evidence remains preserved in `table-closure-8rem-report.json` and the `8REM-*.png` captures.

That first confirmation found a small residual: selection's `implementation` header at 390/320 px and `workflow` in one first-column role label still split inside the word. The lead then set **`overflow-wrap: normal` for the same scoped table cells** and regenerated. Per the lead's request, the final check revisited **only selection at 390 and 320 px**, preserving the previous numeric/invalidation/overflow evidence rather than replaying those cases.

`node artifacts/deep-dive/dd21-selection-final.cjs` exited 0. Its two cases report **zero fragmented header words, zero fragmented first-column words, zero page/main overflow and zero JavaScript errors**. The selection table is now about **912 px** wide; headers and role words stay intact inside the existing 340/270 px mobile scroll regions. ArrowRight moved 40 px at both widths, and the wrapper reached its 572/642 px rightmost extent. I opened the final left-edge and right-edge captures and confirmed the `Concrete implementation evidence and scope` header is readable as words.

Final screenshot evidence, all under `artifacts/deep-dive/dd21-visual/`:

- `8REM-head-to-head-1440-table-1.png` and `8REM-head-to-head-390-table-1-end.png`: resolved DD17 headers and numeric tokens at the first closure stage.
- `8REM-invalidation-390-table-0.png`: resolved invalidation labels at the first closure stage.
- `FINAL-repository-selection-390-table-0.png` and `FINAL-repository-selection-390-table-0-end.png`: final selection labels and rightmost implementation header.
- `FINAL-repository-selection-320-table-0.png`: final narrow mobile view.
- `selection-final-report.json`: final two-case measurements and exact served CSS/selection-page hashes. The first-closure JSON retains the preceding nine-case identities.

**V1 is closed.** The original content, navigation and publication-input conclusions stand within their recorded scope. No code/source/manifest changes, commits, provider calls, experiments or full route/case reruns were performed by this reviewer during closure. Deployed Pages validation remains the lead's separate publication gate.

## New audit-page closure, 2026-11-30

**PASS: new `docs/deep-dive/audit.html` only**, checked at **1440×1000** and **320×844** after its addition. `node artifacts/deep-dive/dd21-audit-page.cjs` exited 0; both cases have zero failures and zero JavaScript errors. I opened the top and table screenshots. The main title, **Deep-dive audit and publication record**, is visible at both widths; all three table headers remain intact. Its approximately 881 px table stays inside the existing scroll wrapper, accepts focus/ArrowRight and reaches its right edge. Body/document and main scroll widths equal their available widths; there is no page overflow.

At both widths, the audit's index link navigated to the deep-dive index, its single `audit.html` link returned to the audit page, and the final TOC link reached `#publication-checks`. The audit page has zero missing same-page anchor targets. This is a targeted navigation check, not a rerun of the earlier full route inventory.

Evidence is under `artifacts/deep-dive/dd21-visual/`: `audit-page-report.json` retains the exact served audit/CSS hashes and measurements; `FINAL-audit-1440-top.png`, `FINAL-audit-320-top.png`, `FINAL-audit-1440-table-0.png`, `FINAL-audit-320-table-0.png` and `FINAL-audit-320-table-0-end.png` retain the inspected views. No other prior page/case/test, upstream source check, experiment, provider call, source edit or commit was performed for this addition. The final local verdict remains **PASS**.
