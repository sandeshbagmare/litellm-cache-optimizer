# R19: Prefix and quality regression contracts

Owner /root/architecture. Task R19 claimed and completed for review 2026-11-29. Exploration wave 2; no product code or design commitment. Lead serializes coordination changes. All sources retrieved 2026-11-29. This note proposes contracts and tests; none are asserted as shipped APIs.

## Primary evidence

ID | Source | Verified fact / short paraphrase | Confidence
---|---|---|---
P01 | https://jestjs.io/docs/snapshot-testing | Snapshot comparisons cover only supplied data. Snapshots belong in version control and review; deterministic inputs matter. Updating baselines can hide genuine bugs if done blindly. CI does not ordinarily create snapshots without an explicit update flag. | High for Jest, transferable policy is an inference
P02 | https://github.com/syrupy-project/syrupy | Missing snapshots fail by default; --snapshot-update explicitly updates, while --snapshot-update-new-only differs. Existing plugin fits pytest assertions; update writes/deletes snapshots. | High, current upstream documentation
P03 | https://github.com/syrupy-project/syrupy/blob/main/src/syrupy/assertion.py and https://github.com/syrupy-project/syrupy/blob/main/src/syrupy/session.py | Source locations inspected for assertion/session ownership; no local installation or execution. Read source before depending on update mechanics. | Medium: no runtime compatibility check
P04 | https://docs.pytest.org/en/stable/how-to/assert.html | Assertions fail tests; returning bool from a test does not determine pass/fail. Pytest can expose detailed values in assertion diagnostics. | High
P05 | https://docs.python.org/3.14/library/unittest.html | TestCase/TestSuite support framework-native assertions and grouping; helper failures can be integrated in an existing suite. | High
P06 | https://docs.python.org/3.14/reference/simple_stmts.html#the-assert-statement | Optimization can omit assert statements. Public regression helpers must raise an exception explicitly for required checks, rather than rely solely on assert. | High for language behavior; helper policy is recommendation
P07 | https://docs.python.org/3.14/library/hmac.html and https://www.rfc-editor.org/rfc/rfc2104.html | HMAC uses secret-key message digests; Python recommends compare_digest for verification to avoid content-short-circuit timing behavior. HMAC.update chunks concatenate, so framing must be unambiguous. | High
P08 | https://www.rfc-editor.org/rfc/rfc8785.html | Canonical JSON changes representation under explicit rules, preserves arrays and strings; it is not original transport-byte preservation. | High
P09 | https://docs.langchain.com/langsmith/pytest | Evaluations can attach to existing pytest workflows; decorated tests sync examples and create experiments. That hosted tracking is an opt-in integration, not an offline default. | High
P10 | https://github.com/langchain-ai/docs/blob/main/src/langsmith/evaluation-concepts.mdx | Dataset examples separate input and reference output; references are for evaluators, not passed into application. Experiment results tie to application version and dataset. | High
P11 | knowledge/notes/R12-architecture.md A11 and cited current OTel source | Default content-free observability; request structures can contain sensitive prompt/tool content. | High as researched in R12

## Material gap: what exactly is snapshotted?

An exact prefix regression check requires a declared capture boundary. Source template bytes, rendered message content, caller-side LiteLLM kwargs, serialized HTTP request bytes, and provider tokenized prefixes are different artifacts. A generic normalized JSON serialization is NOT evidence of exact outgoing bytes (P08). Provider tokenization/routing must remain unclaimed unless actually observed. P01's scope limitation transfers directly.

Proposed supported boundaries:

1. `rendered-prefix-bytes`: application renders its intended stable prefix to bytes; test matches those bytes/fingerprint. Preserve whitespace, line endings, Unicode encoding and order exactly.
2. `outgoing-request-body`: an existing transport test captures actual serialized request-body bytes; compare exact bytes only when that transport boundary is available. Do not log auth headers. If provider-specific adapter serialization is beyond the hook, report that limitation.
3. `structured-prefix-v1`: explicit lossless framing of ordered content blocks, role labels, tools, stable subset and segment boundaries. It verifies that product-defined representation only; label it structured comparison, not exact HTTP bytes or provider tokens.

Do not normalize whitespace, sort tool lists, replace timestamps, mask request IDs, or normalize Unicode inside a snapshotted cacheable prefix. These transformations could hide the very cache busters being guarded against. Freeze clock/RNG and provide deterministic test inputs instead (P01 plus R12). A caller may explicitly exclude the dynamic suffix, but the fixture must declare its prefix boundary; the helper must not guess it.

## Shared fingerprint and dashboard linkage contract

Recommendation: one internal fingerprint function used by runtime observation, dashboard grouping and regression tests. Inputs are exact prefix bytes plus a documented versioned boundary/scope; output is lowercase HMAC-SHA256 hex, scheme version, public key_id, boundary and byte length. Use the same workspace key for comparable tests/dashboard records. Never put the key in snapshot files, reports, commits or telemetry. Record public random key_id to detect key rotation; no comparison across mismatched key_id or scheme/boundary/scope. Domain-separated length-prefixed framing avoids ambiguity between (a,bc) and (ab,c); HMAC.update itself only concatenates chunks (P07).

Candidate signature, NOT shipped API: `fingerprint_prefix(prefix: bytes, *, key: bytes, key_id: str, boundary: str, scope: str) -> PrefixFingerprint`. Require exact byte input rather than stringifying arbitrary objects. A provider/model deployment change belongs in the separate regression contract and grouping context; do not accidentally call an unchanged textual prefix a provider-identical cache entry. Internal fingerprints are not provider routing keys.

Dashboard records should link `case_id`, `baseline_id`, `prefix_fingerprint`, `key_id`, `scheme`, `boundary`, and optional approved model/callsite ID. The dashboard compares fingerprints only within matching contracts and scopes. Its equality groups reveal repeated content, not anonymity; HMAC is not encryption (P07/P11). Persist metadata/fingerprint only by default. A raw snapshot may be committed only for synthetic/non-sensitive test fixtures explicitly reviewed by the application owner.

## Human-controlled baseline updates

This is an explicit product policy recommended to implement the user's human-only requirement, not a claim that a library can prove who is human. Ordinary `check` must be read-only and fail for missing/mismatched baselines. No auto-write on first check; P02 provides a mature precedent. Generate a separate candidate file plus sanitized change summary. A maintainer reviews exact fixture diff locally and copies/approves a candidate via a separate command/API. Require baseline version, prior digest and reason; never mutate baselines from optimizer apply, regression run, CI or agent auto-fix.

A flag such as --human-approved is an acknowledgement, not authentication. Agents must be instructed never to invoke baseline approval. Strong enforcement needs repository review/branch-protection or external human approval; do not claim the CLI itself can identify humans. For existing snapshots, adopt the repository's established approval process. Ordinary hosted evaluation integrations may sync datasets automatically (P09), so they cannot silently become the authoritative immutable baseline.

## Minimal runnable API proposal

Use standard-library dataclasses, json, hmac, pathlib and explicit exception classes. Expose pure check helpers callable from existing pytest, unittest or custom test runners; do not install another framework or generate new CI/coverage policy. Test adapter discovery uses existing pyproject/tooling and test directories. No new coverage target in a user repository. These are user-aligned design choices, not external facts.

- `check_prefix(actual: bytes, baseline: PrefixBaseline, *, key: bytes) -> PrefixCheck`: no I/O; returns sanitized diff categories/fingerprint. Missing key/baseline, unknown version/boundary or scope/key mismatch produces explicit invalid/inconclusive status, never pass.
- `require_prefix(...) -> None`: raises a specific AssertionError subclass with case ID and changed byte length/fingerprint only. It must not embed repr(actual) (P04/P06/P11).
- `check_thresholds(observed: RegressionObservation, expected: RegressionThresholds) -> RegressionResult`: deterministic typed validation; no provider calls by itself.
- `run_cases(cases: Sequence[RegressionCase], run: Callable, score: Callable) -> RegressionReport`: explicitly invoked by application test; no imports of target modules or evaluation of function names from untrusted JSON. Separate async form only if the actual application suite needs it. No hidden credentials or calls.

Fixture contracts separate input, expected answer/rubric and thresholds; reference output is never appended to the application's prompt (P10). Candidate example: case_id='support-refund-001', expected_quality_min=0.95, cached_tokens_min=2048, min_observations=5, prefix_boundary='system-and-tools-v1'. Numbers are example application expectations, not claims of supported provider minima. Thresholds are user-defined and frozen with the baseline, not selected after observing the optimized result.

Quality is evaluated independently of cache reuse: an application callback can check exact labels, structured fields, permitted tool calls or existing rubrics. A score must be finite, numeric, documented and on an explicit scale; bool/NaN/Infinity rejected for numeric metrics. A missing evaluator or error is unevaluated/error, never quality success. No default remote LLM judge and no assumption of exact generated-text equality.

Cached-token assertions consume the canonical sourced usage schema from R16/R08, with provider/model/billing basis. Prefer a direct minimum cached_tokens threshold over inventing a universal ratio denominator. If a cached-token ratio is supported, freeze its numerator/denominator definition and inclusion of cold calls/errors. Missing/unknown usage or absent required observations fails/inconclusive when a cache threshold was requested; never coerce unknown to zero or quietly pass. Count read/write separately. A single cache miss need not mean prefix regression: capacity/TTL/routing can change even when bytes match, so report structural and live-cache checks separately.

RegressionResult should expose separate prefix, quality, cache and measurement-validity states, with combined pass only if every requested check passes. A cache improvement cannot compensate for quality regression. Distinguish simulation, recorded provider data and live provider calls with immutable measurement_kind; thresholds from mocked data prove the harness, not real-world savings.

## Edge tests for implementation

- One trailing space, CRLF/LF change, NFC/NFD change, reordered tool or changed schema value produces prefix mismatch.
- Dynamic final user suffix changes but explicitly bounded stable prefix remains equal; prefix boundary shifting fails.
- Same bytes across dashboard/regression use same primitive and produce same fingerprint; different scope/key_id/version/boundary is not joined.
- Length-framed segments distinguish a|bc from ab|c; arbitrary nested objects are rejected.
- Missing baseline/check does not create files; baseline candidate cannot overwrite existing baseline; stale prior digest rejects approval.
- Python -O still enforces public helper failures; pytest test returning False is not used as a guard (P04/P06).
- Exception/diagnostic output contains no secret or prompt canaries, including assertion diagnostics and captured byte reprs.
- Quality 0.94 fails minimum 0.95 even if cache passes; threshold equality passes; NaN/bool/negative token counts rejected.
- Missing/stream-incomplete usage fails requested cache check; empty sample set does not pass; cold versus warm inclusion stays explicit.
- Recorded/mock measurements never satisfy a case demanding live evidence.
- Existing unittest/pytest runner can consume helper; target repository CI and coverage files remain byte-unchanged.
- Baseline update path is unavailable to normal check/apply workflow; docs honestly state human enforcement boundary.

## Sweep outcome and open leads

Material new gap found: exact-byte versus canonical-envelope snapshots, and human-only updates cannot be authenticated merely by an acknowledgement flag. Shared HMAC/version/key/boundary contract must be fixed before separate dashboard and regression implementations. These are additions to R12, so this wave is not a no-new-findings saturation result.

Pending: R16 canonical usage contract, R20 evaluator/rubric protocol, R22 telemetry threat model, R26 fresh-agent plugin regression skill tests. No live experiments run for R19. Source P03 inspected via browser-indexed source; no dependency installation or runtime verification; do not assert particular Syrupy internals without a fresh pinned implementation check. No product code written.
