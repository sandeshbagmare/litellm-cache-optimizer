# B05 evidence validator handoff

Implemented `src/cacheopt/evidence.py` and `tests/test_evidence.py`; no shared configuration or peer module changes, no commits. Input knowledge is loaded from `capabilities.knowledge()` and is never modified.

## Public API and artifact shape

- `verification_template(claim_ids: list[str]) -> dict[str, Any]`: deduplicates ordered IDs, resolves each registry claim's optional `depends_on` list transitively, and emits `{schema_version: 1, created_at, applicable_claim_ids, records}`. Every applicable claim starts `unverified` / `not_attempted`, with its registered provider, exact scope string, stored assertion/date, focused locators/check question and public source locations. Unknown references remain explicit rows.
- `validate_verification(records: object, claim_ids: list[str]) -> dict[str, Any]`: accepts a record list or the template envelope. The supplied `claim_ids` and trusted registry dependency closure are the denominator authority. Output contains normalized `records`, `counts: {confirmed, changed, unverified}`, `denominator`, `coverage`, `unresolved_claim_ids`, `invalidated_finding_ids`, generic `errors`, `valid`, and `complete`, in addition to schema/time/applicable fields.
- Coverage is `(confirmed + changed) / denominator`, or `null` for no applicable claims. Missing records become visibly unverified; duplicate, unknown, malformed or extraneous evidence is surfaced. `valid` concerns artifact structure; `complete` also requires zero unverified claims.
- Optional envelope `findings: [{id, evidence: [claim IDs]}]` computes direct/transitive per-claim `affected_finding_ids` for every outcome as well as changed-rule impact. It takes precedence over raw declared row links, preventing unrelated or attacker-supplied finding links from surviving normalization or invalidating an unrelated explicit plan. Without that mapping, declared row links are preserved and changed rows' links form the invalidation handoff. Optional `report_at` enforces a final report timestamp bound and survives normalization: parseable timestamps are canonical ISO; malformed non-null input becomes the safe literal `invalid`, preserving invalidity through repeated validation without echoing raw timestamp data. Output `created_at` is validation time.

Each normalized row keeps `claim_id`, `provider`, `scope`, `stored_assertion`, `stored_verified_at`, `source_urls`, `resolved_urls`, `locators`, `check_question`, `checked_at`, `retrieved_at`, `retrieval_method`, `source_status`, `source_freshness`, `freshness_evidence`, `source_revision`, `content_digest`, `observed_source_date`, `outcome`, `reason`, `live_assertion`, `evidence_summary`, `assessed_by`, `method`, `discrepancy`, `run_override`, `affected_finding_ids`, and row `errors`.

## Implemented boundaries

`confirmed` / `changed` requires an explicit agent/human semantic assessment, a page-fetch representation, a real aware assessment timestamp, a concrete live assertion and supporting summary, locators, and exact registered source coverage. A changed assertion additionally requires a genuinely different statement, discrepancy and run override. HTTP availability, changed bytes, deterministic pattern checks, search snapshots, unresolved anchors/conflicts/login pages and 304 without a supported prior assessment cannot confirm a source claim. A 304 yields `baseline_missing`; unresolved checks retain their stated reason and dated stored fallback. Source freshness remains unknown unless explicit freshness evidence and retrieval time are supplied.

Only exact trusted registry source paths/fragments are accepted, including resolved locations. Arbitrary same-host paths, suffix hosts, local/IP URLs, non-HTTPS schemes, credentials, and unregistered query/fragment additions are rejected. Emitted source locations omit query data; unknown input fields are discarded; returned errors do not echo attacker data. Assessment prose redacts URL credentials/query data, quoted JSON and ordinary credential assignments, and complete Authorization/Proxy-Authorization values including Basic and Bearer schemes. Impossible/future/naive/out-of-order timestamps, mismatched stored scope/provider/assertion/date, malformed individual fields and absent evidence downgrade to unverified instead of gaining certainty.

## Observed TDD and final focused verification

Initial test execution was RED because the module did not exist. Subsequent targeted RED runs exposed malformed enum fields raising `TypeError`, incomplete Bearer redaction, loss of explicit unresolved-source reasons, and raw per-row finding links surviving an explicit findings map. An independent review then found quoted-key/Basic credential leaks and loss of report timestamp validity on revalidation; five new RED cases reproduced these problems before their fixes. All regression tests were retained and fixes verified.

Final commands after the permission transition:

```text
.venv/Scripts/python.exe -m pytest tests/test_evidence.py -q -p no:cacheprovider
63 passed in 0.92s
.venv/Scripts/python.exe -m mypy --strict src/cacheopt/evidence.py
Success: no issues found in 1 source file
.venv/Scripts/python.exe -m ruff check src/cacheopt/evidence.py tests/test_evidence.py
All checks passed!
```

Tests cover missing applicable evidence, deduplication, unknown and malformed records, direct/transitive dependencies, relevant versus unrelated plan invalidation, confirmed/same-claim changed-page/changed-claim distinctions, 404/timeout/rate-limit/tool failures, disputed sources, ambiguous anchors, authentication walls, unsupported 304 reuse, malicious URLs/redirects, secrets, immutable input, scope/time/freshness checks, and empty-scope coverage.

## Earlier broad run during parallel construction

An earlier `python -m pytest -q` observed **286 passed, 53 failed, 2 skipped** while peers were editing. All evidence tests then present passed. This run is not a current whole-repository gate. The coordinator owns the final full-suite run, and explicitly requested no additional full-suite run from this worker.

Failures by owning module/test name (parameter variants grouped):

- reports (9): `test_review_escapes_untrusted_data_and_has_offline_accessible_controls`; `test_review_rejects_missing_or_nonstring_audit_scope` (4 variants); `test_review_does_not_silently_omit_malformed_findings` (3 variants); `test_results_large_finite_integer_measurement_does_not_overflow`.
- routing (33; module not yet present): `test_python_aliases_are_inventory_not_target_execution`; `test_dynamic_environment_and_wrappers_stay_unresolved`; `test_yaml_deployments_keep_aliases_and_unknown_custom_routes`; `test_yaml_runtime_models_and_non_litellm_text_are_not_guessed`; `test_native_sdk_base_override_never_proves_hosted_provider`; `test_parse_failures_and_excluded_directories_are_reported_safely`; `test_missing_root_is_actionable`; `test_installed_enum_is_parsed_without_importing_package`; `test_callback_and_proxy_guides_declare_different_transport_scopes`; `test_unsourced_client_configuration_paths_have_no_invented_recipe` (3); `test_claude_style_is_a_protocol_guide_and_never_a_config_rewrite`; `test_unknown_guide_mode_is_actionable`; `test_final_native_zero_verifies_evidence_but_does_not_claim_cache_hit`; `test_missing_final_route_evidence_is_inconclusive` (6); `test_invalid_native_cache_counters_do_not_verify` (5); `test_normalized_only_zero_is_not_native_evidence`; `test_expected_provider_model_and_protocol_mismatches_fail`; `test_observation_verifier_does_not_echo_arbitrary_values`; `test_malformed_observation_is_inconclusive` (4).
- transform (11; scanner audit-root / target-root mismatch): `test_accepted_change_has_executable_existing_framework_guard_and_exact_rollback`; `test_unaccepted_decisions_create_no_files` (reject, question); `test_only_accepted_subset_changes`; `test_bom_crlf_unicode_and_trailing_comma_preserve_untouched_bytes`; `test_no_framework_blocks_edit_even_when_report_claims_pytest`; `test_unittest_convention_produces_running_guard`; `test_journal_and_guard_contain_no_source_canary`; `test_rollback_refuses_post_edit_changes_without_touching_guard`; `test_journal_outside_root_and_traversal_are_refused`; `test_partial_apply_failure_restores_already_written_files`.

## Limits

No source was fetched and no provider request was made by this validator or test suite. These are deterministic artifact-validation tests, not semantic/source-origin attestations or provider measurements. A structurally valid file cannot prove actual browsing, assessor identity, model support or scientific truth. Known registry scope strings are preserved exactly; unknown models gain no inherited eligibility. 304 assessment reuse is deliberately unsupported, so a fresh assessment is required. The current registry has flat claims; optional dependency behavior is tested against a controlled registry fixture. The caller must supply the correct applicable IDs and finding links before assessment, and the transformation owner must enforce invalidated-plan refusal.
