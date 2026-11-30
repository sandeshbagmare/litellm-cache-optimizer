# Combined local release checks

Snapshot: 2026-11-30T03:43:52.361221+00:00

- Ruff passed across source, tests, maintainer tools, build backend and the new runner.
- Strict mypy passed for 27 source files.
- Generated parity passed for 211 outputs.
- Full local Python 3.14.8 suite: 837 passed, 6 skipped, 91% coverage; no failures/errors. Existing dependency warnings remain.
- Wheel and sdist built through isolated PEP 517 environments. Research harness/evidence are repository/site materials and require a checkout; they are not claimed as wheel/sdist contents.
- New results-page QA passed at 1440, 390 and 320 px. Existing IDE navigation work has separate scoped review receipts.
- Actual-model acceptance remains FAILED on answer quality; software-test success does not override the measured 4/8 outcome in either arm.

Hosted CI and Pages are post-commit checks. Their final statuses must be read against the resulting commit, not inferred from this local snapshot. Root will retain the final receipt under ignored artifacts/real-inference/publication.json and report the verified public result.
