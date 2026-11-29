# Validation and limits

Recorded 2026-11-29T06:27:07.434252+00:00. Local implementation gate passed; remote CI and Pages pending publication.

- 722 tests passed, 0 failed, 0 errors, 6 skipped.
- Runtime (`cacheopt`) statement coverage 92.59% (3626/3916). No target-project coverage policy was introduced.
- Ruff repository check passes; historical AST experiments are excluded explicitly. Strict mypy passes across23 application/maintainer/backend files, with actual optional LiteLLM installed.
- Deterministic generation parity:167 files;58 claims,28 techniques,10skills,8 role adapters. One canonical knowledge base; no independent provider-rule supplements.
- Source and wheel built in isolated, offline PEP517 environments. Latest wheel/sdist each installed into separate clean validation environments;10 import/resource/entry-point/benchmark checks pass. RECORD and owner-tool isolation independently checked.
- Actual Claude strict plugin and localmarketplace validation pass. Copilot discovers10skills. Codex loading remains unverified. See coordination/reports/REVIEW-HOST-DOCS.md.
- Fresh generated-only audit:3confirmed applicable claims/3, target hashes unchanged. Broader13-claim assessment retained1unverified project-policy assertion.
- Desktop1440x1000/mobile390x844 layouts and local links inspected. Independent security report has no unresolved material findings within its scope.
- Prometheus-client0.26.0 parsed16families/27samples.
- Actual LiteLLM1.111.1 SDK sync/async/stream/failure/no-log/broken-storage and loopback HTTP compatibility tested. These are provider-free tests. Adapter is request-level; deployment attempts and batch-line accounting are unsupported.

## Deliberate limits

Paid provider calls:0. No credentials available. Live cache/quality/cost deltas are null, and production/native provider matrix validation remains unavailable. Model-judge calibration is guidance rather than a measured acceptance result. Five OS symlink-privilege cases and one paid opt-in test are skipped; Windows junction rejection passed. Sixteen upstream Pydantic ReadOnly warnings remain visible.

Deterministic mock benchmark targets reuse on its20-case corpus only; quality equality is a fixture check rather than real model equivalence. Human approval and a structural guard do not establish live savings or unchanged model behavior. Read the per-module reports and source evidence before changing another project.

Machine commands, counts, artifact hashes and executable-source manifest are in VALIDATION.json. Raw local JUnit/coverage/test-run records are intentionally under ignored artifacts/ and .test-tmp/; they contain no invented provider captures.

## Hosted portability gate

Initial public commit07794b1 passed hosted lint/types but Windows CRLF note hashes caused the Linux generation gate to stop. Generator canonicalizes research export/render/hash toUTF8/LF;2new regressions observed failing then passing. Targetedgenerator29passed1OSskip;167-file parity also passes in a simulated Git-LF checkout. Validator is retained. Root local full gate above remains722passed6skipped on the pre-portability-fix implementation; hosted full-suite verification follows the fix. Runtime source and package behavior are unchanged by this documentation-generator correction.

The next hosted run passed generation and reached723passed/1failed/6skipped permatrixjob: the real proxy-routing security test exposed missing optional FastAPI in the clean CI environment. Added an explicit proxy-test extra with upstreamLiteLLM proxy bound; mandatory CI module import preserves actual adversarial coverage. Core runtime dependencies remain empty. Pages upload was REST-visible but immediate internal discovery returnedzero; workflow now uses the primary upstream recommended build/deploy job dependency. No validator/test was bypassed. See B14report for action-source evidence. Final hosted rerun pending.
