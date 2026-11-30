# MEAS09: real local inference page and menu QA

Local QA completed 2026-11-30 UTC against generated `docs/deep-dive/real-local-inference.html`. This is a read-only page and navigation check. It does not rerun inference, recompute the independently reviewed experiment, repeat the completed 22-review HTTP audit, or establish hosted-provider behavior.

## Local result: PASS

The generated page SHA-256 was `4d60d8de5bb322b612a6d68c55b203cb92e7fe5c7994f3185920868a9844c9b8` before and after the browser checks. No article, knowledge note, source, CSS, manifest, or experimental metric was changed.

Chromium checked **1440 × 1000**, **390 × 844** and **320 × 844**:

- The first-screen introduction visibly states that the answer-quality gate failed and that no production adoption is approved.
- The measured-results table shows **4/8** correct in both arms. The separate quality section explicitly states **quality: fail**, benchmark exit status **1**, and independent experimental-control validity.
- **99.04%** warm native-prefix reuse and **86.26%** lower median complete-response time render with the original conditional-warm and single-machine scope. The page preserves the excluded priming/warmup/control caveat, lack of production equivalence, zero hosted-provider requests and null billing/electricity cost.
- No document or main-content horizontal overflow was detected. No table header word or numeric token was split across lines. The table stays inside its existing horizontal scroll wrapper on phones, receives keyboard focus, scrolls with ArrowRight and reaches its right edge.
- The menu navigates from the new results page to OpenCode and back to the new page at all three sizes, using the actual links and the mobile-menu controls. No interactive takeover was needed.
- The new page returned local HTTP 200 in all three cases; **zero JavaScript page errors** occurred.

The screenshot inspection opened all three top-of-page captures, the desktop results table, the right-scrolled table at both mobile widths, and the 320 px quality section. The first-screen warning, complete numeric values and explicit quality failure are readable.

The local harness exited **0** with `pass: true`. Its machine-readable evidence is in ignored `artifacts/real-inference/site-qa/report.json`; the reproduction script is `check.cjs`, alongside `top-*`, `results-*`, `results-right-*`, `quality-*` and `scope-*` PNGs.

## Deployed check

Pending the lead's published commit and successful Pages deployment. The follow-up is limited to the deployed new page and functional menu routes to OpenCode and the new page; it will not repeat completed source research, inference, broad corpus checks or benchmarks.
