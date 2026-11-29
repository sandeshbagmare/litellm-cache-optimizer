# Documentation Layout Implementation Plan

> For agentic workers: implement in this session with independent baseline, browser, and finish reviewers. Root serializes shared files and commits.

Goal: Apply the user-approved LangChain-style documentation layout and preserve every original piece of content.
Architecture: Keep the existing static Python generation pipeline. Isolate shared shell markup, local CSS, and minimal navigation JS from knowledge/procedure content. Reproduce every existing artifact and validate it against an independent pre-edit snapshot.
Tech Stack: Python standard library, semantic HTML, CSS Grid, small local browser JavaScript; existing pytest/Ruff/mypy and browser tooling.
Spec: PRODUCT.md and the Impeccable documentation surface brief.

## Global Constraints

- No original content removal, shortening, rewriting, code whitespace changes, URL/ID changes, or canonical source changes.
- Keep all original navigation and native content disclosures. Mark only added chrome data-docs-chrome.
- No new runtime dependencies, remote assets, paid provider calls, or redoing completed source/package research stages.
- Change generated outputs through their source generator.

## Review Focus

- Research pages and relative ../ assets must work, not only the index.
- Long code, wide tables, and all original disclosures must remain readable at 390px and desktop.
- Keyboard focus, mobile open/close/Escape, section navigation, and no-JS access must remain usable.
- Preserve raw archive text and exact code whitespace; sidebar/TOC duplicates cannot conceal lost content.
- Derive and escape navigation from existing headings and stable targets; never invent fragments.

## Task 1: Audit and baseline

- [x] Freeze original HTML/text/code/table/link/source inventories with independent adversarial checker tests.
- [x] Inspect current desktop/mobile and the official LangChain reference.
- [x] Run baseline detector and deliver audit findings before implementation.

## Task 2: Shared documentation shell

Files: maintainer/site.py, maintainer/site.css, maintainer/site.js, maintainer/generate.py; tests/test_site.py or focused generated tests.
Interface: render_page(title: str, body: str, *, as_of: str, prefix: str = '') -> str preserves original content and adds navigation chrome. Shared CSS/JS are local generated assets.

- [ ] Write real-output failing tests for shell landmarks, heading-derived safe TOC, original main/chrome preservation, relative assets, and nested/native disclosure targets.
- [ ] Observe failures before implementation.
- [ ] Implement the approved shell and restrained responsive tokens; keep source copy untouched.
- [ ] Run focused tests, strict typing, Ruff, JS syntax, full generation/parity.

## Task 3: Verify, review, and publish

- [ ] Independent all-page content and frozen-source comparison; resolve any difference before publication.
- [ ] Render required desktop/mobile/tablet sizes; exercise every new control and original card navigation, wide content, focus and no-JS fallback.
- [ ] Run the Impeccable finish capture and detector once for the completed UI, then independent finish review and visual-system documentation without removing architecture text.
- [ ] Run full project tests and hosted checks; publish the reviewed static artifacts and verify live byte parity and routes.
- [ ] Report exact preservation counts, test results, review verdict, and material remaining limits.
