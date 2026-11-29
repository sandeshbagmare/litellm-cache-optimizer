# Cache optimizer implementation plan
Goal: deliver installable evidence-bounded optimizer, observer and regression tooling.
Architecture/spec: DESIGN.md; research gate: research/EXPLORATION.md.
Execution: parallel owned modules under shared checkout, lead serializes commits and integration. This follows user slot-pool authorization over skill serial-implementation preference. No shared-file races.

## Global constraints
Provider rules only from knowledge. No fake live evidence. Target repositories retain tests/CI/coverage conventions. Core read-only audit, accepted-only AST transformations, HMAC content-free observation, runtime source verification, maintainer isolation.

## Tasks and review
B01 root common + CLI + configuration/packaging metadata integration.
B02 sourced capabilities/data (capabilities.py, own tests).
B03 static scanner (scanner.py, own tests).
B04 AST accepted-only transformer + rollback + existing-style guard (transform.py, own tests).
B05 offline reports + verification evidence (reports.py,evidence.py, own tests).
B06 normalization registry (usage.py, own tests).
B07 observer/callback (observer.py,integrations/, own tests).
B08 dashboard and metrics (dashboard.py, own tests).
B09 trusted local gateway (gateway.py, own tests).
B10 regression helpers (regression.py, own tests).
B11 routing/detection (routing.py, own tests).
B12 benchmark/live harness+fixtures (benchmark.py,fixtures/,own tests).
B13 generated docs/skills/agents and conformance (maintainer/generate.py, plugin/,docs/,own tests).
B14 maintainer refresh/staleness/Actions (maintainer excluding generator,own tests).
B15 standard PEP517 backend and artifact tests (_build_backend.py,own tests).
B16 fresh adversarial review + security tests; source fact-check all generated claims against registry and links.

Each owner reads DESIGN interfaces, writes focused failing tests first, observes failure, implements, runs own tests+Ruff+mypy, then writes coordination/reports/Bxx.md with commands/evidence/limits. Lead runs whole suite, integrates imports, mutation/fault checks, builds wheel/sdist, fresh install, CLI E2E, one-command benchmark, host manifest validation, final independent reviews. No task is done from an agent assertion alone.

## Review focus
Untrusted/stale/malicious decisions; unknown/malformed/native-vs-normalized usage; split/cumulative SSE; nonUTF8/junction/kwargs transformations; missing quality/live evidence. Tests exercise these at owning module; integration verifies accepted subset, read-only audit, rollback and parity.
