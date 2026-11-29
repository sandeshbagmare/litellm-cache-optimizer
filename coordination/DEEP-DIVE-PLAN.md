# Deep Dive Into How Open-Source Agents Implement Prompt Caching

This plan extends the published evidence-bounded LiteLLM cache optimizer. Research notes are commit-pinned, source-linked, and separated from provider measurements. Agent notes live under `knowledge/deep-dive/`; generated end-user pages are produced only after source verification.

## Wave 1
- Select and pin repositories from source/activity/license evidence.
- Deep-read mandatory and candidate repositories in parallel.
- Build prefix analyzer, invalidation map, mock-provider benchmark, and cross-cutting source index.
- Record all claims and contradictions before implementation.

## Wave 2
- Verify every permalink with fresh reviewers.
- Generate one knowledge page and one docs page per selected repository.
- Add comparison matrix, technique catalogue, lessons, adoption plan, diagnostics, economics, security, and upstream drafts.
- Feed only adopted, measured, source-backed techniques into package/skills.

## Wave 3
- Run saturation, reverse-source, red-team, newcomer, and coverage audits.
- Re-run tests and mock experiments; label provider metrics as unmeasured where applicable.
- Update monthly maintainer refresh and publish the final audit report.

## Invariants
- No secrets, real credentials, or unredacted captures.
- No source claim without URL, retrieval date, analyzed commit, and confidence/limitations.
- No generated page hand-edits; source knowledge drives site output.
- No discarded existing work; all changes are additive or narrowly corrective.
