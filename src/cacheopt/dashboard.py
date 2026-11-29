"""Metadata-only retained-window dashboard and Prometheus 0.0.4 snapshots.

All measurements describe the supplied observations, not unobserved traffic.
Fingerprints provide local correlation, not anonymity or provider prefix proof.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from html import escape
from typing import Any

from cacheopt.common import digest, utc_now

_TOKENS = (
    "input_tokens", "cache_read_tokens", "cache_write_tokens", "ordinary_input_tokens",
    "output_tokens",
)
_DIMENSIONS = ("provider", "model", "endpoint", "deployment", "mode", "origin")
_TIMINGS = ("duration_seconds", "first_byte_seconds", "first_content_seconds")
_PARTIAL = {"partial", "incomplete", "cancelled", "canceled", "streaming", "in_progress"}
_STATES_UNKNOWN = {"unknown", "missing", "unavailable", "unverified", "invalid", "inconsistent",
                   "normalized_unverified", "unsupported", "absent", "null", "conflict",
                   "partial", "incomplete", "unmapped"}
_PROVIDERS = {"openai", "anthropic", "google", "gemini", "vertex_ai", "bedrock", "azure",
              "mistral", "groq", "deepseek", "qwen", "xai", "unknown", "other"}
_ENDPOINTS = {"chat", "responses", "messages", "completions", "generate_content", "embeddings",
              "batch", "unknown", "other"}
_MODES = {"callback", "gateway", "import", "unknown", "other"}
_ORIGINS = {"live", "recorded", "simulation", "synthetic", "unknown", "other"}
_PROVENANCE = {"unknown", "native", "normalized", "litellm", "provider", "provider_native", "sdk",
               "gateway", "callback", "synthetic", "fixture", "imported", "reported", "live_capture",
               "recorded_capture", "synthetic_test", "simulation", "normalized_only"}
_FORMATS = {"auto", "native", "unknown", "normalized", "litellm", "litellm_chat", "openai_chat",
            "openai_responses", "anthropic_messages", "bedrock_converse", "gemini_generate_content",
            "gemini_interactions", "deepseek_chat"}
_STATUSES = {"success", "failed", "failure", "error", "completed", "unknown", "other", *_PARTIAL}
_MAX_GROUPS = 64
_MAX_DETAILS = 200
_MAX_TRENDS = 120
_MIN_SAMPLES = 20
_FINGERPRINT = re.compile(r"v1:[0-9a-f]{64}\Z")


@dataclass(frozen=True)
class _Observation:
    dimensions: tuple[str, ...]
    timestamp: datetime | None
    status: str
    tokens: dict[str, int | None]
    timings: dict[str, float | None]
    partial: bool
    response_cache_hit: bool
    fingerprint: str | None
    scope: str
    invalid_fields: int
    provenance: str
    usage_format: str


def _text(value: object, default: str = "unknown") -> str:
    if not isinstance(value, str) or not value:
        return default
    return value if len(value) <= 128 else "id:" + digest(value.encode("utf-8", errors="replace"))


def _timestamp(value: object) -> datetime | None:
    if not isinstance(value, str) or len(value) > 64:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(UTC) if parsed.tzinfo is not None else None
    except (ValueError, OverflowError):
        return None


def _number(value: object) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 2**63 - 1:
        return value
    return None


def _timing(value: object) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            number = float(value)
            return number if math.isfinite(number) and number >= 0 else None
        except OverflowError:
            pass
    return None


def _clean(event: dict[str, Any]) -> _Observation:
    source = event.get("usage", event)
    usage: dict[str, Any] = source if isinstance(source, dict) else {}
    states = usage.get("states", {})
    states = states if isinstance(states, dict) else {}
    tokens: dict[str, int | None] = {}
    invalid = 0
    for field in _TOKENS:
        raw = usage.get(field)
        value = _number(raw)
        state_alias = {"input_tokens": "input_state", "cache_read_tokens": "cache_read_state",
                       "cache_write_tokens": "cache_write_state", "output_tokens": "output_state"}
        alias = usage.get(state_alias.get(field, ""))
        state = states.get(field, alias)
        if state == "unknown" and isinstance(alias, str):
            state = alias
        if isinstance(state, dict):
            state = state.get("state")
        state = "" if state is None else state if isinstance(state, str) else "invalid"
        if isinstance(state, str) and state in _STATES_UNKNOWN:
            value = None
        if (value == 0 and field in {"cache_read_tokens", "cache_write_tokens"}
                and (state == "normalized" or (
                    _text(usage.get("provenance")) in {"normalized", "normalized_only", "litellm"}
                    and state not in {"known", "reported", "verified", "native", "present", "observed"}))):
            value = None
        invalid += int(raw is not None and _number(raw) is None)
        tokens[field] = value
    total, read = tokens["input_tokens"], tokens["cache_read_tokens"]
    if total is not None and read is not None and read > total:
        tokens["cache_read_tokens"] = None
        invalid += 1
    parts = [tokens[field] for field in _TOKENS[1:4]]
    if total is not None:
        known_sum = sum(part for part in parts if part is not None)
        if known_sum > total or (all(part is not None for part in parts) and known_sum != total):
            for field in _TOKENS[1:4]:
                invalid += int(tokens[field] is not None)
                tokens[field] = None
    status = _text(event.get("status"))
    status = status if status in _STATUSES else "other"
    metadata = {name: _text(event.get(name)) for name in _DIMENSIONS}
    metadata["mode"] = _text(event.get("mode", event.get("capture_surface")))
    model_fp = event.get("model_fingerprint")
    if metadata["model"] == "unknown" and isinstance(model_fp, str) and _FINGERPRINT.fullmatch(model_fp):
        metadata["model"] = model_fp
    dimensions = tuple(metadata[name] for name in _DIMENSIONS)
    origin = dimensions[-1]
    if origin not in _ORIGINS:
        dimensions = (*dimensions[:-1], "other")
    fp = event.get("fingerprint", event.get("prefix_fingerprint"))
    fingerprint = fp if isinstance(fp, str) and _FINGERPRINT.fullmatch(fp) else None
    provenance = _text(usage.get("provenance"))
    usage_format = _text(usage.get("usage_format"))
    return _Observation(
        dimensions, _timestamp(event.get("timestamp")), status, tokens,
        {name: _timing(event.get(name)) for name in _TIMINGS},
        status in _PARTIAL or event.get("usage_complete") is False or event.get("complete") is False
        or usage.get("complete") is False or usage.get("state") == "partial"
        or _text(usage.get("usage_state")) in _PARTIAL
        or _text(usage.get("terminal")) in _PARTIAL
        or (usage.get("stream_complete") is False and usage.get("usage_complete") is not True),
        event.get("response_cache_hit") is True, fingerprint,
        _text(event.get("fingerprint_scope", event.get("prefix_scope"))), invalid,
        provenance if provenance in _PROVENANCE else "other",
        usage_format if usage_format in _FORMATS else "other",
    )


def _observations(events: list[dict[str, Any]]) -> tuple[list[_Observation], int, int]:
    observations: list[_Observation] = []
    attempts: dict[tuple[str, str], tuple[int, tuple[bool, str, int]]] = {}
    duplicates = invalid = 0
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            invalid += 1
            continue
        row = _clean(event)
        attempt = event.get("attempt_id")
        if not isinstance(attempt, str) or not attempt or len(attempt) > 256:
            observations.append(row)
            continue
        key = (row.dimensions[-1], attempt)
        score = (not row.partial, row.timestamp.isoformat() if row.timestamp else "", index)
        previous = attempts.get(key)
        if previous is None:
            attempts[key] = (len(observations), score)
            observations.append(row)
        else:
            duplicates += 1
            if score > previous[1]:
                observations[previous[0]] = row
                attempts[key] = (previous[0], score)
    return observations, duplicates, invalid


def _ratio(numerator: int, denominator: int, included: int, total: int) -> dict[str, Any]:
    return {"value": numerator / denominator if denominator else None,
            "numerator": numerator, "denominator": denominator,
            "included_requests": included, "excluded_requests": total - included}


def _comparable(row: _Observation) -> bool:
    return (not row.partial and not row.response_cache_hit
            and row.tokens["input_tokens"] is not None
            and row.tokens["cache_read_tokens"] is not None)


def _read_comparable(row: _Observation) -> bool:
    return (not row.partial and not row.response_cache_hit
            and row.tokens["cache_read_tokens"] is not None)


def _summary(rows: list[_Observation]) -> dict[str, Any]:
    usage: dict[str, int | None] = {}
    coverage: dict[str, Any] = {}
    for field in _TOKENS:
        values = [row.tokens[field] for row in rows
                  if not row.response_cache_hit and row.tokens[field] is not None]
        usage[field] = sum(value for value in values if value is not None) if values else None
        coverage[field] = {"known": len(values), "total": len(rows),
                           "ratio": len(values) / len(rows) if rows else None}
    comparable = [row for row in rows if _comparable(row)]
    reads = sum(row.tokens["cache_read_tokens"] or 0 for row in comparable)
    inputs = sum(row.tokens["input_tokens"] or 0 for row in comparable)
    read_comparable = [row for row in rows if _read_comparable(row)]
    hits = sum((row.tokens["cache_read_tokens"] or 0) > 0 for row in read_comparable)
    latency: dict[str, Any] = {}
    for timing in _TIMINGS:
        values_float = sorted(value for row in rows if (value := row.timings[timing]) is not None)
        latency[timing] = {
            "samples": len(values_float),
            "p50": values_float[math.ceil(len(values_float) * 0.5) - 1] if values_float else None,
            "p95": values_float[math.ceil(len(values_float) * 0.95) - 1] if values_float else None,
        }
    response_usage: dict[str, int | None] = {}
    for field in _TOKENS:
        response_values = [row.tokens[field] for row in rows
                           if row.response_cache_hit and row.tokens[field] is not None]
        response_usage[field] = sum(value for value in response_values if value is not None
                                   ) if response_values else None
    return {"requests": len(rows), "usage": usage, "coverage": coverage,
            "response_cache_usage": response_usage,
            "origins": dict(sorted(Counter(row.dimensions[-1] for row in rows).items())),
            "usage_provenance": dict(sorted(Counter(row.provenance for row in rows).items())),
            "usage_formats": dict(sorted(Counter(row.usage_format for row in rows).items())),
            "ratios": {"token_hit_rate": _ratio(reads, inputs, len(comparable), len(rows)),
                       "request_hit_rate": _ratio(hits, len(read_comparable),
                                                  len(read_comparable), len(rows))},
            "latency": latency}


def _groups(rows: list[_Observation]) -> tuple[list[dict[str, Any]], int]:
    grouped: dict[tuple[str, ...], list[_Observation]] = defaultdict(list)
    for row in rows:
        grouped[row.dimensions].append(row)
    if len(grouped) > _MAX_GROUPS:
        overflow_keys = {("other",) * (len(_DIMENSIONS) - 1) + (row.dimensions[-1],) for row in rows}
        candidates = sorted((key for key in grouped if key not in overflow_keys),
                            key=lambda key: (-len(grouped[key]), key))
        retained = set(candidates[:_MAX_GROUPS - len(overflow_keys)])
        overflow = [row for key, values in grouped.items() if key not in retained for row in values]
        grouped = {key: values for key, values in grouped.items() if key in retained}
        for key in sorted(overflow_keys):
            values = [row for row in overflow if row.dimensions[-1] == key[-1]]
            if values:
                grouped[key] = values
    else:
        overflow = []
    return [{**dict(zip(_DIMENSIONS, key, strict=True)), **_summary(grouped[key])}
            for key in sorted(grouped)], len(overflow)


def _findings(rows: list[_Observation]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, ...], list[_Observation]] = defaultdict(list)
    model_groups: dict[tuple[str, ...], list[_Observation]] = defaultdict(list)
    for row in rows:
        if _comparable(row) and row.timestamp is not None:
            grouped[(*row.dimensions, row.scope)].append(row)
            model_groups[(row.dimensions[0], *row.dimensions[2:], row.scope)].append(row)
    findings: list[dict[str, Any]] = []
    for key, values in sorted(grouped.items()):
        if len(values) < _MIN_SAMPLES:
            continue
        ordered = sorted(values, key=lambda row: row.timestamp or datetime.min)
        midpoint = len(ordered) // 2
        before = _summary(ordered[:midpoint])["ratios"]["token_hit_rate"]["value"]
        after = _summary(ordered[midpoint:])["ratios"]["token_hit_rate"]["value"]
        context: dict[str, Any] = {
            "classification": "hypothesis", "minimum_samples": _MIN_SAMPLES,
            "samples": len(values), "dimensions": dict(zip(_DIMENSIONS, key[:6], strict=True)),
        }
        if before is not None and after is not None and before - after >= 0.3 and after <= before / 2:
            findings.append({**context, "kind": "hit_rate_collapse", "before": before, "after": after,
                             "message": "Observed token hit-rate decrease in matched groups. "
                             "Investigate prefix, route/model, traffic, eviction or retention changes; "
                             "a TTL cause is unproven."})
        fingerprints = {row.fingerprint for row in values if row.fingerprint is not None}
        if len(fingerprints) >= max(3, len(values) // 2):
            findings.append({**context, "kind": "prefix_drift", "distinct_prefixes": len(fingerprints),
                             "message": "Many scoped prefix fingerprints differ. Check declared "
                             "prefix boundaries, model/tool/history changes; causality is unproven."})
        seen: dict[str, _Observation] = {}
        for row in ordered:
            if row.fingerprint is None:
                continue
            previous = seen.get(row.fingerprint)
            if (previous is not None and previous.timestamp is not None and row.timestamp is not None
                    and (previous.tokens["cache_read_tokens"] or 0) > 0
                    and row.tokens["cache_read_tokens"] == 0):
                gap = (row.timestamp - previous.timestamp).total_seconds()
                if gap > 0:
                    findings.append({**context, "kind": "reuse_gap", "gap_seconds": gap,
                                     "message": "A scoped prefix read was followed by a miss after "
                                     "this observed gap. Retention/TTL, eviction or routing are "
                                     "hypotheses; expiry is unproven, not a guaranteed TTL."})
                    break
            seen[row.fingerprint] = row
        if len(findings) >= _MAX_GROUPS:
            break
    for values in model_groups.values():
        if len(values) < _MIN_SAMPLES:
            continue
        ordered = sorted(values, key=lambda row: row.timestamp or datetime.min)
        midpoint = len(ordered) // 2
        before_models = {row.dimensions[1] for row in ordered[:midpoint]}
        after_models = {row.dimensions[1] for row in ordered[midpoint:]}
        if before_models != after_models and "unknown" not in before_models | after_models:
            findings.append({"kind": "model_mix_change", "classification": "hypothesis",
                             "minimum_samples": _MIN_SAMPLES, "samples": len(values),
                             "message": "Model identities differ between observed time halves. "
                             "Investigate configured routing/model changes; an effect on cache "
                             "hits or TTL is unproven."})
        if len(findings) >= _MAX_GROUPS:
            break
    return findings[:_MAX_GROUPS]


def aggregate(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate normalized observations; unknowns remain null with field coverage.

    Same-origin repeated attempt IDs select a terminal snapshot, then latest UTC
    timestamp. Without attempt identity no deduplication is inferred. Input is
    never interpreted as raw provider usage; normalize it at ingestion first.
    """
    rows, duplicates, invalid = _observations(events)
    groups, overflow = _groups(rows)
    timestamps = sorted(row.timestamp for row in rows if row.timestamp is not None)
    buckets: dict[str, list[_Observation]] = defaultdict(list)
    for row in rows:
        if row.timestamp is not None:
            bucket = row.timestamp.replace(second=0, microsecond=0).isoformat()
            buckets[bucket].append(row)
    origins = dict(sorted(Counter(row.dimensions[-1] for row in rows).items()))
    return {
        "schema_version": 1, "generated_at": utc_now(), **_summary(rows),
        "window": {"start": timestamps[0].isoformat() if timestamps else None,
                   "end": timestamps[-1].isoformat() if timestamps else None,
                   "unknown_timestamps": len(rows) - len(timestamps)},
        "origins": origins, "statuses": dict(sorted(Counter(row.status for row in rows).items())),
        "partial_requests": sum(row.partial for row in rows),
        "response_cache_hits": sum(row.response_cache_hit for row in rows),
        "deduplicated_observations": duplicates, "invalid_events": invalid,
        "invalid_usage_fields": sum(row.invalid_fields for row in rows),
        "label_overflow_requests": overflow, "groups": groups,
        "cost": {"estimated_cost": None, "savings": None, "currency": None,
                 "priced_requests": 0, "total_requests": len(rows),
                 "reason": "Unavailable: no scoped tariff, write-semantics and matched baseline "
                           "evidence is configured. Supplied arbitrary cost fields are not trusted."},
        "trends": [{"timestamp": key, **_summary(buckets[key])}
                   for key in sorted(buckets)[-_MAX_TRENDS:]],
        "omitted_trend_buckets": max(0, len(buckets) - _MAX_TRENDS),
        "requests_detail": [
            {"id": f"request-{index + 1:06d}",
             **dict(zip(_DIMENSIONS, row.dimensions, strict=True)),
             "timestamp": row.timestamp.isoformat() if row.timestamp else None,
             "status": row.status, "usage": row.tokens, "fingerprint": row.fingerprint,
             "partial": row.partial, "usage_provenance": row.provenance,
             "usage_format": row.usage_format}
            for index, row in enumerate(rows[:_MAX_DETAILS])],
        "omitted_request_details": max(0, len(rows) - _MAX_DETAILS),
        "findings": _findings(rows),
        "policy": {"group_budget": _MAX_GROUPS, "request_detail_budget": _MAX_DETAILS,
                   "trend_bucket_seconds": 60, "minimum_finding_samples": _MIN_SAMPLES,
                   "deduplication": "terminal then latest snapshot for same-origin attempt_id",
                   "metrics": "Prometheus 0.0.4 retained-window gauges; model/deployment aliases "
                              "map to other. Detailed identities are local JSON/HTML only.",
                   "limits": "Coverage is among supplied observations; dropped/unobserved calls "
                   "are unknown. Select one authoritative observation layer; records without "
                   "shared attempt IDs may double count. Mixed origins are not live measurements. "
                   "Known token sums may be partial: consult coverage. No TTL or causal proof."},
    }


def _display(value: object) -> str:
    return "unavailable" if value is None else escape(str(value), quote=True)


def _table(headers: tuple[str, ...], rows: list[list[object]]) -> str:
    return ("<table><thead><tr>" + "".join(f"<th scope=\"col\">{escape(h)}</th>" for h in headers)
            + "</tr></thead><tbody>" + "".join(
                "<tr>" + "".join(f"<td>{_display(cell)}</td>" for cell in row) + "</tr>"
                for row in rows) + "</tbody></table>")


def dashboard_html(events: list[dict[str, Any]]) -> str:
    """Return a portable static report with safe embedded JSON and native details."""
    report = aggregate(events)
    data = json.dumps(report, ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")
    data = data.replace(">", "\\u003e").replace("&", "\\u0026")
    coverage = _table(("Usage field", "Known token sum", "Known requests", "Observed requests"), [
        [field, report["usage"][field], report["coverage"][field]["known"], report["requests"]]
        for field in _TOKENS])
    ratios = _table(("Ratio", "Value (0–1)", "Numerator", "Denominator", "Included", "Excluded"), [
        [name, *(row[key] for key in ("value", "numerator", "denominator",
                                      "included_requests", "excluded_requests"))]
        for name, row in report["ratios"].items()])
    groups = _table((*_DIMENSIONS, "Requests", "Token hit ratio"), [
        [*(row[field] for field in _DIMENSIONS), row["requests"],
         row["ratios"]["token_hit_rate"]["value"]] for row in report["groups"]])
    trends = _table(("Minute UTC", "Requests", "Token hit ratio", "Comparable requests"), [
        [row["timestamp"], row["requests"], row["ratios"]["token_hit_rate"]["value"],
         row["ratios"]["token_hit_rate"]["included_requests"]] for row in report["trends"]])
    details = _table(("Local ID", "Time UTC", "Provider", "Model", "Status", "Scoped prefix ID"), [
        [row[key] for key in ("id", "timestamp", "provider", "model", "status", "fingerprint")]
        for row in report["requests_detail"]])
    findings = "".join(f"<li><strong>Hypothesis ({row['samples']} samples; minimum "
                       f"{row['minimum_samples']}):</strong> {_display(row['message'])}</li>"
                       for row in report["findings"]) or "<li>No finding meets the sample policy.</li>"
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="default-src &#39;none&#39;; '
        'style-src &#39;unsafe-inline&#39;">'
        '<title>Cache observation dashboard</title><style>'
        'body{font:16px system-ui,sans-serif;max-width:1200px;margin:2rem auto;padding:0 1rem;'
        'color:#172635;background:#f8fafc}h1,h2{line-height:1.2}table{border-collapse:collapse;'
        'width:100%;margin:1rem 0;background:white}th,td{text-align:left;padding:.5rem;'
        'border:1px solid #ccd5df;overflow-wrap:anywhere}caption{text-align:left}section{'
        'overflow-x:auto}summary{cursor:pointer;font-weight:600}code{overflow-wrap:anywhere}'
        '</style></head><body><main><h1>Cache observation dashboard</h1>'
        f'<p>Generated UTC: {_display(report["generated_at"])}. Retained observations: '
        f'{report["requests"]}. Origins: {_display(report["origins"])}.</p>'
        f'<p>Window: {_display(report["window"]["start"])} to '
        f'{_display(report["window"]["end"])}. Unknown timestamps: '
        f'{report["window"]["unknown_timestamps"]}.</p>'
        f'<p>{_display(report["policy"]["limits"])}</p>'
        '<section><h2>Coverage and token accounting</h2><p>Cache read/write are subsets '
        'of inclusive input; they are not added to it. Partial known sums are shown with '
        f'coverage.</p><p>Usage provenance: {_display(report["usage_provenance"])}. '
        f'Formats: {_display(report["usage_formats"])}.</p>{coverage}'
        f'<p>Partial requests: {report["partial_requests"]}; '
        f'invalid usage fields: {report["invalid_usage_fields"]}; deduplicated snapshots: '
        f'{report["deduplicated_observations"]}; response-cache hits: '
        f'{report["response_cache_hits"]}. Response-cache usage is excluded from provider '
        'token sums.</p></section>'
        f'<section><h2>Comparable hit metrics</h2>{ratios}</section>'
        f'<section><h2>Provider, model and route dimensions</h2>{groups}<p>Overflow requests: '
        f'{report["label_overflow_requests"]}.</p></section>'
        '<section><h2>UTC trends</h2><p>Only observed minute buckets appear; gaps are not zero '
        f'traffic. Older omitted buckets: {report["omitted_trend_buckets"]}.</p>{trends}</section>'
        f'<section><h2>Cost and savings</h2><p>{_display(report["cost"]["reason"])}</p></section>'
        f'<section><h2>Diagnostic hypotheses</h2><ul>{findings}</ul></section>'
        '<section><h2>Local prefix drilldown</h2><p>Versioned keyed fingerprints correlate '
        'declared bytes within a scope. They are pseudonymous and do not prove provider '
        'token-prefix equality. Raw request IDs and prompt content are excluded.</p>'
        f'<details><summary>Show up to {_MAX_DETAILS} request observations</summary>{details}'
        f'<p>Omitted details: {report["omitted_request_details"]}.</p></details></section>'
        f'<script id="cacheopt-data" type="application/json">{data}</script>'
        '</main></body></html>'
    )


def _label(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


def _metric_dimensions(group: dict[str, Any]) -> dict[str, str]:
    result: dict[str, str] = {}
    allowed = {"provider": _PROVIDERS, "endpoint": _ENDPOINTS, "mode": _MODES, "origin": _ORIGINS}
    for name in _DIMENSIONS:
        value = str(group[name])
        if name in {"model", "deployment"}:
            result[name] = value if value in {"other", "unknown"} else "other"
        else:
            result[name] = value if value in allowed[name] else "other"
    return result


def prometheus(events: list[dict[str, Any]]) -> str:
    """Prometheus text 0.0.4; snapshot gauges, bounded labels, missing samples omitted."""
    report = aggregate(events)
    samples: dict[str, list[str]] = defaultdict(list)

    def add(name: str, value: int | float | None, labels: dict[str, str] | None = None) -> None:
        if value is None:
            return
        label_text = "{" + ",".join(f'{key}="{_label(val)}"' for key, val in sorted(
            (labels or {}).items())) + "}" if labels else ""
        samples["cacheopt_window_" + name].append(f"{label_text} {value}")

    rows, _, _ = _observations(events)
    metric_rows = [replace(row, dimensions=tuple(_metric_dimensions(
        dict(zip(_DIMENSIONS, row.dimensions, strict=True))).values())) for row in rows]
    groups, metric_overflow = _groups(metric_rows)
    for group in groups:
        labels = {name: str(group[name]) for name in _DIMENSIONS}
        add("requests", group["requests"], labels)
        for field in _TOKENS:
            add(field, group["usage"][field], labels)
            add("usage_known_requests", group["coverage"][field]["known"], {**labels, "field": field})
        for name in ("token_hit_rate", "request_hit_rate"):
            add(name.replace("rate", "ratio"), group["ratios"][name]["value"], labels)
        add("comparable_requests", group["ratios"]["token_hit_rate"]["included_requests"], labels)
    for name in ("deduplicated_observations", "invalid_events", "invalid_usage_fields",
                 "partial_requests", "response_cache_hits"):
        add(name, report[name])
    add("label_overflow_requests", metric_overflow)
    last = _timestamp(report["window"]["end"])
    add("last_observation_timestamp_seconds", last.timestamp() if last else None)
    lines = ["# Retained-window snapshot; gauges may decrease. Prometheus text 0.0.4."]
    for name, values in sorted(samples.items()):
        lines.extend([f"# HELP {name} Retained observation window {name.removeprefix('cacheopt_window_')}.",
                      f"# TYPE {name} gauge"])
        lines.extend(name + value for value in sorted(values))
    return "\n".join(lines) + "\n"
