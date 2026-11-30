# IDE01: agent and IDE review discovery

Verified 2026-11-30 UTC. Scope: documentation navigation and its existing mobile menu; no provider calls, performance measurements, technical article rewrites or visual redesign.

## Cause and correction

Anonymous requests to the published homepage, `deep-dive/index.html` and `deep-dive/opencode.html` returned HTTP 200. The OpenCode review was already published and linked from the deep-dive index. The shared sidebar contained only Overview, Workflows, Techniques, Claims, Research and Benchmarks. A homepage-body paragraph was the only entry into the deep dive from the normal documentation shell.

The shared shell now conditionally includes **Agent & IDE caching**, plus direct links derived from the same reviewed-note manifest that permits page publication. The deep-dive index groups its 11 coding-agent/IDE reviews separately from comparison and supporting guides. No link is fabricated for an unreviewed source. Deep-dive pages select their own navigation entry instead of Research. Existing relative routes and styles are retained.

Real Chromium mobile testing also exposed an existing focus bug. On a pointer click from the focused Overview link to another sidebar link, `focusout` named another anchor as `relatedTarget`, while `document.activeElement` was temporarily outside the sidebar. The queued handler closed the menu before mouseup; mouseup and click then hit the underlying document instead of the anchor. The handler now evaluates the actual next focus target, `event.relatedTarget`. Focus remaining inside the sidebar or moving to the menu toggle keeps the menu open; moving outside closes it.

## Changed sources

- `maintainer/site.py`: conditional shared section and reviewed-note links, with the existing details styling and appropriate selected section.
- `maintainer/generate.py`: source-derived navigation for every generated page and index grouping.
- `maintainer/site.js`: scoped mobile focus-transition correction.
- `tests/test_deep_dive_docs.py`: reviewed-note discovery on all page types, direct existing-tool navigation and index grouping.
- `tests/test_site.py`: execution of the actual menu JavaScript against internal, toggle and external focus transitions. The narrow regression uses Node when available and skips when it is absent; no dependency was installed.

## Verification

- Watched the two shared-navigation tests fail before the change; watched the index-grouping test fail before implementation.
- Watched the mobile JavaScript regression fail with the old handler and pass with the correction. Native Chromium events independently reproduced the same failure before the fix.
- `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_site.py tests/test_deep_dive_docs.py tests/test_generated.py`: **72 passed, 1 skipped**, exit 0, 81.50 seconds.
- Generated all **210 outputs** and checked their parity successfully with `python -m maintainer.generate --root .` and `--check`.
- Ruff passed for the changed Python sources and tests; strict mypy passed for both changed maintainer Python modules. Scoped `git diff --check` passed.
- All **86 existing article bodies** outside `deep-dive/index.html` are byte-identical to HEAD. The sole article exception is the requested index grouping: its existing review links and evidence text remain present. The 87 HTML files change shared navigation; `docs/site.js` reflects the source handler correction.
- Chromium at **1440, 390 and 320 px** followed homepage → shared agent/IDE entry → index → OpenCode → Continue → OpenCode. Each run found 11 tool reviews and 22 direct review/guide links. Every linked review returned HTTP 200 locally, with **zero page errors, document overflow or main overflow**. Desktop and 320 px screenshots were opened for visual inspection.
- Existing DD17 receipt SHA-256 remains `2478f4bdd4393fb5198ad0dc7faa0cdc1aca194af352c152aac90b22561c1f64`.

Local browser evidence and the reproduction harness are retained under ignored `artifacts/ide-visibility/`, including `browser-report.json`, `browser.cjs` and `navigation-{1440,390,320}.png`. These are navigation checks, not inference experiments.

The Impeccable detector returned warnings for existing footer text size, unchanged article/table wrappers and archived copy. No CSS or archived copy was changed in this scoped correction. No clean detector result is claimed. Its setup warnings were not repaired as a side effect.

## Remaining work owned by lead

Independent diff review, any broader combined product gate, normal commit/push, hosted CI/Pages and anonymous deployed navigation verification. This worker did not commit, push or claim the fix was already deployed.
