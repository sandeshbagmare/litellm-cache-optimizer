# Deep-dive publication implementation plan

The authorized DD00-DD23 program in `coordination/DEEP-DIVE-PLAN.md` remains the
scope. Existing research, provider claims, plugin procedures, site shell, and
published benchmark evidence remain the baseline.

## Publication decisions

- Use the existing Markdown renderer and static shell for `docs/deep-dive/`.
- Export only notes listed in a reviewed manifest, with canonical UTF-8/LF
  SHA-256 checks. The manifest records review, not provider verification.
- Link note-to-note navigation to rendered pages, historical notes to their
  existing pages, and repository code to public source. Never publish local
  machine paths or source clones.
- Keep provider usage, realized cost, latency, and answer quality unmeasured.
  The DD17 factorial harness is a separately labelled mock experiment.
- Adopt only the tested local prefix analyzer command into user guidance;
  source-inspection findings remain review proposals.

## Execution

- [ ] Add failing tests for review-digest enforcement and browsable source links.
- [ ] Extend the current generator with bounded deep-dive export and discovery.
- [ ] Review each source note and record accepted hashes and unresolved limits.
- [ ] Add comparison, adoption, upstream draft, and monthly refresh references.
- [ ] Run generated parity, Ruff, strict typing, full tests, and package build.
- [ ] Inspect affected desktop/mobile pages and preserve old-page content.
- [ ] Publish reviewed changes and verify hosted checks and public bytes.

## Review focus

Changed source after review must fail generation; unknown notes must not be
exported. Internal links must resolve on project Pages. Code citations must not
link into a local clone. Mock figures must not become provider savings claims.
Existing page content and package/skill behavior must stay intact except for
explicitly adopted guidance.
