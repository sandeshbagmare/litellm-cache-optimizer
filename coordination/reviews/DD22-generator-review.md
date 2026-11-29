# DD22 independent generator review

Reviewed 2026-11-30. Owner: `/root/publication_code_review`.

What this change does: The generator exports only Markdown notes named in a review manifest and matching a canonical UTF-8/LF SHA-256 digest. It renders the accepted notes with the existing documentation shell, rebases links, and adds homepage and sitemap discovery. A matching digest attests to the source snapshot; it does not measure provider behavior.

Scope: uncommitted changes in `maintainer/generate.py` and the new `tests/test_deep_dive_docs.py`, against HEAD `fd00a1d0500556b4c7492574ac27f737997f2d76`. I traced the connected Markdown renderer, shared shell, link validator, generation/write gate, Pages gate, existing generator tests, publication plan, and the DD17 evidence link. I assumed a trusted maintainer generating a small static site, with the manifest serving as the publication approval boundary. No implementation code was changed.

## Must fix

1. **Rebasing hides absolute and escaping paths from the link validator** (`maintainer/generate.py:1010-1020`).
   - **What this is:** Unknown relative targets are converted into public repository URLs before `validate_links` checks them.
   - **Problem:** A reviewed fixture containing `/home/PRIVATE_CANARY/project/evidence.txt` passed generation and exposed that path under `https://github.com/.../blob/main//home/PRIVATE_CANARY/project/evidence.txt`. A target of `../../../../private-canary/evidence.txt` similarly passed as `.../blob/main/../../private-canary/evidence.txt`; `../../research/sources/PRIVATE_CANARY/file.py` also passed. These are synthetic canaries, not real private paths. The later validator sees an allowed HTTPS URL and cannot apply its original local-path rejection. This violates the publication plan's local-machine/source-clone boundary and produces invalid source links.
   - **Fix:** Reject absolute paths, decoded traversal outside the repository, and private clone/artifact roots before rewriting them. Restrict repository fallbacks to explicitly public source targets. Add negative fixtures that exercise `generated_files`, so a fallback cannot bypass the final gate.
   - **If we skip it:** A path accidentally included in an accepted note can be published as apparently public evidence without a generation failure.

2. **The real DD17 evidence link points to an unpublished ignored file** (`maintainer/generate.py:1019-1020`; `knowledge/deep-dive/head-to-head.md:237`).
   - **What this is:** The note labels `../../artifacts/deep-dive/dd17-head-to-head.json` as published evidence. The fallback maps it to the repository's `blob/main/artifacts/...` path.
   - **Problem:** The file exists locally, but `git ls-files -- artifacts/deep-dive/dd17-head-to-head.json` returned no tracked path, and `git check-ignore` confirms it is ignored. The generator does not copy it into the generated inventory. Publication can therefore succeed without making the evidence behind that link available. This is a local publication-inventory finding; I did not fetch a remote URL or claim an observed HTTP status.
   - **Fix:** Explicitly publish the reviewed, sanitized JSON at a generated documentation route and rebase the note to it, or intentionally track the reviewed public evidence file and validate that fallback target. Keep private experiment artifacts outside the export.
   - **If we skip it:** Readers receive a public-evidence link without the corresponding published artifact.

## Should fix

3. **A manifest can claim review without a reviewer identity** (`maintainer/generate.py:989-994`).
   - **What this is:** The review record validates `reviewer` only by truthiness.
   - **Problem:** Separate probes with `reviewer: true`, a nonempty list, a nonempty object, and a whitespace-only string all passed `generated_files`. These are malformed identities, yet their notes are treated as reviewed. Hash validation still works; this is a review-metadata failure, not a digest bypass.
   - **Fix:** Require a nonempty, stripped string for `reviewer`, using the existing `_text` helper or an equivalent check. Add parameterized invalid-manifest tests, including these reviewer cases and the schema/slug/date/digest failures already rejected by the implementation.
   - **If we skip it:** A malformed manifest can pass the publication gate without a usable reviewer attribution.

4. **Rendered note pages lose their visible source title** (`maintainer/generate.py:1239-1242`; `maintainer/site.py:144,169`).
   - **What this is:** The first `# Title` line is removed and only the remainder is sent to the renderer.
   - **Problem:** Unlike the benchmark page, this call uses the shell's default research kind. Its visible H1 is the generic `Optimize reuse. Preserve behavior.` A fixture titled `Unique review title` had no occurrence of that title in `<main>`; it survived only in metadata and the deep-dive index. Readers opening the page directly lose the note's visible identity.
   - **Fix:** Render an escaped note title in the new page body, or use an appropriately scoped shell option that displays it. Keep the existing research shell unchanged. Add an assertion that the accepted title is present in visible page content.
   - **If we skip it:** Individual source reviews open with a generic product headline and no visible note title.

## Checks and positive evidence

- `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_deep_dive_docs.py tests/test_generated.py`: **41 passed, 1 skipped**, 53.34 seconds. The existing Windows output-symlink test is conditional on available symlink permission.
- `.venv/Scripts/python.exe -m ruff check maintainer/generate.py tests/test_deep_dive_docs.py`: **All checks passed**.
- `.venv/Scripts/python.exe -m mypy --strict maintainer/generate.py`: **Success: no issues found in 1 source file**.
- A separate temporary-fixture probe compared the same generator with no manifest and with one accepted note. Only existing `docs/index.html` and `docs/sitemap.xml` changed. Removing the one discovery-link addition restored the exact original homepage bytes. All **62 other existing HTML pages** and **all plugin payloads** were byte-identical. The test fixture has no public-repository benchmark directory, so this does not substitute for a full real-root export parity check.
- Canonical hashing accepted a reviewed LF fixture after its checkout bytes were converted to CRLF. A changed source digest and unlisted note are covered by the committed-style new tests.
- Manual invalid-manifest probes rejected boolean/wrong schema versions, a non-list notes value, a non-object row, duplicate/reserved/traversal slugs, an impossible review date, and a wrong digest. A link to an unreviewed deep-dive note failed the local-link gate. These probes did not add persistent regression tests.
- Missing manifest means no deep-dive export. Existing generation builds and validates its complete inventory before writing. Broken generated local links fail generation before writes.
- The source retrieval paragraph remains in rendered body text. The footer deliberately receives the canonical claims registry's `as_of` date, currently `2026-11-29`; it is not the note's `2026-11-30` retrieval or manifest review date. Keep those dates distinct in publication copy. The source-snapshot footer and index retain the explicit separation from provider cache/cost/latency/quality measurements.

## Limits

There was no real review manifest in the working tree during this review, so all accepted-export and malformed-manifest checks used temporary fixtures. The manifest/hash gate does not authenticate a reviewer or independently establish source-claim truth. The public source-Markdown footer uses moving `blob/main`, with a digest beside it, rather than an immutable repository commit. Plaintext/code local-path canaries also remain visible if they are manually approved; this implementation is not a content-redaction scanner. Final note review must therefore check body content and publication inventory as well as digests.

I did not run the full project suite, package build, provider requests, deployed Pages validation, browser rendering, external-link retrieval, or a factual re-review of all research notes. No provider measurements or privacy/ACL tests were performed. Existing implementation and other agents' source-note edits were left intact; the lead retains shared coordination, regeneration, commits, and publication ownership.

Verdict: fix 1 and 2 before publication; address 3 and 4 with focused regression tests before treating the reviewed export as complete.

## Scoped closure review, 2026-11-30

This addendum supersedes the original verdict for the revised working-tree implementation. I checked only the fixes and their connected publication paths; I did not repeat the previous broad generator suite or other completed stages.

1. **Path-rebasing boundary: addressed.** `_deep_dive_html` now rejects raw backslashes, protocol-relative network targets, decoded absolute paths, residual percent encodings, normalized traversal outside the repository, and paths outside curated public roots. The previously demonstrated absolute/traversal/private-clone/artifact canaries are rejected. Additional scoped probes rejected `//example.org/PRIVATE_CANARY/file.md` and `%252Fhome/PRIVATE_CANARY/file.md`. Allowed source links retain the intended public-repository rebase. The new parameterized path tests cover the original failure cases. This remains a curated-public-root check, not proof that every permitted file exists remotely or that manually approved body text contains no private content.

2. **DD17 public evidence: addressed in the prepared publication tree.** The note now links to `../../benchmarks/deep-dive/results.json`, which rebases to the corresponding public `blob/main/benchmarks/deep-dive/results.json` URL. I compared its bytes with the local reproduction artifact: they are identical, with SHA-256 `2478f4bdd4393fb5198ad0dc7faa0cdc1aca194af352c152aac90b22561c1f64`. `git check-ignore` confirms that the new benchmark-tree file is not ignored. It was still untracked at the closure check; the lead's ordinary staging/commit must include it with the note. No special force-add or export of the private artifacts directory is needed. I did not claim a deployed remote URL had been verified.

3. **Reviewer identity type: addressed.** The manifest now requires `reviewer` to be a string with nonblank stripped content. Parameterized tests reject the boolean, list, object, and whitespace-only inputs from the original finding. This is schema validation, not authentication of a human review.

4. **Visible note title: addressed.** The full accepted source text now reaches `_markdown`, which renders its `# Title` as a visible H2 under the unchanged shared shell. The new assertion confirms `First source review` appears as a heading inside the page's main content. The deep-dive index also has its own visible title.

The accompanying canonical procedure changes also match their stated scope. Audit instructions explicitly hand execution to an authorized runner and retain `not_run` until real artifacts return; the inspected Claude/Copilot auditor tool declarations remain restricted. The optional prefix-analyzer guidance describes caller-declared segments, optional token counts, allowlisted display labels, and the separation between projection-byte diagnostics and provider/wire evidence. Its stated exit outcomes match the connected CLI/analyzer branches. This was a source-content check, not new native-host execution or provider validation.

Fresh verification: `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_deep_dive_docs.py` completed with **14 passed, 0 skipped**, in 1.91 seconds. The byte comparison, ignore-status check, actual DD17 link rebase, and eight rejected-path probes also completed successfully. I did not rerun prefix tests, full-suite tests, lint, typing, package build, old-stage parity, deployed Pages checks, or browser QA for this scoped closure.

Closure verdict: the four original findings are addressed in the revised working tree. No additional blocking issue was found in this fix diff. The lead must include the normal-path evidence JSON in the publication commit and retain the previously documented final publication checks. Only this review file was edited during closure; no implementation files or commits were created by this reviewer.
