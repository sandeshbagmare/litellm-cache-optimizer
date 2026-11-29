"""Normalize run-owned source assessments without fetching or attesting to truth.

Only registered public source locations are accepted. A complete record describes an
assessment; structural validation cannot establish that its assessor read the source.
"""

from __future__ import annotations

import re
from datetime import UTC, date, datetime
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from .capabilities import knowledge
from .common import utc_now

_ID = re.compile(r"[A-Z][A-Z0-9_]{0,127}\Z")
_URL = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_AUTH = re.compile(
    r"""(?i)["']?\b(?:proxy-)?authorization["']?\s*[:=]\s*"""
    r"""(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\r\n]+)"""
)
_SECRET = re.compile(
    r"""(?i)["']?\b(?:api[_-]?key|access[_-]?token|password|secret)["']?\s*[:=]\s*"""
    r"""(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\s,;}]+)"""
    r"|\b(?:Bearer|Basic)\s+\S+"
)
_SOURCE_STATES = {
    "not_attempted",
    "fetched",
    "unchanged-validator",
    "changed-content",
    "unreachable",
    "rejected",
    "authentication-wall",
    "rate-limited",
    "tool-unavailable",
    "conflicting-sources",
    "requires_assessment",
}


def _strings(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str) and item.strip()]


def _registry() -> dict[str, dict[str, Any]]:
    claims = knowledge().get("claims", [])
    return {
        item["id"]: item
        for item in claims
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }


def _closure(ids: list[str], registry: dict[str, dict[str, Any]]) -> list[str]:
    result: list[str] = []

    def visit(claim_id: str) -> None:
        if claim_id in result:
            return
        result.append(claim_id)
        for dependency in _strings(registry.get(claim_id, {}).get("depends_on")):
            visit(dependency)

    for claim_id in ids:
        if not isinstance(claim_id, str) or not _ID.fullmatch(claim_id):
            raise ValueError("Claim identifiers must be uppercase registry identifiers.")
        visit(claim_id)
    return result


def _public_url(value: str) -> str | None:
    """Strip query data; a URL must still match an exact registered source below."""
    if any(character.isspace() or ord(character) < 32 for character in value):
        return None
    try:
        parsed = urlsplit(value)
        host = parsed.hostname or ""
        if (
            parsed.scheme != "https"
            or not host
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port not in {None, 443}
            or host == "localhost"
            or "." not in host
            or ":" in host
            or re.fullmatch(r"[\d.]+", host)
        ):
            return None
        return urlunsplit(("https", host, parsed.path, "", parsed.fragment))
    except ValueError:
        return None


def _sources(claim: dict[str, Any]) -> list[dict[str, Any]]:
    value = claim.get("sources", [])
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _source_urls(claim: dict[str, Any]) -> list[str]:
    result: list[str] = []
    for source in _sources(claim):
        raw = source.get("url")
        safe = _public_url(raw) if isinstance(raw, str) else None
        if safe is not None and safe not in result:
            result.append(safe)
    return result


def _text(value: object, allowed_urls: list[str]) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None

    def redact_url(match: re.Match[str]) -> str:
        safe = _public_url(match.group())
        return safe if safe in allowed_urls else "[redacted URL]"

    return _SECRET.sub(
        "[redacted credential]",
        _AUTH.sub("[redacted credential]", _URL.sub(redact_url, value.strip())),
    )


def _row(claim_id: str, registry: dict[str, dict[str, Any]]) -> dict[str, Any]:
    claim = registry.get(claim_id, {})
    return {
        "claim_id": claim_id,
        "provider": claim.get("provider"),
        "stored_assertion": claim.get("assertion"),
        "stored_verified_at": claim.get("as_of"),
        "scope": claim.get("scope"),
        "source_urls": _source_urls(claim),
        "resolved_urls": [],
        "locators": [source["locator"] for source in _sources(claim) if source.get("locator")],
        "check_question": "; ".join(
            str(source["check"]) for source in _sources(claim) if source.get("check")
        ),
        "checked_at": None,
        "retrieved_at": None,
        "retrieval_method": None,
        "source_status": "not_attempted",
        "source_freshness": "unknown",
        "freshness_evidence": None,
        "source_revision": None,
        "content_digest": None,
        "observed_source_date": None,
        "outcome": "unverified",
        "reason": "not_attempted" if claim else "unknown_claim",
        "live_assertion": None,
        "evidence_summary": None,
        "assessed_by": None,
        "method": None,
        "discrepancy": None,
        "run_override": None,
        "affected_finding_ids": [],
        "errors": [],
    }


def verification_template(claim_ids: list[str]) -> dict[str, Any]:
    """List direct/transitive applicable facts before checks, including unknown IDs."""
    registry = _registry()
    applicable = _closure(claim_ids, registry)
    return {
        "schema_version": 1,
        "created_at": utc_now(),
        "applicable_claim_ids": applicable,
        "records": [_row(claim_id, registry) for claim_id in applicable],
    }


def _timestamp(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return None
        return parsed.astimezone(UTC)
    except ValueError:
        return None


def _valid_urls(value: object, claim: dict[str, Any], *, required: bool) -> list[str] | None:
    if not isinstance(value, list) or any(not isinstance(url, str) for url in value):
        return None
    urls: list[str] = value
    allowed = _source_urls(claim)
    raw_allowed = [source.get("url") for source in _sources(claim)]
    normalized: list[str] = []
    for url in urls:
        safe = _public_url(url)
        if safe not in allowed or (urlsplit(url).query and url not in raw_allowed):
            return None
        if safe is not None and safe not in normalized:
            normalized.append(safe)
    if required and set(normalized) != set(allowed):
        return None
    return normalized


def _assess(
    record: dict[str, Any],
    row: dict[str, Any],
    claim: dict[str, Any],
    now: datetime,
    report_at: datetime | None,
) -> dict[str, Any]:
    errors: list[str] = []
    allowed = row["source_urls"]
    for key in (
        "live_assertion",
        "evidence_summary",
        "assessed_by",
        "method",
        "discrepancy",
        "run_override",
        "reason",
        "source_revision",
        "content_digest",
        "freshness_evidence",
    ):
        row[key] = _text(record.get(key), allowed)
    for key in ("scope", "provider", "stored_assertion", "stored_verified_at"):
        if record.get(key) != row[key]:
            errors.append("invalid_" + key)
    if not claim:
        errors.append("unknown_claim")
    source_status = record.get("source_status", "not_attempted")
    if not isinstance(source_status, str) or source_status not in _SOURCE_STATES:
        errors.append("invalid_source_status")
    else:
        row["source_status"] = source_status
    source_urls = _valid_urls(record.get("source_urls"), claim, required=True)
    if source_urls is None:
        errors.append("invalid_source_urls")
    resolved_urls = _valid_urls(record.get("resolved_urls", []), claim, required=False)
    if resolved_urls is None:
        errors.append("invalid_resolved_urls")
    else:
        row["resolved_urls"] = resolved_urls
    locators = record.get("locators")
    if (
        not isinstance(locators, list)
        or not locators
        or any(not isinstance(item, str) or not item.strip() for item in locators)
    ):
        errors.append("invalid_locators")
    else:
        row["locators"] = [_text(item, allowed) for item in locators]
    row["retrieval_method"] = _text(record.get("retrieval_method"), allowed)
    checked_at = _timestamp(record.get("checked_at"))
    retrieved_at = _timestamp(record.get("retrieved_at"))
    for key, parsed in (("checked_at", checked_at), ("retrieved_at", retrieved_at)):
        if record.get(key) is not None:
            if parsed is None or parsed > now or (report_at is not None and parsed > report_at):
                errors.append("invalid_" + key)
            else:
                row[key] = parsed.isoformat()
    if retrieved_at is not None and checked_at is not None and retrieved_at > checked_at:
        errors.append("retrieval_after_assessment")
    try:
        stored_date = date.fromisoformat(str(row["stored_verified_at"]))
        if checked_at is not None and checked_at.date() < stored_date:
            errors.append("assessment_before_stored_fact")
    except ValueError:
        errors.append("invalid_stored_verified_at")
    freshness = record.get("source_freshness", "unknown")
    if not isinstance(freshness, str) or freshness not in {
        "unknown",
        "origin_validated",
        "cache_age_known",
    }:
        errors.append("invalid_source_freshness")
    elif freshness != "unknown":
        if not row["freshness_evidence"] or row["retrieved_at"] is None:
            errors.append("source_freshness_evidence_required")
        else:
            row["source_freshness"] = freshness
    observed_date = record.get("observed_source_date")
    if observed_date is not None:
        try:
            if not isinstance(observed_date, str) or date.fromisoformat(observed_date) > now.date():
                raise ValueError
            row["observed_source_date"] = observed_date
        except ValueError:
            errors.append("invalid_observed_source_date")
    outcome = record.get("outcome", "unverified")
    if not isinstance(outcome, str) or outcome not in {"confirmed", "changed", "unverified"}:
        errors.append("invalid_outcome")
        outcome = "unverified"
    if outcome in {"confirmed", "changed"}:
        if (
            row["source_status"] not in {"fetched", "changed-content"}
            or row["retrieval_method"] != "page_fetch"
            or row["checked_at"] is None
            or set(row["resolved_urls"]) != set(allowed)
            or not allowed
            or not row["evidence_summary"]
            or not row["live_assertion"]
            or not row["assessed_by"]
            or row["method"] not in {"agent-assessed", "human-assessed"}
        ):
            errors.append("semantic_assessment_required")
        if outcome == "changed" and (
            row["live_assertion"] == row["stored_assertion"]
            or not row["discrepancy"]
            or not row["run_override"]
        ):
            errors.append("changed_assertion_required")
    row["affected_finding_ids"] = _strings(record.get("affected_finding_ids"))
    row["errors"] = list(dict.fromkeys(errors))
    row["outcome"] = outcome if not errors else "unverified"
    if row["outcome"] == "unverified":
        row["reason"] = row["reason"] or (
            "baseline_missing"
            if row["source_status"] == "unchanged-validator"
            else "invalid_evidence"
            if errors
            else "assessment_inconclusive"
        )
    else:
        row["reason"] = None
    return row


def validate_verification(records: object, claim_ids: list[str]) -> dict[str, Any]:
    """Return a safe normalized artifact with an honest applicable-claim denominator.

    Accept a record list or a template envelope. Optional ``findings`` entries carry
    ``id``/``evidence`` links for exact changed-rule impact; ``report_at`` bounds time.
    No network request or shared-registry mutation is performed.
    """
    registry = _registry()
    applicable = _closure(claim_ids, registry)
    now_text = utc_now()
    now = _timestamp(now_text)
    assert now is not None
    errors: list[str] = []
    envelope = records if isinstance(records, dict) else {}
    rows = envelope.get("records") if envelope else records
    report_at = _timestamp(envelope.get("report_at"))
    if envelope.get("report_at") is not None and (report_at is None or report_at > now):
        errors.append("invalid_report_timestamp")
    if envelope.get("schema_version", 1) != 1:
        errors.append("invalid_schema_version")
    if not isinstance(rows, list):
        rows = []
        errors.append("invalid_records")
    by_id: dict[str, dict[str, Any]] = {}
    duplicates: set[str] = set()
    for record in rows:
        if not isinstance(record, dict) or not isinstance(record.get("claim_id"), str):
            errors.append("invalid_claim_record")
            continue
        claim_id = record["claim_id"]
        if claim_id not in applicable:
            errors.append("unexpected_claim_record")
        elif claim_id in by_id:
            duplicates.add(claim_id)
            errors.append("duplicate_claim_record")
        else:
            by_id[claim_id] = record
    normalized: list[dict[str, Any]] = []
    for claim_id in applicable:
        row = _row(claim_id, registry)
        if claim_id in by_id:
            row = _assess(by_id[claim_id], row, registry.get(claim_id, {}), now, report_at)
        if claim_id in duplicates:
            row["errors"].append("duplicate_claim_record")
        if row["errors"] or "invalid_schema_version" in errors:
            row.update(outcome="unverified", reason=row["reason"] or "invalid_evidence")
        normalized.append(row)
    counts = {"confirmed": 0, "changed": 0, "unverified": 0}
    changed: set[str] = set()
    invalidated: set[str] = set()
    for row in normalized:
        counts[row["outcome"]] += 1
        if row["outcome"] == "changed":
            changed.add(row["claim_id"])
        if row["errors"]:
            errors.append("invalid_claim_evidence")
    findings = envelope.get("findings")
    if isinstance(findings, list):
        links: dict[str, set[str]] = {claim_id: set() for claim_id in applicable}
        for finding in findings:
            if not isinstance(finding, dict) or not isinstance(finding.get("id"), str):
                errors.append("invalid_finding_link")
                continue
            evidence = _strings(finding.get("evidence"))
            if any(not _ID.fullmatch(claim_id) for claim_id in evidence):
                errors.append("invalid_finding_link")
                continue
            dependencies = _closure(evidence, registry)
            for claim_id in dependencies:
                if claim_id in links:
                    links[claim_id].add(finding["id"])
            if changed.intersection(dependencies):
                invalidated.add(finding["id"])
        for row in normalized:
            row["affected_finding_ids"] = sorted(links[row["claim_id"]])
    else:
        for row in normalized:
            if row["outcome"] == "changed":
                invalidated.update(row["affected_finding_ids"])
    unresolved = [claim_id for claim_id in applicable if claim_id not in registry]
    if unresolved:
        errors.append("unresolved_claim_ids")
    result = {
        "schema_version": 1,
        "created_at": now_text,
        "applicable_claim_ids": applicable,
        "records": normalized,
        "counts": counts,
        "denominator": len(applicable),
        "coverage": (counts["confirmed"] + counts["changed"]) / len(applicable)
        if applicable
        else None,
        "unresolved_claim_ids": unresolved,
        "invalidated_finding_ids": sorted(invalidated),
        "errors": list(dict.fromkeys(errors)),
        "valid": not errors,
        "complete": not errors and counts["unverified"] == 0,
    }
    if envelope.get("report_at") is not None:
        result["report_at"] = report_at.isoformat() if report_at is not None else "invalid"
    return result
