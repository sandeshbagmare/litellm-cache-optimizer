"""Evidence files record scoped assessments, not proof that an HTTP fetch succeeded."""

from __future__ import annotations

import copy
import json
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from cacheopt.evidence import validate_verification, verification_template


def assessed(claim_id: str = "OPENAI_PREFIX", outcome: str = "confirmed") -> dict[str, Any]:
    """Make a declared semantic assessment against a real registered claim."""
    record = verification_template([claim_id])["records"][0]
    now = datetime.now(UTC).isoformat()
    record.update(
        checked_at=now,
        retrieved_at=now,
        source_status="fetched",
        retrieval_method="page_fetch",
        outcome=outcome,
        live_assertion=record["stored_assertion"],
        evidence_summary="The scoped source section supports the stored prefix assertion.",
        assessed_by="test assessor",
        method="agent-assessed",
        reason=None,
        resolved_urls=list(record["source_urls"]),
    )
    return record


def test_template_includes_every_applicable_claim_as_unverified() -> None:
    template = verification_template(["OPENAI_PREFIX", "ANTHROPIC_ORDER", "OPENAI_PREFIX"])
    assert template["applicable_claim_ids"] == ["OPENAI_PREFIX", "ANTHROPIC_ORDER"]
    assert len(template["records"]) == 2
    record = template["records"][0]
    assert record["outcome"] == "unverified"
    assert record["reason"] == "not_attempted"
    assert record["source_freshness"] == "unknown"
    assert record["checked_at"] is None
    assert record["stored_verified_at"] == "2026-11-29"
    assert record["source_urls"] == ["https://developers.openai.com/api/docs/guides/prompt-caching"]


def test_missing_claims_stay_in_the_denominator() -> None:
    result = validate_verification([assessed()], ["OPENAI_PREFIX", "ANTHROPIC_ORDER"])
    assert result["denominator"] == 2
    assert result["counts"] == {"confirmed": 1, "changed": 0, "unverified": 1}
    assert result["coverage"] == 0.5
    assert result["records"][1]["reason"] == "not_attempted"
    assert result["records"][1]["stored_assertion"]


def test_fetch_or_changed_bytes_cannot_confirm_without_semantic_assessment() -> None:
    record = assessed()
    record.update(evidence_summary="", method="http-fetch", source_status="changed-content")
    result = validate_verification([record], ["OPENAI_PREFIX"])
    assert result["counts"] == {"confirmed": 0, "changed": 0, "unverified": 1}
    assert "semantic_assessment_required" in result["records"][0]["errors"]


def test_changed_page_with_unchanged_claim_is_confirmed() -> None:
    record = assessed()
    record["source_status"] = "changed-content"
    result = validate_verification([record], ["OPENAI_PREFIX"])
    assert result["records"][0]["outcome"] == "confirmed"
    assert result["records"][0]["source_freshness"] == "unknown"


def test_changed_claim_requires_concrete_replacement_and_invalidates_its_plan_only() -> None:
    changed = assessed(outcome="changed")
    changed.update(
        live_assertion="The scoped provider rule is different in this simulated assessment.",
        discrepancy="The documented lookup rule changed.",
        run_override="Use the new documented rule only after regenerating the plan.",
        affected_finding_ids=["prefix-plan"],
    )
    result = validate_verification(
        {
            "records": [changed, assessed("ANTHROPIC_ORDER")],
            "findings": [
                {"id": "prefix-plan", "evidence": ["OPENAI_PREFIX"]},
                {"id": "unrelated-plan", "evidence": ["ANTHROPIC_ORDER"]},
            ],
        },
        ["OPENAI_PREFIX", "ANTHROPIC_ORDER"],
    )
    assert result["counts"] == {"confirmed": 1, "changed": 1, "unverified": 0}
    assert result["invalidated_finding_ids"] == ["prefix-plan"]
    assert result["records"][0]["run_override"].startswith("Use the new")


def test_same_assertion_cannot_be_reported_as_changed() -> None:
    record = assessed(outcome="changed")
    record.update(discrepancy="Bytes changed", run_override="Stored assertion")
    result = validate_verification([record], ["OPENAI_PREFIX"])
    assert result["records"][0]["outcome"] == "unverified"
    assert "changed_assertion_required" in result["records"][0]["errors"]


@pytest.mark.parametrize("reason", ["timeout", "http_404", "rate_limit", "tool_unavailable"])
def test_unreachable_retains_dated_stored_fallback(reason: str) -> None:
    record = verification_template(["OPENAI_PREFIX"])["records"][0]
    record.update(source_status="unreachable", reason=reason)
    result = validate_verification([record], ["OPENAI_PREFIX"])
    row = result["records"][0]
    assert row["outcome"] == "unverified"
    assert row["reason"] == reason
    assert row["stored_verified_at"] == "2026-11-29"
    assert row["stored_assertion"].startswith("Reuse requires")


@pytest.mark.parametrize(
    "change",
    [
        {"scope": "nearby model / compatible endpoint"},
        {"checked_at": "2026-02-30T12:00:00+00:00"},
        {"checked_at": "2026-11-29T12:00:00"},
        {"checked_at": (datetime.now(UTC) + timedelta(days=1)).isoformat()},
        {"retrieved_at": (datetime.now(UTC) + timedelta(days=1)).isoformat()},
        {"stored_verified_at": "2020-01-01"},
        {"retrieval_method": "search_snapshot"},
        {"source_status": "unreachable"},
        {"source_status": "unchanged-validator"},
        {"locators": []},
        {"method": "deterministic-pattern-check"},
        {"source_freshness": "origin_validated"},
    ],
)
def test_unsupported_or_incomplete_evidence_cannot_confirm(change: dict[str, object]) -> None:
    record = assessed()
    record.update(change)
    result = validate_verification([record], ["OPENAI_PREFIX"])
    assert result["counts"]["unverified"] == 1
    assert result["records"][0]["errors"]


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "http://developers.openai.com/api/docs/guides/prompt-caching",
        "https://localhost/api/docs/guides/prompt-caching",
        "https://127.0.0.1/api/docs/guides/prompt-caching",
        "https://developers.openai.com.evil.invalid/api/docs/guides/prompt-caching",
        "https://developers.openai.com/unrelated-page",
        "https://example.invalid/api/docs/guides/prompt-caching",
        "https://username:URL_SECRET@developers.openai.com/api/docs/guides/prompt-caching",
        "https://developers.openai.com/api/docs/guides/prompt-caching?api_key=URL_SECRET",
        "https://developers.openai.com/api/docs/guides/prompt-caching#URL_SECRET",
    ],
)
def test_unregistered_or_secret_bearing_urls_are_rejected_without_echoing(url: str) -> None:
    record = assessed()
    record.update(source_urls=[url], resolved_urls=[url], authorization="Bearer EXTRA_SECRET")
    result = validate_verification([record], ["OPENAI_PREFIX"])
    assert result["records"][0]["outcome"] == "unverified"
    serialized = json.dumps(result)
    assert "URL_SECRET" not in serialized
    assert "EXTRA_SECRET" not in serialized
    assert "javascript:" not in serialized
    assert result["records"][0]["source_urls"] == [
        "https://developers.openai.com/api/docs/guides/prompt-caching"
    ]


def test_unregistered_resolved_redirect_is_rejected() -> None:
    record = assessed()
    record["resolved_urls"] = ["https://developers.openai.com/login"]
    result = validate_verification([record], ["OPENAI_PREFIX"])
    assert result["records"][0]["outcome"] == "unverified"
    assert "invalid_resolved_urls" in result["records"][0]["errors"]


def test_unknown_duplicate_and_extraneous_records_are_visible_and_not_counted() -> None:
    record = assessed()
    result = validate_verification(
        [record, copy.deepcopy(record), {"claim_id": "unrelated"}],
        ["OPENAI_PREFIX", "UNKNOWN_CLAIM"],
    )
    assert result["denominator"] == 2
    assert result["counts"] == {"confirmed": 0, "changed": 0, "unverified": 2}
    assert "duplicate_claim_record" in result["errors"]
    assert "unexpected_claim_record" in result["errors"]
    assert result["unresolved_claim_ids"] == ["UNKNOWN_CLAIM"]


@pytest.mark.parametrize("records", [None, 12, "records", {"records": "wrong"}, [12]])
def test_malformed_evidence_has_visible_errors_and_missing_fallback(records: object) -> None:
    result = validate_verification(records, ["OPENAI_PREFIX"])
    assert result["denominator"] == 1
    assert result["counts"]["unverified"] == 1
    assert result["errors"]


def test_dependency_closure_includes_missing_rows_and_invalidates_transitive_plan(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import cacheopt.evidence as evidence

    registry = {
        "claims": [
            {
                "id": "PARENT",
                "scope": "specific deployment",
                "provider": "openai",
                "assertion": "Parent assertion",
                "as_of": "2026-11-29",
                "sources": [
                    {
                        "url": "https://developers.openai.com/api/docs/guides/prompt-caching",
                        "locator": "Prefix",
                        "check": "Check prefix",
                    }
                ],
                "depends_on": ["CHILD"],
            },
            {
                "id": "CHILD",
                "scope": "specific deployment",
                "provider": "openai",
                "assertion": "Child assertion",
                "as_of": "2026-11-29",
                "sources": [
                    {
                        "url": "https://developers.openai.com/api/docs/guides/prompt-caching",
                        "locator": "Prefix",
                        "check": "Check prefix",
                    }
                ],
            },
        ]
    }
    monkeypatch.setattr(evidence, "knowledge", lambda: copy.deepcopy(registry))
    template = verification_template(["PARENT"])
    assert template["applicable_claim_ids"] == ["PARENT", "CHILD"]
    child = template["records"][1]
    now = datetime.now(UTC).isoformat()
    child.update(
        checked_at=now,
        retrieved_at=now,
        retrieval_method="page_fetch",
        source_status="fetched",
        outcome="changed",
        live_assertion="New child rule",
        evidence_summary="The exact scoped source now states the new child rule.",
        assessed_by="test assessor",
        method="agent-assessed",
        discrepancy="Child rule changed",
        run_override="Regenerate dependent plan",
        resolved_urls=list(child["source_urls"]),
    )
    result = validate_verification(
        {
            "records": [child],
            "findings": [
                {"id": "dependent-plan", "evidence": ["PARENT"]},
                {"id": "unrelated-plan", "evidence": ["OTHER"]},
            ],
        },
        ["PARENT"],
    )
    assert result["counts"] == {"confirmed": 0, "changed": 1, "unverified": 1}
    assert result["denominator"] == 2
    assert result["invalidated_finding_ids"] == ["dependent-plan"]


def test_validation_does_not_mutate_input_and_omits_unrecognized_fields() -> None:
    record = assessed()
    record["prompt"] = "PRIVATE_PROMPT"
    original = copy.deepcopy(record)
    result = validate_verification([record], ["OPENAI_PREFIX"])
    assert record == original
    assert "PRIVATE_PROMPT" not in json.dumps(result)


def test_empty_applicable_scope_is_explicit_without_fake_perfect_fraction() -> None:
    result = validate_verification([], [])
    assert result["denominator"] == 0
    assert result["coverage"] is None
    assert result["counts"] == {"confirmed": 0, "changed": 0, "unverified": 0}


@pytest.mark.parametrize(
    "key,value",
    [
        ("outcome", []),
        ("outcome", {}),
        ("source_freshness", []),
        ("source_freshness", {}),
        ("source_status", []),
        ("checked_at", {}),
        ("resolved_urls", [12]),
        ("locators", [{}]),
    ],
)
def test_malformed_record_fields_are_unverified_instead_of_raising(key: str, value: object) -> None:
    record = assessed()
    record[key] = value
    result = validate_verification([record], ["OPENAI_PREFIX"])
    assert result["records"][0]["outcome"] == "unverified"
    assert result["records"][0]["errors"]


def test_evidence_prose_redacts_credentials_and_signed_url_query() -> None:
    record = assessed()
    record["evidence_summary"] = (
        "Assessed source; Authorization: Bearer PROSE_SECRET "
        "https://developers.openai.com/api/docs/guides/prompt-caching?token=QUERY_SECRET"
    )
    result = validate_verification([record], ["OPENAI_PREFIX"])
    assert "PROSE_SECRET" not in json.dumps(result)
    assert "QUERY_SECRET" not in json.dumps(result)


def test_declared_affected_ids_cannot_invalidate_unrelated_explicit_findings() -> None:
    changed = assessed(outcome="changed")
    changed.update(
        live_assertion="A different simulated scoped assertion",
        discrepancy="Scoped rule changed",
        run_override="Regenerate proposal",
        affected_finding_ids=["unrelated-plan"],
    )
    result = validate_verification(
        {
            "records": [changed],
            "findings": [
                {"id": "dependent-plan", "evidence": ["OPENAI_PREFIX"]},
                {"id": "unrelated-plan", "evidence": ["ANTHROPIC_ORDER"]},
            ],
        },
        ["OPENAI_PREFIX"],
    )
    assert result["invalidated_finding_ids"] == ["dependent-plan"]


def test_304_without_prior_assessment_is_baseline_missing() -> None:
    record = assessed()
    record["source_status"] = "unchanged-validator"
    result = validate_verification([record], ["OPENAI_PREFIX"])
    assert result["records"][0]["outcome"] == "unverified"
    assert result["records"][0]["reason"] == "baseline_missing"


@pytest.mark.parametrize(
    "state,reason",
    [
        ("conflicting-sources", "disputed_primary_sources"),
        ("requires_assessment", "ambiguous_anchor"),
        ("authentication-wall", "login_page"),
    ],
)
def test_unresolved_source_assessment_retains_the_reason_and_stored_fact(
    state: str,
    reason: str,
) -> None:
    record = assessed()
    record.update(source_status=state, reason=reason)
    result = validate_verification([record], ["OPENAI_PREFIX"])
    row = result["records"][0]
    assert row["outcome"] == "unverified"
    assert row["reason"] == reason
    assert row["stored_assertion"].startswith("Reuse requires")


def test_retrieval_after_assessment_and_later_than_report_are_rejected() -> None:
    record = assessed()
    record["checked_at"] = (datetime.now(UTC) - timedelta(seconds=10)).isoformat()
    result = validate_verification([record], ["OPENAI_PREFIX"])
    assert "retrieval_after_assessment" in result["records"][0]["errors"]
    record = assessed()
    result = validate_verification(
        {
            "records": [record],
            "report_at": (datetime.now(UTC) - timedelta(seconds=10)).isoformat(),
        },
        ["OPENAI_PREFIX"],
    )
    assert result["records"][0]["outcome"] == "unverified"
    assert "invalid_checked_at" in result["records"][0]["errors"]


def test_finding_map_derives_exact_per_claim_links_for_all_outcomes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import cacheopt.evidence as evidence

    registry = evidence.knowledge()
    for claim in registry["claims"]:
        if claim["id"] == "OPENAI_PREFIX":
            claim["depends_on"] = ["OPENAI_USAGE"]
    monkeypatch.setattr(evidence, "knowledge", lambda: copy.deepcopy(registry))
    changed = assessed(outcome="changed")
    changed.update(
        live_assertion="A different simulated scoped assertion",
        discrepancy="Scoped rule changed",
        run_override="Regenerate proposal",
        affected_finding_ids=["attacker-plan"],
    )
    confirmed = assessed("ANTHROPIC_ORDER")
    confirmed["affected_finding_ids"] = ["attacker-plan"]
    result = validate_verification(
        {
            "records": [changed, confirmed],
            "findings": [
                {"id": "prefix-plan", "evidence": ["OPENAI_PREFIX"]},
                {"id": "anthropic-plan", "evidence": ["ANTHROPIC_ORDER"]},
            ],
        },
        ["OPENAI_PREFIX", "ANTHROPIC_ORDER"],
    )
    rows = {row["claim_id"]: row for row in result["records"]}
    assert rows["OPENAI_PREFIX"]["outcome"] == "changed"
    assert rows["OPENAI_PREFIX"]["affected_finding_ids"] == ["prefix-plan"]
    assert rows["OPENAI_USAGE"]["outcome"] == "unverified"
    assert rows["OPENAI_USAGE"]["affected_finding_ids"] == ["prefix-plan"]
    assert rows["ANTHROPIC_ORDER"]["outcome"] == "confirmed"
    assert rows["ANTHROPIC_ORDER"]["affected_finding_ids"] == ["anthropic-plan"]
    assert result["invalidated_finding_ids"] == ["prefix-plan"]


@pytest.mark.parametrize(
    "prose,canary",
    [
        ('Scoped evidence {"api_key": "JSON_SECRET_CANARY"}', "JSON_SECRET_CANARY"),
        ("Scoped evidence Authorization: Basic BASIC_SECRET_CANARY", "BASIC_SECRET_CANARY"),
    ],
)
def test_assessment_prose_redacts_quoted_credentials_and_complete_auth_values(
    prose: str,
    canary: str,
) -> None:
    record = assessed()
    record["evidence_summary"] = prose
    first = validate_verification([record], ["OPENAI_PREFIX"])
    assert canary not in json.dumps(first)
    assert canary not in json.dumps(validate_verification(first, ["OPENAI_PREFIX"]))


@pytest.mark.parametrize(
    "report_at",
    [
        "bad SECRET_TIMESTAMP_CANARY",
        (datetime.now(UTC) + timedelta(days=1)).isoformat(),
    ],
)
def test_invalid_report_timestamp_cannot_be_laundered_by_revalidation(report_at: str) -> None:
    first = validate_verification(
        {"records": [assessed()], "report_at": report_at}, ["OPENAI_PREFIX"]
    )
    assert first["valid"] is False
    assert "invalid_report_timestamp" in first["errors"]
    second = validate_verification(first, ["OPENAI_PREFIX"])
    assert second["valid"] is False
    assert "invalid_report_timestamp" in second["errors"]
    assert "SECRET_TIMESTAMP_CANARY" not in json.dumps(second)
    third = validate_verification(second, ["OPENAI_PREFIX"])
    assert third["valid"] is False


def test_valid_report_timestamp_survives_normalization() -> None:
    record = assessed()
    report_at = datetime.now(UTC).isoformat()
    first = validate_verification({"records": [record], "report_at": report_at}, ["OPENAI_PREFIX"])
    assert first["valid"] is True
    assert first["report_at"] == report_at
    second = validate_verification(first, ["OPENAI_PREFIX"])
    assert second["valid"] is True
    assert second["report_at"] == report_at
