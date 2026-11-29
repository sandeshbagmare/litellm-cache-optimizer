# First integration snapshot - 2026-11-29

This report records the first root-run JUnit artifact while module owners were still implementing and writing RED tests. It is a historical integration snapshot, not the final release gate or a claim that these observations remain unfixed. Ownership follows `IMPLEMENTATION_PLAN.md`.

## Recorded root run

Root supplied this exact invocation:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --cov=cacheopt --cov-report=json:artifacts/coverage.json --junitxml=artifacts/tests.xml .
```

- Artifact: `artifacts/tests.xml`; SHA-256 `0a1be20adc3dba2d7d0c5d18187aac1eee6c7630dc6121cf37b38635cc260dcb`.
- JUnit timestamp: `2026-11-29T11:10:28.365663+05:30`; elapsed `74.763` seconds.
- Actual result: **416 total; 357 passed; 56 failed; 3 skipped; 0 errors**.
- Of 56 failures, **25** were expected in-progress absence (B15 backend 8; B13 generator 17). The other **31** were dispatched to five owning module teams as actionable snapshot observations; owners may already have fixed them.
- The coordinator did not rerun the full suite and did not modify product source, tests, or shared configuration.

## Environment and final-owner gate

Root confirmed the repository `.venv` Python has real **LiteLLM 1.111.1** installed, with provider credentials absent. This supersedes earlier research-environment statements that LiteLLM was not installed; it does not imply any live provider request was made. Actual optional-dependency tests should use `.venv/Scripts/python.exe` and must not be called live-provider measurements.

Use `-p no:cacheprovider` for pytest because the old user pytest-cache ACL is inaccessible. Every notified owner was asked to run their final focused module tests with that interpreter, run Ruff and strict mypy for owned source, and report observed results before claiming completion. Do not repeat the whole suite until the root integration gate; root owns that run and publication decisions.

## Module counts from this artifact

| Module | Task | Owner | Passed | Failed | Skipped |
|---|---|---|---:|---:|---:|
| `tests.test_benchmark` | B12 | `/root/build_benchmark` | 23 | 1 | 1 |
| `tests.test_build_backend` | B15 | `backend owner; root integrates` | 0 | 8 | 1 |
| `tests.test_capabilities` | B02 | `/root/build_capabilities` | 42 | 0 | 0 |
| `tests.test_common` | B01 | `/root` | 4 | 0 | 1 |
| `tests.test_dashboard` | B08 | `dashboard owner` | 26 | 0 | 0 |
| `tests.test_evidence` | B05 | `/root/build_reports and evidence child` | 53 | 4 | 0 |
| `tests.test_gateway` | B09 | `/root/build_gateway` | 41 | 1 | 0 |
| `tests.test_generated` | B13 | `generated docs/plugin owner` | 0 | 17 | 0 |
| `tests.test_observer` | B07 | `/root/build_observer` | 8 | 5 | 0 |
| `tests.test_regression` | B10 | `/root/build_regression` | 32 | 0 | 0 |
| `tests.test_reports` | B05 | `/root/build_reports` | 7 | 9 | 0 |
| `tests.test_routing` | B11 | `routing owner` | 33 | 0 | 0 |
| `tests.test_scanner` | B03 | `scanner owner` | 24 | 0 | 0 |
| `tests.test_transform` | B04 | `/root/build_transform` | 18 | 0 | 0 |
| `tests.test_usage` | B06 | `/root/build_usage` | 46 | 11 | 0 |

## Failure groups and dispatch

Direct messages were sent to `/root/build_usage`, `/root/build_observer`, `/root/build_reports`, `/root/build_gateway`, and `/root/build_benchmark`. B05 explicitly resumed `/root/build_reports/evidence` and forwarded the four evidence cases; a direct coordinator gate message was then sent to that child as well. Backend/generator absence was reported to root as expected active work, without requesting premature correction of TDD tests.

### B12 - `tests.test_benchmark` - 1 failures

Owner: `/root/build_benchmark`.

Negative-control threshold drift: test line 164 patches `_MINIMUM_HIT_RATE=0.96`; the main gate fails as expected but at least one negative control still reports `cache_threshold_passed=True`. Reuse the same gate threshold for control classification.

Exact failing test IDs:

- `tests.test_benchmark::test_negative_controls_use_the_same_cache_threshold_as_the_main_gate`

### B15 - `tests.test_build_backend` - 8 failures

Owner: `backend owner; root integrates`.

Expected in-progress implementation absence at this snapshot: all eight cases fail because `_build_backend.py` had not yet been written. This is active TDD evidence, not a permanent backend-defect conclusion.

Exact failing test IDs:

- `tests.test_build_backend::test_wheel_inventory_metadata_and_independent_record_validation`
- `tests.test_build_backend::test_sdist_reconstructs_the_same_wheel_and_excludes_repository_tools`
- `tests.test_build_backend::test_prepared_metadata_is_the_installed_wheel_metadata`
- `tests.test_build_backend::test_missing_runtime_resource_fails_instead_of_shipping_incomplete_package[build_wheel]`
- `tests.test_build_backend::test_missing_runtime_resource_fails_instead_of_shipping_incomplete_package[build_sdist]`
- `tests.test_build_backend::test_metadata_cannot_escape_archive_paths[name-../escape]`
- `tests.test_build_backend::test_metadata_cannot_escape_archive_paths[version-../escape]`
- `tests.test_build_backend::test_unsupported_build_settings_are_explicit`

### B05 - `tests.test_evidence` - 4 failures

Owner: `/root/build_reports and evidence child`.

Four reason-preservation cases: line 345 expects `baseline_missing` for an unchanged-validator/304 state without prior assessment; line 361 expects `disputed_primary_sources`, `ambiguous_anchor`, or `login_page` for three unresolved source states. All four instead return `invalid_evidence`. Retain the scoped unresolved reason without upgrading the stored fact to confirmed.

Exact failing test IDs:

- `tests.test_evidence::test_304_without_prior_assessment_is_baseline_missing`
- `tests.test_evidence::test_unresolved_source_assessment_retains_the_reason_and_stored_fact[conflicting-sources-disputed_primary_sources]`
- `tests.test_evidence::test_unresolved_source_assessment_retains_the_reason_and_stored_fact[requires_assessment-ambiguous_anchor]`
- `tests.test_evidence::test_unresolved_source_assessment_retains_the_reason_and_stored_fact[authentication-wall-login_page]`

### B09 - `tests.test_gateway` - 1 failures

Owner: `/root/build_gateway`.

Line 287: an upstream JSON body advertises a Content-Length 50 bytes longer than its delivered body. Relay client did not raise the expected `http.client.IncompleteRead`. Preserve failed/partial framing rather than making truncation look like a complete response.

Exact failing test IDs:

- `tests.test_gateway::test_response_disconnect_stays_partial_and_fails_client_framing`

### B13 - `tests.test_generated` - 17 failures

Owner: `generated docs/plugin owner`.

Expected in-progress implementation absence at this snapshot: all 17 cases fail because `cacheopt.maintainer.generate` was not implemented. Do not relabel these as final artifact defects while the generator owner is still writing.

Exact failing test IDs:

- `tests.test_generated::test_generate_builds_standalone_manifests_and_full_evidence`
- `tests.test_generated::test_check_detects_drift_without_repairing_it`
- `tests.test_generated::test_bad_registry_never_writes_an_incomplete_payload[source]`
- `tests.test_generated::test_bad_registry_never_writes_an_incomplete_payload[claim]`
- `tests.test_generated::test_bad_registry_never_writes_an_incomplete_payload[technique]`
- `tests.test_generated::test_bad_registry_never_writes_an_incomplete_payload[url]`
- `tests.test_generated::test_bad_registry_never_writes_an_incomplete_payload[locator]`
- `tests.test_generated::test_parity_rejects_missing_links_claims_and_verification[verification]`
- `tests.test_generated::test_parity_rejects_missing_links_claims_and_verification[link]`
- `tests.test_generated::test_parity_rejects_missing_links_claims_and_verification[claim]`
- `tests.test_generated::test_parity_rejects_missing_links_claims_and_verification[case]`
- `tests.test_generated::test_parity_rejects_missing_links_claims_and_verification[both]`
- `tests.test_generated::test_rejects_unreviewed_plugin_files`
- `tests.test_generated::test_link_validation_prevents_scheme_and_path_escapes`
- `tests.test_generated::test_generated_site_escapes_registry_content_and_needs_no_remote_assets`
- `tests.test_generated::test_module_cli_returns_nonzero_for_missing_generated_content`
- `tests.test_generated::test_reproducible_generation_is_byte_identical`

### B07 - `tests.test_observer` - 5 failures

Owner: `/root/build_observer`.

Five cases: line 54 `flush(2)` returns False for declared-prefix fingerprint events; line 85 a malformed huge input counter erases an otherwise valid output/read event; line 98 Windows cannot unlink events.db after close (open handle); line 116 `origin` is absent after the privacy boundary; line 229 real-LiteLLM callback adapter module is not yet present. Preserve numeric counters/provenance without raw prompt persistence, close storage handles, and complete the optional adapter.

Exact failing test IDs:

- `tests.test_observer::test_declared_prefix_uses_shared_fingerprint_and_never_persists_bytes`
- `tests.test_observer::test_malformed_counter_does_not_erase_other_valid_counts`
- `tests.test_observer::test_storage_handles_are_released_on_close`
- `tests.test_observer::test_usage_states_and_native_provenance_survive_privacy_boundary`
- `tests.test_observer::test_real_custom_logger_hooks_count_final_usage_once`

### B05 - `tests.test_reports` - 9 failures

Owner: `/root/build_reports`.

Nine cases: line 80 lacks explicit `not attempted` coverage wording; four line-243 audit_id cases (None, empty string, 42, list) do not raise ValueError; three line-251 malformed-findings cases do not raise ValueError; `reports.py:304` calls math.isfinite on an enormous finite integer and raises OverflowError. Validate scope/findings and render finite huge integer measurements safely.

Exact failing test IDs:

- `tests.test_reports::test_review_escapes_untrusted_data_and_has_offline_accessible_controls`
- `tests.test_reports::test_review_rejects_missing_or_nonstring_audit_scope[None]`
- `tests.test_reports::test_review_rejects_missing_or_nonstring_audit_scope[]`
- `tests.test_reports::test_review_rejects_missing_or_nonstring_audit_scope[42]`
- `tests.test_reports::test_review_rejects_missing_or_nonstring_audit_scope[bad3]`
- `tests.test_reports::test_review_does_not_silently_omit_malformed_findings[None]`
- `tests.test_reports::test_review_does_not_silently_omit_malformed_findings[finding]`
- `tests.test_reports::test_review_does_not_silently_omit_malformed_findings[bad2]`
- `tests.test_reports::test_results_large_finite_integer_measurement_does_not_overflow`

### B06 - `tests.test_usage` - 11 failures

Owner: `/root/build_usage`.

Eleven cases, lines 322-405: unknown-format vetted input/output diagnostics lost; invalid stream output becomes absent; failed/completed terminal status becomes unknown; Bedrock streaming TTL partition lost; missing TTL partition marked complete; normalized supplied ordinary count lacks inconsistency warning; explicit ordinary null becomes a derived 20; Gemini total lacks inconsistency warning; DeepSeek hit+miss equation lacks warning; arbitrary unknown field name PRIVATE_PROMPT_CANARY leaks into structural diagnostics. Preserve unknown/invalid distinctions, equations, terminal/TTL evidence and privacy-safe field diagnostics.

Exact failing test IDs:

- `tests.test_usage::test_unknown_format_retains_vetted_numeric_diagnostics_without_guessing`
- `tests.test_usage::test_stream_invalid_counter_does_not_turn_into_absent`
- `tests.test_usage::test_failed_stream_is_not_complete_merely_because_initial_usage_exists`
- `tests.test_usage::test_successful_stream_terminal_status_is_retained`
- `tests.test_usage::test_bedrock_stream_preserves_ttl_enums_without_retaining_arbitrary_text`
- `tests.test_usage::test_missing_ttl_partition_is_not_upgraded_to_an_observed_zero`
- `tests.test_usage::test_normalized_ordinary_counter_is_validated_instead_of_silently_recomputed`
- `tests.test_usage::test_explicit_null_ordinary_is_preserved_in_normalized_schema`
- `tests.test_usage::test_gemini_four_part_equation_is_checked_without_changing_reported_counts`
- `tests.test_usage::test_deepseek_hit_miss_equation_is_checked_without_inventing_writes`
- `tests.test_usage::test_arbitrary_unknown_usage_field_names_never_leak_content`

## Recorded skips

- `tests.test_benchmark::test_real_provider_benchmark_is_separate_opt_in_evidence` - Paid provider benchmark is not explicitly enabled.
- `tests.test_build_backend::test_package_symlink_is_rejected` - Creating symlinks requires unavailable Windows permission
- `tests.test_common::test_path_checks_target_link` - OS does not permit unprivileged symlinks

## Limits

The initial XML triage did not rerun tests. Later authorized B02 focused rechecks are recorded separately below; the coordinator did not repeat the full suite. No coordinator-verified final owner gate, live provider compatibility, authenticated provider call, cache gain, latency gain or cost reduction is asserted. Any later owner fix or gate result must be recorded separately rather than rewriting what this initial artifact contained.

## Coordination continuation after permission transition

The original owner objects were preserved, but several were `pending_init`; `send_message` alone did not trigger a turn. At root direction, the coordinator explicitly called `collaboration.followup_task` for these original owners without resetting or duplicating their modules:

- B15 `/root/build_backend`: root `_build_backend.py`, own tests/report; expected initial RED retained; implementation resumed.
- B14 `/root/build_maintainer`: original root `maintainer/` location retained to keep refresh tooling outside wheel/plugin (stale src-layout brief noted); own tests/workflows/report resumed.
- B03 `/root/build_scanner`: original source/tests retained; critical serializer-binding regressions forwarded.
- B11 `/root/build_routing`: current implementation retained; installed LiteLLM enum/JSON inventory and final focused report resumed.
- B08 `/root/build_dashboard`: current implementation retained; Observer-envelope/metric cohort review resumed.
- B06 `/root/build_usage`, B07 `/root/build_observer`, B05 `/root/build_reports`, B10 `/root/build_regression`, B04 `/root/build_transform`, B09 `/root/build_gateway`, B12 `/root/build_benchmark`: explicitly resumed in place; initial failure details and focused final-gate instructions reiterated.

All were instructed to use `.venv/Scripts/python.exe`, `pytest -p no:cacheprovider`, owned-file Ruff and strict mypy, record actual results in their own reports, and leave whole-suite execution to root. Owner acknowledgments report progress, not a coordinator-verified final release gate. Root separately mentioned a later interim run of 371 passed / 55 failed / 3 skipped; this report preserves the earlier XML counts above and does not substitute those interim numbers for a fresh artifact assessment.

Critical security relays:

1. Scanner/transform: `tests/test_security_integration.py::test_changed_serializer_binding_cannot_be_auto_proposed` covers shared alias mutation (`alias=json; alias.dumps=lambda payload:'fixed'`), assignment expression rebinding (`json := SimpleNamespace(...)`), and `with ... as json` rebinding. Subsequent `json.dumps` in prompt construction must not receive `sort_keys=True`; accepted apply must independently rederive/reject stale or fabricated unsafe proposals. Scanner and transform owners were both notified; scanner owner reports shared-identity taint cases fixed and additional binding cases under review.
2. Gateway: actual-LiteLLM security review reported nested `user_config.model_list[*].litellm_params.api_base` overriding the intended route. The reconstructed payload was forwarded to gateway owner and the original `/root/review_security/gateway_security` delegate was explicitly resumed for exact-evidence handoff. Also forwarded: short Content-Length EOF being mislabeled success, and native usage handed to Observer without canonical normalization. Gateway owner acknowledged all three fixes in progress. Coordinator did not rerun these security probes or claim their evidence as its own.
3. Observer peers: dashboard and regression owners identified preservation/cohort issues around origin, usage states, schema and sanitized warning counts. These were relayed to Observer; peers retain their own source ownership and tests.

B14/backend/generator artifact API handshake was relayed directly: maintainer `validate_package_artifact(path)` will check the produced wheel/sdist/plugin ZIP once the respective owners provide filenames/APIs; no duplicate builders were introduced.

Root later authorized a narrow B02 source correction in addition to report coordination: remove seven Python-embedded supplemental provider facts to keep emitted capability rules wholly registry-derived. Those providers remain inventory-only source links; canonical knowledge stays 58 claims/28 techniques with unchanged source/package hash. B02 correction observed 11 RED failures then 43 GREEN focused tests, plus clean Ruff and strict mypy; see updated B02 report. No other product source was edited by this coordinator, no full suite was rerun, and no commits/shared configuration edits were made.

### Owner-reported focused progress (not a root gate)

These are messages from resumed owners, not independently rerun whole-project results. Later reports supersede interim counts; root must verify the final integrated source.

| Owner | Latest reported focused result | Remaining handoff |
|---|---|---|
| B02 capabilities | 43 passed; Ruff/strict mypy clean; independent revised-parity review found no material defect | Backend wheel inclusion and root integration gate |
| B03 scanner | 28 passed after shared json module-identity mutation fix; Ruff/mypy clean | Walrus/with-target security cases and final report |
| B04 transform | Latest 40 own cases passed after focused RED fixes; shared security slice also passing; actual Windows DACL/junction containment cases passed | Final coverage/static checks/report in progress |
| B05 reports/evidence | Final 84 passed (21 reports + 63 evidence); Ruff/mypy clean after both independent-review fixes | B05/B05-evidence reports updated; root final integration gate |
| B06 usage | Final 72 passed / 0 skipped; Ruff/mypy clean; B06 report and artifacts/test-runs/d6da4599c6464d6bac23f768e8037335.json written | Root gate; three documented upstream Pydantic warnings; proxy formats sent to gateway; zero provider calls |
| B07 observer | Resumed with original progress | Final preservation/SQLite/callback focused gate/report awaited |
| B08 dashboard | Final 43 passed; Ruff/mypy clean; B08 report written; actual local synthetic B06-B07-B08 integration and Edge HTML QA passed | Root gate; full suite/provider calls/promtool parser explicitly deferred |
| B09 gateway | Final 60 passed (58 gateway + 2 security regressions); owned Ruff/mypy clean; B09 report written | Root gate; local synthetic timing explicitly not provider performance |
| B10 regression | Final 79 regression passed; closest CLI integration 105 passed / 1 symlink skip; Ruff/mypy clean; B10 report written | Root gate; zero provider calls |
| B11 routing | 42 passed; Ruff/mypy clean; installed inventory read without importing LiteLLM | Independent review/report |
| B12 benchmark | Final 27 passed / 1 paid-live skip; Ruff/mypy clean; B12 report written | Root gate; no official-provider calls (two local loopback LiteLLM requests only) |
| B14 maintainer | Final 61 passed; Ruff/mypy four files clean; 403/505 measured statements; 165 generated files parity 0 errors | B14 report written; root gate; successful_refresh remains null, no remote issue/Pages/Actions/provider claims |
| B15 backend | Original 8-fail/1-skip RED retained; root backend implementation resumed | Actual artifacts/offline install focused gate/report |

### Readiness caveat after independent review

B05's reviewer found two new blockers despite the previous green focused suite: JSON-quoted `api_key` and `Authorization: Basic` credential remainder were not fully redacted; normalized artifacts omitted an invalid `report_at`, permitting re-render revalidation to lose that invalidity and confirm a stored fact. Root was notified immediately. Evidence child and reports owner resumed focused RED/GREEN fixes and integration regressions. The earlier 77-pass count is not a final-readiness claim.

B02's revised registry-only implementation received a fresh independent read-only review with no material factual-escape/parity/scope defect; source and packaged hashes were recomputed equal. Root retains final whole-project validation responsibility.

## Subsequent root integrated gate (separate snapshot)

Root later reran the integrated suite after original owners resumed. The coordinator read the newly overwritten JUnit and coverage artifacts without running tests:

- Current JUnit `artifacts/tests.xml`: SHA-256 `c6bbc14ce6a1d400e22901f3de90cd8f7761ff29f0ce46c1ae935742c33f0e74`; timestamp `2026-11-29T11:39:40.983217+05:30`.
- **718 total; 711 passed; 1 failed; 6 skipped; 0 errors**. JUnit suite duration `63.871` seconds; root reported process run `64.12` seconds.
- Current coverage: 3593 covered / 3892 measured statements, 299 missed, 3 excluded; exact 92.31757451181912%, displayed 92%.
- Root separately reported all-source Ruff and strict mypy across 23 files clean. Seventeen upstream Pydantic ReadOnly warnings remain visible and are not suppressed.
- Sole failed test: `tests/test_transform.py::test_candidate_size_limit_is_checked_before_installation`, test line 513. It sets `_LIMIT = len(original) + 1`, then expects ValueError before installation; the recorded in-flight source did not raise.
- Coordinator explicitly resumed B04 with the exact failure. B04 subsequently reported the exact focused command `.venv\Scripts\python.exe -m pytest tests/test_transform.py::test_candidate_size_limit_is_checked_before_installation -q -p no:cacheprovider --tb=short` returned **1 passed in 0.71s**, exit 0. It identifies the root snapshot as catching its intentional RED before the preflight candidate/guard-size fix. Final B04 focused report is still a separate handoff.
- Root observed an unclosed SQLite connection ResourceWarning in CLI test `test_dashboard_opens_existing_sqlite_readonly`; coordinator asked the CLI owner to explicitly close the owned fixture/lifecycle rather than suppress the warning. Root final readback must establish resolution.
- Root still needs the generated LICENSE inclusion change and final generated-content parity repeat. This 711/1/6 snapshot is **not a release-gate pass**.

B05 has since completed both independent-review fixes: final focused 84 passed (21 reports + 63 evidence), clean owned Ruff/strict mypy, and reports updated. New regressions verify quoted credential/Basic/Bearer redaction and invalid-report-time round-trip preservation. These are owner-reported local results; root owns the final integrated readback. B09 reports final 60 focused passed and B14 reports final 61 focused passed, with their detailed limits in B09/B14 reports. The coordinator did not rerun a full suite or modify peer source.
