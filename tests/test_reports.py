"""Behavior and injection boundaries for the self-contained review artifacts."""

from __future__ import annotations

import json
import shutil
import subprocess
from html.parser import HTMLParser
from typing import Any

import pytest


class Page(HTMLParser):
    def __init__(self, text: str) -> None:
        super().__init__(convert_charrefs=True)
        self.elements: list[tuple[str, dict[str, str | None]]] = []
        self.scripts: list[str] = []
        self._script = False
        self.feed(text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.elements.append((tag, dict(attrs)))
        if tag == "script":
            self._script = True
            self.scripts.append("")

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self._script = False

    def handle_data(self, data: str) -> None:
        if self._script:
            self.scripts[-1] += data


def audit_fixture() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "audit_id": 'audit-"</script><img src=x onerror=alert(1)>',
        "created_at": "2026-11-29T12:00:00+00:00",
        "findings": [
            {
                "id": 'finding-"</script><img src=x onerror=alert(2)>',
                "title": '<svg onload="alert(3)">Unsafe <change>',
                "path": "src/<request>.py",
                "line": 4,
                "risk": "review",
                "rationale": '<a href="javascript:alert(4)">reason</a>',
                "suggestion": "Check stable serialization & preserve output.",
                "evidence": ["OPENAI_PREFIX"],
            },
            {"id": "f-2", "title": "Second finding", "evidence": []},
        ],
        "source_verification": [],
    }


def test_review_escapes_untrusted_data_and_has_offline_accessible_controls() -> None:
    from cacheopt.reports import review_html

    html = review_html(audit_fixture())
    page = Page(html)
    assert "<!doctype html>" in html.lower()
    assert '<html lang="en">' in html
    assert not any(tag in {"img", "svg", "iframe"} for tag, _ in page.elements)
    assert not any(name.startswith("on") for _, attrs in page.elements for name in attrs)
    assert not any("src" in attrs for tag, attrs in page.elements if tag == "script")
    assert not any(tag == "link" for tag, _ in page.elements)
    assert "connect-src 'none'" in html
    assert "&lt;svg" in html and "src/&lt;request&gt;.py" in html
    radios = [a for t, a in page.elements if t == "input" and a.get("type") == "radio"]
    assert [a["value"] for a in radios] == ["accept", "reject", "question"] * 2
    assert len({a["name"] for a in radios}) == 2
    labels = {a.get("for") for t, a in page.elements if t == "label"}
    assert all(a["id"] in labels for a in radios)
    assert sum(t == "fieldset" for t, _ in page.elements) == 2
    assert sum(t == "legend" for t, _ in page.elements) == 2
    assert any(a.get("role") == "status" for _, a in page.elements)
    assert "not attempted" in html.lower()
    assert "1 applicable" in html
    assert "unverified" in html


@pytest.mark.parametrize(
    ("choices", "questions", "expected_error"),
    [
        (["accept", "question"], ["", "Why this scope?"], None),
        ([None, "reject"], ["", ""], "Choose"),
        (["accept", "question"], ["", "  "], "question"),
    ],
)
def test_review_export_executes_locally_with_exact_decision_schema(
    choices: list[str | None],
    questions: list[str],
    expected_error: str | None,
) -> None:
    from cacheopt.reports import review_html

    node = shutil.which("node")
    if node is None:
        pytest.skip("Node unavailable; generated JavaScript execution not checked")
    page = Page(review_html(audit_fixture()))
    data = next(script for script in page.scripts if script.lstrip().startswith("{"))
    javascript = next(script for script in page.scripts if not script.lstrip().startswith("{"))
    harness = r"""
const vm = require('node:vm');
const input = JSON.parse(process.argv[1]);
let submit;
let saved = false;
let revoked = false;
const fields = {};
input.choices.forEach((value, i) => fields['decision-' + i] = {value: value || ''});
input.questions.forEach((value, i) => fields['question-' + i] = {value});
const elements = {
  'review-data': {textContent: input.data},
  'review-form': {elements: {namedItem: name => fields[name]},
    addEventListener: (event, callback) => {if (event === 'submit') submit = callback;}},
  'export-json': {value: ''},
  'review-status': {textContent: ''}
};
const sandbox = {document: {
  getElementById: id => elements[id],
  createElement: () => ({click: () => saved = true, remove: () => {}}),
  body: {appendChild: () => {}}
}, Blob: class {}, URL: {createObjectURL: () => 'blob:local',
  revokeObjectURL: () => {revoked = true;}}};
vm.runInNewContext(input.javascript, sandbox, {timeout: 1000});
submit({preventDefault: () => {}});
process.stdout.write(JSON.stringify({output: elements['export-json'].value,
  status: elements['review-status'].textContent, saved, revoked}));
"""
    run = subprocess.run(
        [
            node,
            "-e",
            harness,
            json.dumps(
                {"data": data, "javascript": javascript, "choices": choices, "questions": questions}
            ),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    result = json.loads(run.stdout)
    if expected_error is not None:
        assert expected_error.lower() in result["status"].lower()
        assert not result["saved"]
        assert result["output"] == ""
    else:
        assert json.loads(result["output"]) == {
            "schema_version": 1,
            "audit_id": audit_fixture()["audit_id"],
            "decisions": [
                {"id": audit_fixture()["findings"][0]["id"], "decision": "accept"},
                {"id": "f-2", "decision": "question", "question": "Why this scope?"},
            ],
        }
        assert result["saved"] and result["revoked"]


def test_review_handles_empty_audit_without_external_resources() -> None:
    from cacheopt.reports import review_html

    html = review_html({"schema_version": 1, "audit_id": "empty", "findings": []})
    assert "No findings" in html
    assert "0 applicable" in html
    assert "0 confirmed" in html


def test_results_require_both_finite_cache_and_quality_measurements() -> None:
    from cacheopt.reports import results_html

    findings = [
        {"id": "cache-only", "cache_delta": 0.2, "quality_delta": None},
        {"id": "quality-only", "quality_delta": 0.0},
        {"id": "measured", "cache_delta": 0.0, "quality_delta": 0.0, "coverage": 1},
        {"id": "bad-number", "cache_delta": float("nan"), "quality_delta": True},
        {"id": "unmeasured", "status": "verified", "cache_delta": "100%"},
    ]
    html = results_html({"findings": findings})
    page = Page(html)
    articles = [a for t, a in page.elements if t == "article" and "data-measurement" in a]
    assert [a["data-measurement"] for a in articles] == [
        "unverified",
        "unverified",
        "measured",
        "unverified",
        "unverified",
    ]
    assert html.count("Cache delta") == 5
    assert html.count("Quality delta") == 5
    assert html.count("Coverage") >= 5
    assert "unavailable" in html
    assert "NaN" not in html


def test_results_include_missing_applicable_source_and_redact_untrusted_urls() -> None:
    from cacheopt.reports import results_html

    html = results_html(
        {
            "findings": [{"id": "f", "evidence": ["OPENAI_PREFIX", "OPENAI_USAGE"]}],
            "source_verification": [
                {
                    "claim_id": "OPENAI_PREFIX",
                    "outcome": "confirmed",
                    "source_status": "fetched",
                    "source_urls": [
                        "javascript:alert(1)",
                        "https://user:super-secret@developers.openai.com/path?api_key=canary",
                    ],
                }
            ],
        }
    )
    assert "2 applicable" in html
    assert "0 confirmed" in html
    assert "2 unverified" in html
    assert "OPENAI_USAGE" in html
    assert "super-secret" not in html and "canary" not in html
    assert "javascript:" not in html
    assert "unknown" in html.lower()


def test_reports_do_not_mutate_inputs_and_reject_ambiguous_decision_ids() -> None:
    from cacheopt.reports import review_html

    audit = audit_fixture()
    before = json.dumps(audit, sort_keys=True)
    review_html(audit)
    assert json.dumps(audit, sort_keys=True) == before
    audit["findings"][1]["id"] = audit["findings"][0]["id"]
    with pytest.raises(ValueError, match="unique"):
        review_html(audit)


@pytest.mark.parametrize("bad", [None, "", 42, ["audit"]])
def test_review_rejects_missing_or_nonstring_audit_scope(bad: object) -> None:
    from cacheopt.reports import review_html

    with pytest.raises(ValueError, match="audit_id"):
        review_html({"audit_id": bad, "findings": []})


@pytest.mark.parametrize("bad", [None, "finding", [{"id": "f"}, "discarded"]])
def test_review_does_not_silently_omit_malformed_findings(bad: object) -> None:
    from cacheopt.reports import review_html

    with pytest.raises(ValueError, match="findings"):
        review_html({"audit_id": "audit", "findings": bad})


def test_results_large_finite_integer_measurement_does_not_overflow() -> None:
    from cacheopt.reports import results_html

    html = results_html(
        {
            "findings": [
                {"id": "f", "cache_delta": 10**400, "quality_delta": 0, "coverage_or_null": None}
            ]
        }
    )
    assert 'data-measurement="measured"' in html


def checked_evidence(outcome: str = "confirmed") -> dict[str, Any]:
    from cacheopt.common import utc_now
    from cacheopt.evidence import verification_template

    envelope = verification_template(["OPENAI_PREFIX"])
    record = envelope["records"][0]
    record.update(
        outcome=outcome,
        source_status="fetched",
        resolved_urls=record["source_urls"],
        checked_at=utc_now(),
        retrieved_at="2026-11-29T00:00:00+00:00",
        retrieval_method="page_fetch",
        evidence_summary="Scoped source <assessment>.",
        live_assertion="A changed scoped assertion."
        if outcome == "changed"
        else record["stored_assertion"],
        method="human-assessed",
        assessed_by="fixture assessor",
        source_revision="fixture revision 42",
        content_digest="sha256:fixture-digest",
        discrepancy="The scoped rule changed." if outcome == "changed" else None,
        run_override="Regenerate affected plan." if outcome == "changed" else None,
        reason=None,
    )
    return envelope


def test_changed_source_blocks_only_the_dependent_review_decision() -> None:
    from cacheopt.reports import review_html

    audit = audit_fixture()
    audit["source_verification"] = checked_evidence("changed")
    page = Page(review_html(audit))
    accepts = [a for t, a in page.elements if t == "input" and a.get("value") == "accept"]
    assert "disabled" in accepts[0]
    assert "disabled" not in accepts[1]
    data = next(script for script in page.scripts if script.lstrip().startswith("{"))
    payload = json.loads(data)
    assert [finding["invalidated"] for finding in payload["findings"]] == [True, False]


def test_source_report_preserves_assessor_representation_and_unknown_origin_freshness() -> None:
    from cacheopt.reports import results_html

    html = results_html(
        {
            "source_verification": checked_evidence(),
            "findings": [{"id": "dependent", "evidence": ["OPENAI_PREFIX"]}],
        }
    )
    assert "1 confirmed" in html and "0 unverified" in html
    assert "fixture assessor" in html
    assert "fixture revision 42" in html
    assert "sha256:fixture-digest" in html
    assert "2026-11-29T00:00:00+00:00" in html
    assert "Scoped source &lt;assessment&gt;." in html
    assert "unknown" in html


def test_source_report_exposes_invalid_evidence_envelope_and_unresolved_dependencies() -> None:
    from cacheopt.reports import results_html

    html = results_html(
        {
            "applicable_claim_ids": ["UNRESOLVED_CLAIM"],
            "source_verification": {"schema_version": 99, "records": []},
        }
    )
    assert 'role="alert"' in html
    assert "invalid_schema_version" in html
    assert "unresolved_claim_ids" in html
    assert "UNRESOLVED_CLAIM" in html
    assert "1 unverified" in html


def test_report_redacts_quoted_json_credentials_and_complete_basic_authorization() -> None:
    from cacheopt.reports import results_html

    source = checked_evidence()
    source["records"][0]["evidence_summary"] = (
        '{"api_key": "JSON_SECRET_CANARY"}; Authorization: Basic BASIC_SECRET_CANARY'
    )
    html = results_html({"source_verification": source})
    assert "JSON_SECRET_CANARY" not in html
    assert "BASIC_SECRET_CANARY" not in html


def test_report_cannot_launder_invalid_report_time_by_revalidating_normalized_evidence() -> None:
    from cacheopt.evidence import validate_verification
    from cacheopt.reports import results_html

    source = checked_evidence()
    source["report_at"] = "bad"
    normalized = validate_verification(source, ["OPENAI_PREFIX"])
    assert normalized["valid"] is False
    html = results_html({"source_verification": normalized})
    assert 'role="alert"' in html
    assert "invalid_report_timestamp" in html
