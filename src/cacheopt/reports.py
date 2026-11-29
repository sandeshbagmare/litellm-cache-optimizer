"""Escaped, self-contained reports; source checks are assessments, not experiments."""

from __future__ import annotations

import html
import json
import math
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from .evidence import validate_verification

_CSS = """
body{font:1rem/1.55 system-ui,sans-serif;color:#17252f;background:#f5f7f9;margin:0}
main{max-width:72rem;margin:auto;padding:1.5rem}h1,h2,h3{line-height:1.25}
article,section.panel{background:white;border:1px solid #c7d0d8;border-radius:.35rem;
padding:1.2rem;margin:1.2rem 0}fieldset{border:1px solid #657784;padding:1rem}
legend{font-weight:700}label{display:inline-block;padding:.4rem .8rem .4rem .2rem}
input,textarea,button{font:inherit}input[type=radio]{width:1.1rem;height:1.1rem}
textarea{box-sizing:border-box;width:100%;min-height:5rem;padding:.5rem}
button{background:#123f64;color:white;padding:.7rem 1rem;border:2px solid #123f64;
border-radius:.2rem;cursor:pointer}a{color:#174d89}a:focus-visible,button:focus-visible,
input:focus-visible,textarea:focus-visible{outline:3px solid #8a4200;outline-offset:3px}
dt{font-weight:700}dd{margin:0 0 .6rem;overflow-wrap:anywhere}
table{border-collapse:collapse;width:100%;margin:.8rem 0}th,td{border:1px solid #c7d0d8;
padding:.6rem;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{background:#edf1f4}
.table-scroll{overflow-x:auto}.notice{border-left:4px solid #8a4200;padding:.6rem 1rem;
background:#fff4df}.status{font-weight:700}.wrap{white-space:pre-wrap;overflow-wrap:anywhere}
.muted{color:#435662}.measurements{display:grid;grid-template-columns:repeat(auto-fit,
minmax(9rem,1fr));gap:1rem}.measurements div{border-bottom:1px solid #c7d0d8}
small{font-size:.9rem}summary{cursor:pointer}footer{padding-top:1.5rem}
@media print{button{display:none}body{background:white}main{max-width:none;padding:0}
article,section.panel{break-inside:avoid}.table-scroll{overflow:visible}}
"""

_REVIEW_JS = """
(() => {
  'use strict';
  const data = JSON.parse(document.getElementById('review-data').textContent);
  const form = document.getElementById('review-form');
  const status = document.getElementById('review-status');
  const output = document.getElementById('export-json');
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    output.value = '';
    const decisions = [];
    for (let i = 0; i < data.findings.length; i += 1) {
      const finding = data.findings[i];
      const decision = form.elements.namedItem('decision-' + i).value;
      if (!['accept', 'reject', 'question'].includes(decision)) {
        status.textContent = 'Choose a decision for every finding before exporting.';
        return;
      }
      if (decision === 'accept' && finding.invalidated) {
        status.textContent = 'This plan requires regeneration and review after a source change.';
        return;
      }
      const record = {id: finding.id, decision};
      if (decision === 'question') {
        const question = form.elements.namedItem('question-' + i).value.trim();
        if (!question) {
          status.textContent = 'Enter a question for each finding marked Question.';
          return;
        }
        record.question = question;
      }
      decisions.push(record);
    }
    const payload = {schema_version: 1, audit_id: data.audit_id, decisions};
    output.value = JSON.stringify(payload, null, 2) + '\\n';
    const blob = new Blob([output.value], {type: 'application/json'});
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'audit-decisions.json';
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    status.textContent = 'Decisions exported. The JSON is also available below for copying.';
  });
})();
"""


def _escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def _display(value: object) -> str:
    if value is None or value == "":
        return "unavailable"
    if isinstance(value, (dict, list)):
        return _escape(json.dumps(value, ensure_ascii=True, default=str))
    return _escape(value)


def _objects(value: object) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _strings(value: object) -> list[str]:
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def _verification(data: dict[str, Any], findings: list[dict[str, Any]]) -> dict[str, Any]:
    source = data.get("source_verification", [])
    claims = _strings(data.get("applicable_claim_ids"))
    if isinstance(source, dict):
        claims += _strings(source.get("applicable_claim_ids"))
        source = {**source, "findings": findings}
    else:
        source = {"records": source, "findings": findings}
    for finding in findings:
        claims += _strings(finding.get("evidence"))
    return validate_verification(source, list(dict.fromkeys(claims)))


def _page(title: str, content: str, scripts: str = "") -> str:
    return (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        "connect-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
        "base-uri 'none'; form-action 'none'; object-src 'none'\">"
        f"<title>{_escape(title)}</title><style>{_CSS}</style></head>"
        f"<body><main><h1>{_escape(title)}</h1>{content}"
        '<footer><p class="muted">Generated locally. Documentation assessments and '
        "synthetic tests do not establish live provider performance.</p></footer>"
        f"</main>{scripts}</body></html>"
    )


def _detail(label: str, value: object) -> str:
    return f"<dt>{_escape(label)}</dt><dd>{_display(value)}</dd>"


def _source_links(value: object) -> str:
    links = []
    for url in _strings(value):
        try:
            parsed = urlsplit(url)
            if (
                parsed.scheme != "https"
                or not parsed.hostname
                or parsed.username
                or parsed.password
            ):
                continue
            safe = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", parsed.fragment))
        except ValueError:
            continue
        links.append(f'<a href="{_escape(safe)}" rel="noreferrer">{_escape(safe)}</a>')
    return "<br>".join(links) or "unavailable"


def _verification_html(verification: dict[str, Any]) -> str:
    counts = verification["counts"]
    total = verification["denominator"]
    content = (
        '<section class="panel" aria-labelledby="source-heading">'
        '<h2 id="source-heading">Source verification</h2>'
        f'<p class="status">{_escape(total)} applicable claims: '
        f"{_escape(counts['confirmed'])} confirmed, {_escape(counts['changed'])} changed, "
        f"{_escape(counts['unverified'])} unverified.</p>"
        "<p>Confirmed means assessed against a retrieved source. Source-origin freshness "
        "is separate and may be unknown. Fetching a page alone confirms no claim. "
        "Missing applicable checks count as unverified.</p>"
    )
    errors = _strings(verification.get("errors"))
    if errors:
        content += (
            '<p class="notice" role="alert">Source evidence artifact needs correction: '
            + ", ".join(_escape(error) for error in errors)
            + ".</p>"
        )
    records = _objects(verification.get("records"))
    for outcome, title in (
        ("confirmed", "Confirmed against retrieved sources"),
        ("changed", "Changed during this run"),
        ("unverified", "Could not be verified for this run"),
    ):
        rows = []
        for record in records:
            if record.get("outcome") != outcome:
                continue
            details = "".join(
                (
                    _detail("Stored assertion / fallback", record.get("stored_assertion")),
                    _detail("Live assertion", record.get("live_assertion")),
                    _detail("Run override", record.get("run_override")),
                    _detail("Locator", record.get("locators")),
                    _detail("Assessment", record.get("evidence_summary")),
                    _detail("Assessed by", record.get("assessed_by")),
                    _detail(
                        "Reason",
                        str(record["reason"]).replace("_", " ") if record.get("reason") else None,
                    ),
                    _detail("Method", record.get("method")),
                    _detail("Retrieval method", record.get("retrieval_method")),
                    _detail("Retrieved at", record.get("retrieved_at")),
                    _detail("Source revision", record.get("source_revision")),
                    _detail("Representation digest", record.get("content_digest")),
                    _detail("Observed source date", record.get("observed_source_date")),
                    _detail("Freshness evidence", record.get("freshness_evidence")),
                    _detail("Source status", record.get("source_status")),
                    _detail("Affected findings", record.get("affected_finding_ids")),
                )
            )
            rows.append(
                f'<tr><th scope="row">{_display(record.get("claim_id"))}</th>'
                f"<td>{_display(record.get('scope'))}</td>"
                f"<td>{_display(record.get('stored_verified_at'))}</td>"
                f"<td>{_display(record.get('checked_at'))}</td>"
                f"<td>{_source_links(record.get('source_urls'))}</td>"
                f"<td>{_display(record.get('source_freshness', 'unknown'))}</td>"
                f"<td><details><summary>Evidence and impact</summary><dl>{details}"
                "</dl></details></td></tr>"
            )
        if not rows:
            rows.append('<tr><td colspan="7">No claims in this category.</td></tr>')
        content += (
            '<div class="table-scroll"><table>'
            f"<caption><h3>{title}</h3></caption><thead><tr>"
            '<th scope="col">Claim</th><th scope="col">Scope</th>'
            '<th scope="col">Stored date</th><th scope="col">Checked at</th>'
            '<th scope="col">Public source</th><th scope="col">Source freshness</th>'
            '<th scope="col">Assessment and impact</th></tr></thead><tbody>'
            + "".join(rows)
            + "</tbody></table></div>"
        )
    invalidated = _strings(verification.get("invalidated_finding_ids"))
    if invalidated:
        content += (
            '<p class="notice">Regenerate and re-review affected plans: '
            + ", ".join(_escape(item) for item in invalidated)
            + ".</p>"
        )
    return content + "</section>"


def review_html(audit: dict[str, Any]) -> str:
    """Render explicit review decisions with local JSON export and no network calls."""
    if not isinstance(audit.get("audit_id"), str) or not audit["audit_id"].strip():
        raise ValueError("Review requires a nonempty string audit_id.")
    raw_findings = audit.get("findings", [])
    if not isinstance(raw_findings, list) or any(
        not isinstance(finding, dict) for finding in raw_findings
    ):
        raise ValueError("Review findings must be a list of finding objects.")
    findings = _objects(audit.get("findings"))
    ids = [finding.get("id") for finding in findings]
    if any(not isinstance(item, str) or not item for item in ids) or len(set(ids)) != len(ids):
        raise ValueError("Review findings must have unique nonempty string IDs.")
    verification = _verification(audit, findings)
    invalidated = _strings(verification.get("invalidated_finding_ids"))
    content = (
        "<dl>"
        + _detail("Audit ID", audit.get("audit_id"))
        + _detail("Created at", audit.get("created_at"))
        + "</dl><p>Review each finding, then export decisions for the apply command.</p>"
    )
    content += _verification_html(verification)
    content += '<form id="review-form"><section aria-labelledby="findings-heading">'
    content += '<h2 id="findings-heading">Proposed findings</h2>'
    exported_findings = []
    for index, finding in enumerate(findings):
        stale = finding["id"] in invalidated
        exported_findings.append({"id": finding["id"], "invalidated": stale})
        content += f'<article aria-labelledby="finding-{index}"><h3 id="finding-{index}">'
        content += _display(finding.get("title", finding["id"])) + "</h3><dl>"
        content += (
            "".join(
                _detail(label, finding.get(key))
                for label, key in (
                    ("Finding ID", "id"),
                    ("Path", "path"),
                    ("Line", "line"),
                    ("Risk", "risk"),
                    ("Rationale", "rationale"),
                    ("Suggestion", "suggestion"),
                    ("Required claims", "evidence"),
                )
            )
            + "</dl>"
        )
        if stale:
            content += '<p class="notice">A required claim changed. Regenerate and re-review '
            content += "this plan before accepting it.</p>"
        content += f"<fieldset><legend>Decision: {_display(finding.get('title', finding['id']))}"
        content += "</legend>"
        for decision in ("accept", "reject", "question"):
            disabled = " disabled" if stale and decision == "accept" else ""
            content += (
                f'<input type="radio" id="decision-{index}-{decision}" '
                f'name="decision-{index}" value="{decision}"{disabled}>'
                f'<label for="decision-{index}-{decision}">{decision.title()}</label>'
            )
        content += (
            f'<p><label for="question-{index}">Question (required when choosing Question)</label>'
            f'<textarea id="question-{index}" name="question-{index}"></textarea></p>'
            "</fieldset></article>"
        )
    if not findings:
        content += "<p>No findings were reported.</p>"
    content += (
        '</section><button type="submit">Export decisions JSON</button>'
        '<p id="review-status" role="status" aria-live="polite"></p></form>'
        '<section aria-labelledby="export-heading"><h2 id="export-heading">Exported decisions</h2>'
        '<label for="export-json">JSON for copying or saving</label>'
        '<textarea id="export-json" readonly spellcheck="false"></textarea></section>'
        '<noscript><p class="notice">Enable JavaScript locally to export decisions. '
        "This report uses no network connection.</p></noscript>"
    )
    payload = json.dumps(
        {"audit_id": audit.get("audit_id"), "findings": exported_findings},
        ensure_ascii=True,
        allow_nan=False,
    )
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    scripts = f'<script type="application/json" id="review-data">{payload}</script>'
    scripts += f"<script>{_REVIEW_JS}</script>"
    return _page("Prompt-cache optimization review", content, scripts)


def _metric(value: object) -> str | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int) or isinstance(value, float) and math.isfinite(value):
        return str(value)
    return None


def results_html(results: dict[str, Any]) -> str:
    """Report measured deltas without promoting missing or malformed data to success."""
    findings = _objects(results.get("findings"))
    verification = _verification(results, findings)
    content = (
        "<dl>"
        + _detail("Audit ID", results.get("audit_id"))
        + _detail("Created at", results.get("created_at"))
        + "</dl><p>Each optimization needs both cache and quality measurements. "
    )
    content += "Unverified results have at least one unavailable measurement. "
    content += "Measured deltas alone do not establish an acceptance threshold.</p>"
    content += _verification_html(verification)
    content += (
        '<section aria-labelledby="results-heading"><h2 id="results-heading">Finding results</h2>'
    )
    for index, finding in enumerate(findings):
        cache = _metric(finding.get("cache_delta"))
        quality = _metric(finding.get("quality_delta"))
        coverage = _metric(finding.get("coverage_or_null", finding.get("coverage")))
        status = "measured" if cache is not None and quality is not None else "unverified"
        content += (
            f'<article aria-labelledby="result-{index}" data-measurement="{status}">'
            f'<h3 id="result-{index}">{_display(finding.get("title", finding.get("id")))}</h3>'
            f'<p class="status">{status.title()}</p><dl class="measurements">'
            f"<div>{_detail('Cache delta', cache)}</div>"
            f"<div>{_detail('Quality delta', quality)}</div>"
            f"<div>{_detail('Coverage', coverage)}</div></dl><dl>"
        )
        content += (
            "".join(
                _detail(label, finding.get(key))
                for label, key in (
                    ("Finding ID", "id"),
                    ("Required claims", "evidence"),
                    ("Evidence kind", "evidence_kind"),
                    ("Limitations", "limitations"),
                )
            )
            + "</dl></article>"
        )
    if not findings:
        content += "<p>No finding measurements were supplied.</p>"
    return _page("Prompt-cache optimization results", content + "</section>")
