# IDE02 independent navigation diff review

Reviewed **2026-11-30**. Scope: the uncommitted IDE01 changes to `maintainer/site.py`, `maintainer/generate.py`, `maintainer/site.js`, their focused tests and connected generated navigation. This reviewer owns only this report. No source, generated output, coordination board, dependency or Git history was changed; no browser, tests, build, generator, network check or inference experiment was run.

**What this change does:** it makes the existing agent and IDE reviews discoverable from the shared documentation shell, including OpenCode and the other reviewed tools. It also keeps a mobile sidebar link visible during an internal focus transition, so the link can receive its click instead of the menu disappearing before mouseup.

**Looks good. Ship.** No must-fix or should-fix finding was identified in this diff. The remaining publication and runtime limits below are not newly observed defects.

## Correctness and connected flow

- `generated_files()` reads the already validated review manifest once and derives every new link from the same accepted `(slug, text)` records used to publish the note pages. `_reviewed_deep_dives()` still rejects invalid/duplicate slugs, blank reviewers and changed source digests. An unreviewed file cannot acquire a sidebar link through this path. Moving that read earlier does not introduce writes or weaken the existing generation gate.
- All five connected page-render call sites pass the shared link tuple: archived research, individual deep dives, the deep-dive index, the homepage and the benchmark index. Root pages use the empty route prefix; nested pages keep `../`. Thus `../deep-dive/opencode.html` resolves correctly from both research and deep-dive pages. Default empty links preserve the old behavior for a fixture/repository without a reviewed-note manifest.
- The shared primary entry points to the deep-dive index, and the native disclosure contains all 22 reviewed note/guide links. Deep-dive pages use their own `page_kind` and selected section instead of Research. The new primary link has `data-docs-chrome`, so the homepage's existing scroll-based section observer does not overwrite its state. The change does not replace existing Overview, Workflows, Techniques, Claims, Research or Benchmark links.
- Index classification is presentation-only: the explicit set places the current 11 coding-agent/IDE reviews in the tool group; every remaining accepted note goes into the supporting group. A future accepted slug outside that set remains reachable rather than disappearing. The source notes, their claims and their per-note review gate are not rewritten by the grouping.
- The mobile handler now uses the focus event's next target. An anchor inside the navigation or the menu toggle keeps the menu open; an outside or null destination closes it while mobile layout is active. Link clicks still close the menu through the existing click handler, after a click has occurred. Escape, backdrop activation, resize behavior and return-focus behavior are unchanged.
- `docs/site.js` was compared read-only and is byte-identical to `maintainer/site.js` at the review boundary. No source/generated handler divergence was found.

## Accessibility, security and expected load

The new navigation uses ordinary anchors and native `details`/`summary`, retaining keyboard disclosure behavior, the existing focus-visible outline, scrollable sidebar and mobile target sizing. The selected section is exposed with `aria-current="location"`. The existing named navigation landmark, toggle/control relationship and Escape/backdrop behavior remain in place. Opening the review group on a deep-dive page makes the current collection directly available; the existing sidebar overflow accommodates the longer list. No new custom menu role, focus trap, dialog claim or CSS redesign was introduced.

Labels and href attributes are HTML-escaped in `_navigation_extra`; targets come from regex-constrained accepted slugs and the caller's existing static prefixes. The diff adds no remote data fetch, credential access, script construction, user-controlled HTML, broader tool permission or source-path publication route. The current trust boundary remains a local maintainer generation process reading reviewed repository content, followed by a static browser page. This is not a claim that `render_page()` is a sanitizer for arbitrary untrusted application input.

Expected load is the present static site (210 generated outputs, 87 HTML pages and 22 reviewed links per shared navigation), not a multi-tenant runtime service. The added work is bounded markup construction from an already loaded list. No recurring browser request, unbounded event queue, dependency or independent navigation registry was added. The small explicit index-category set is appropriate to this curated collection.

## Regression-test quality and inherited receipts

The added tests exercise behavior rather than only matching the implementation's new constant:

- A temporary reviewed-note fixture checks the global index entry and direct accepted-note links on every generated HTML page type, including correct relative prefixes and deep-dive selected state.
- A real-root navigation test checks all 11 named tool reviews from homepage, OpenCode and benchmark pages. This covers the reported invisibility across different callers, rather than testing only the deep-dive index in isolation.
- The index test keeps the named tool reviews under the tool heading and the cross-cutting guide in the supporting section. Existing unreviewed-note and changed-digest tests remain connected to the same source gate.
- The focused Node regression loads the actual `maintainer/site.js`. It supplies an internal next focus target while `document.activeElement` is still outside the sidebar, which fails under the old queued-active-element logic. It also checks the toggle and outside-focus cases. This is a useful narrow regression for the causal bug. It skips explicitly when Node is unavailable; it is not a complete DOM, pointer-event, screen-reader or cross-browser simulation.

The worker's [`IDE01-navigation.md`](IDE01-navigation.md) records red/green observation, **72 passed/1 skipped**, scoped Ruff/strict typing, generation of 210 outputs and parity, and preservation of 86 article bodies outside the regrouped index. Those are the worker's receipts; none of those stages or the body-comparison pass was repeated here.

The retained `artifacts/ide-visibility/browser-report.json` records successful paths through the shared entry, index, OpenCode and Continue at **1440, 390 and 320 px**. All three cases record 11 tool reviews, 22 direct review/guide links, local target HTTP 200, no page errors and no page/main overflow. Its top-level pass flag is true. This report was read for consistency only; screenshots and browser interactions were not repeated by this reviewer. The worker explicitly leaves existing detector warnings and post-push deployment checks separate.

## Reviewed snapshot

Raw-file SHA-256 values bind this static diff review, not a future edited or deployed version:

| File | SHA-256 |
|---|---|
| `maintainer/site.py` | `bad88afea3d1779d76aed0abd49b4a2cd879bc2d2dede81d365271ef7ce5d35b` |
| `maintainer/generate.py` | `2433d4af8ce9876fb079f96d6e85c58105de8ae96935221a795cb4d6667cd2ac` |
| `maintainer/site.js` | `f4dabf0fa210b8c6d2aa2b99dc5259d55f982632b1f94ee6248f4aa7e2582933` |
| `tests/test_site.py` | `488bbca709285c2e36d8c7f54fa6c1b0a02ca36840e4e7b567173df48b509578` |
| `tests/test_deep_dive_docs.py` | `505d0516f87f09fdaa7504248ef24fc6b0234f12ccb4c92c033b247247d6f4a5` |
| `IDE01-navigation.md` receipt | `bde34fe2da17d74224aa0d01c47a6992adce13cec8791a60ddccb9321f8c1339` |
| `browser-report.json` receipt | `5eff47a27c5d146ce48c6918c3e3c33a2441b2c8b16e9b0cee0311888fba457f` |

**Not checked:** fresh browser/screen-reader/cross-engine behavior, rerun test/lint/type/generation gates, all generated article bodies, remote CI/Pages/deployed navigation, concurrent inference work, or provider caching/performance. Normal commit/push and matching hosted/deployed verification remain lead-owned. No provider inference result is implied by this navigation fix.

**Verdict: Ship.** Only this report was written, then read back; the five source/test hashes were rechecked before handoff.
