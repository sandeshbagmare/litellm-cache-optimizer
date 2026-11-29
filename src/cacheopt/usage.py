"""Conservative, content-free usage normalization.

Mappings follow knowledge/notes/{R08,R16,S02,S10,F02,F03}. These are schema
adapters, not assertions of model support, wire provenance, or billed cost.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from itertools import islice
from typing import Any, cast

UsageMapper = Callable[[Mapping[str, object]], Mapping[str, object]]
_MISSING = object()
_INVALID = object()
_LIMIT = 256
_FIELDS = (
    "input_tokens",
    "ordinary_input_tokens",
    "cache_read_tokens",
    "cache_write_tokens",
    "output_tokens",
    "reasoning_output_tokens",
    "tool_input_tokens",
    "provider_total_tokens",
)
_RAW_KEYS = frozenset(
    {
        *_FIELDS,
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "inputTokens",
        "outputTokens",
        "totalTokens",
        "cacheReadInputTokens",
        "cacheWriteInputTokens",
        "cacheReadInputTokenCount",
        "cacheWriteInputTokenCount",
        "cache_read_input_tokens",
        "cache_creation_input_tokens",
        "prompt_tokens_details",
        "input_tokens_details",
        "completion_tokens_details",
        "output_tokens_details",
        "cached_tokens",
        "cache_write_tokens_details",
        "ttl_30m_tokens",
        "ttl_12h_tokens",
        "cache_creation",
        "cache_creation_tokens",
        "cache_creation_token_details",
        "ephemeral_5m_input_tokens",
        "ephemeral_1h_input_tokens",
        "cacheDetails",
        "ttl",
        "promptTokenCount",
        "prompt_token_count",
        "cachedContentTokenCount",
        "cached_content_token_count",
        "candidatesTokenCount",
        "candidates_token_count",
        "thoughtsTokenCount",
        "thoughts_token_count",
        "toolUsePromptTokenCount",
        "tool_use_prompt_token_count",
        "totalTokenCount",
        "total_token_count",
        "total_cached_tokens",
        "prompt_cache_hit_tokens",
        "prompt_cache_miss_tokens",
        "reasoning_tokens",
    }
)
_ENVELOPE_KEYS = frozenset(
    {
        "usage",
        "usageMetadata",
        "usage_metadata",
        "response",
        "body",
        "result",
        "message",
        "metadata",
        "type",
        "object",
        "status",
        "choices",
        "finish_reason",
        "sequence_number",
        "events",
        "chunks",
        "usage_format",
    }
)
_BLOCKED = frozenset(
    {
        "content",
        "messages",
        "prompt",
        "input",
        "output",
        "request",
        "request_id",
        "custom_id",
        "api_key",
        "authorization",
        "metadata",
        "tools",
        "arguments",
        "text",
    }
)
_SAFE_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}\Z")


@dataclass(frozen=True)
class _Spec:
    fields: Mapping[str, tuple[str, ...]]
    basis: str = "inclusive"
    native: bool = True
    ttl_parent: str = ""
    ttl_fields: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class _Count:
    value: int | None = None
    state: str = "absent"
    path: str | None = None
    presence: str = "absent"


def _openai(prefix: str, output: str) -> _Spec:
    return _Spec(
        {
            "input_tokens": (prefix,),
            "output_tokens": (output,),
            "cache_read_tokens": (f"{prefix}_details.cached_tokens",),
            "cache_write_tokens": (f"{prefix}_details.cache_write_tokens",),
            "provider_total_tokens": ("total_tokens",),
            "reasoning_output_tokens": (f"{output}_details.reasoning_tokens",),
        },
        ttl_parent=f"{prefix}_details.cache_write_tokens_details",
        ttl_fields=(("30m", "ttl_30m_tokens"), ("12h", "ttl_12h_tokens")),
    )


_SPECS: dict[str, _Spec] = {
    "openai_chat": _openai("prompt_tokens", "completion_tokens"),
    "openai_responses": _openai("input_tokens", "output_tokens"),
    "anthropic_messages": _Spec(
        {
            "ordinary_input_tokens": ("input_tokens",),
            "output_tokens": ("output_tokens",),
            "cache_read_tokens": ("cache_read_input_tokens",),
            "cache_write_tokens": ("cache_creation_input_tokens",),
        },
        basis="disjoint",
        ttl_parent="cache_creation",
        ttl_fields=(("5m", "ephemeral_5m_input_tokens"), ("1h", "ephemeral_1h_input_tokens")),
    ),
    "bedrock_converse": _Spec(
        {
            "ordinary_input_tokens": ("inputTokens",),
            "output_tokens": ("outputTokens",),
            "cache_read_tokens": ("cacheReadInputTokens", "cacheReadInputTokenCount"),
            "cache_write_tokens": ("cacheWriteInputTokens", "cacheWriteInputTokenCount"),
            "provider_total_tokens": ("totalTokens",),
        },
        basis="disjoint",
    ),
    "gemini_generate_content": _Spec(
        {
            "input_tokens": ("promptTokenCount", "prompt_token_count"),
            "output_tokens": ("candidatesTokenCount", "candidates_token_count"),
            "cache_read_tokens": ("cachedContentTokenCount", "cached_content_token_count"),
            "reasoning_output_tokens": ("thoughtsTokenCount", "thoughts_token_count"),
            "tool_input_tokens": ("toolUsePromptTokenCount", "tool_use_prompt_token_count"),
            "provider_total_tokens": ("totalTokenCount", "total_token_count"),
        }
    ),
    "gemini_interactions": _Spec({"cache_read_tokens": ("total_cached_tokens",)}),
    "deepseek_chat": _Spec(
        {
            "input_tokens": ("prompt_tokens",),
            "output_tokens": ("completion_tokens",),
            "cache_read_tokens": ("prompt_cache_hit_tokens",),
            "ordinary_input_tokens": ("prompt_cache_miss_tokens",),
            "provider_total_tokens": ("total_tokens",),
        }
    ),
    "litellm": _Spec(
        {
            "input_tokens": ("prompt_tokens",),
            "output_tokens": ("completion_tokens",),
            "cache_read_tokens": ("cache_read_input_tokens", "prompt_tokens_details.cached_tokens"),
            "cache_write_tokens": (
                "cache_creation_input_tokens",
                "prompt_tokens_details.cache_creation_tokens",
                "prompt_tokens_details.cache_write_tokens",
            ),
            "provider_total_tokens": ("total_tokens",),
            "reasoning_output_tokens": ("completion_tokens_details.reasoning_tokens",),
        },
        native=False,
        ttl_parent="prompt_tokens_details.cache_creation_token_details",
        ttl_fields=(("5m", "ephemeral_5m_input_tokens"), ("1h", "ephemeral_1h_input_tokens")),
    ),
    "normalized": _Spec({field: (field,) for field in _FIELDS}, native=False),
}
_SPECS["litellm_chat"] = _SPECS["litellm"]
_SPECS["litellm_responses"] = replace(_SPECS["openai_responses"], native=False)
_SPECS["litellm_messages"] = replace(_SPECS["anthropic_messages"], native=False)
_CUSTOM: dict[str, UsageMapper] = {}


def add_mapping(name: str, mapper: UsageMapper) -> None:
    """Register a normalized counter mapper, replacing an earlier custom mapping.

    The callable receives a bounded numeric-only usage subtree, never the full
    response. Its output uses the public counter names; extra output is dropped.
    Custom values are normalized, with native presence explicitly unknown.
    """
    if not _SAFE_NAME.fullmatch(name) or not callable(mapper):
        raise ValueError("A mapping needs an identifier and a callable.")
    if name in _SPECS or name == "auto":
        raise ValueError("Built-in usage mappings cannot be replaced.")
    _CUSTOM[name] = mapper


register_mapping = add_mapping


def _mapping(value: object) -> Mapping[str, object] | None:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    fields = getattr(value, "model_fields_set", None)
    if isinstance(fields, (set, frozenset)):
        return {
            name: getattr(value, name, _MISSING)
            for name in _RAW_KEYS | _ENVELOPE_KEYS
            if name in fields
        }
    return None


def _surface(value: object) -> str:
    if isinstance(value, Mapping):
        return "mapping"
    return "sdk_fields_set" if _mapping(value) is not None else "unknown"


def _at(value: object, path: str) -> object:
    for part in path.split("."):
        if value is _MISSING or value is None:
            return value
        node = _mapping(value)
        if node is None:
            return _INVALID
        value = node.get(part, _MISSING)
    return value


def _safe_tree(
    value: object,
    *,
    vetted: bool = False,
    depth: int = 0,
    preserve_invalid: bool = False,
    budget: list[int] | None = None,
) -> object:
    """Bound diagnostics and custom inputs without invoking arbitrary serializers."""
    if budget is None:
        budget = [512]
    if depth > 6 or budget[0] <= 0:
        return _MISSING
    budget[0] -= 1
    if value is None or type(value) is int:
        return value
    node = _mapping(value)
    if node is not None:
        result: dict[str, object] = {}
        for index, (key, child) in enumerate(node.items()):
            if index >= 128 or budget[0] <= 0:
                break
            if (
                not isinstance(key, str)
                or not _SAFE_NAME.fullmatch(key)
                or key in _BLOCKED
                or (vetted and key not in _RAW_KEYS)
            ):
                continue
            if preserve_invalid and key == "ttl" and child in ("5m", "1h"):
                result[key] = child
                continue
            safe = _safe_tree(
                child,
                vetted=vetted,
                depth=depth + 1,
                preserve_invalid=preserve_invalid,
                budget=budget,
            )
            if safe is not _MISSING:
                result[key] = safe
        return result
    if isinstance(value, (list, tuple)):
        items: list[object] = []
        for child in value[:64]:
            if budget[0] <= 0:
                break
            safe = _safe_tree(
                child,
                vetted=vetted,
                depth=depth + 1,
                preserve_invalid=preserve_invalid,
                budget=budget,
            )
            if safe is not _MISSING:
                items.append(safe)
        return items
    return _INVALID if preserve_invalid else _MISSING


def _locate(value: object, depth: int = 0) -> tuple[object, str]:
    if depth > 5:
        return _MISSING, "invalid"
    node = _mapping(value)
    if node is None:
        return _MISSING, "invalid"
    for path in ("response.body", "response", "result.message", "message", "metadata"):
        nested = _at(value, path)
        nested_map = _mapping(nested)
        if nested_map is not None and any(
            key in nested_map for key in ("usage", "usageMetadata", "usage_metadata")
        ):
            return _locate(nested, depth + 1)
    for name in ("usageMetadata", "usage_metadata", "usage"):
        if name in node:
            usage = node[name]
            if usage is None:
                return None, "null"
            return (usage, "present") if _mapping(usage) is not None else (_MISSING, "invalid")
    if any(key in node for key in _ENVELOPE_KEYS) and not any(key in node for key in _RAW_KEYS):
        return _MISSING, "absent"
    return value, "present"


def _terminal(value: object, depth: int = 0) -> str:
    if depth > 5:
        return "unknown"
    if isinstance(value, (list, tuple)):
        states = [_terminal(item, depth + 1) for item in value[:_LIMIT]]
        return next((state for state in reversed(states) if state != "unknown"), "unknown")
    node = _mapping(value)
    if node is None:
        return "unknown"
    for name in ("status", "type"):
        state = node.get(name)
        if isinstance(state, str):
            state = {
                "message_stop": "completed",
                "succeeded": "completed",
                "error": "failed",
                "response.completed": "completed",
                "response.incomplete": "incomplete",
                "response.failed": "failed",
            }.get(state, state)
            if state in {
                "completed",
                "incomplete",
                "failed",
                "cancelled",
                "canceled",
                "expired",
                "errored",
                "queued",
                "in_progress",
            }:
                return state
    for name in ("response", "result", "message", "events", "chunks"):
        state = _terminal(node.get(name), depth + 1)
        if state != "unknown":
            return state
    return "unknown"


def _infer(payload: object, usage: object) -> str:
    declared = _at(payload, "usage_format")
    if isinstance(declared, str) and declared in _SPECS | _CUSTOM:
        return declared
    node = _mapping(usage)
    if node is None:
        return "unknown"
    if "prompt_cache_hit_tokens" in node or "prompt_cache_miss_tokens" in node:
        return "deepseek_chat"
    if "prompt_tokens" in node:
        return "litellm"
    if any(key in node for key in ("cache_read_input_tokens", "cache_creation_input_tokens")):
        return "anthropic_messages"
    if any(key in node for key in ("inputTokens", "cacheReadInputTokens", "cacheWriteInputTokens")):
        return "bedrock_converse"
    if any(
        key in node
        for key in (
            "promptTokenCount",
            "prompt_token_count",
            "cachedContentTokenCount",
            "cached_content_token_count",
        )
    ):
        return "gemini_generate_content"
    if "input_tokens_details" in node or _at(payload, "object") == "response":
        return "openai_responses"
    if "total_cached_tokens" in node:
        return "gemini_interactions"
    return "unknown"


def _read(
    value: object,
    paths: tuple[str, ...],
    native: bool,
    surface: str,
    warnings: list[str],
    field: str,
) -> _Count:
    selected = _Count(presence="unknown" if _mapping(value) is None else "absent")
    for path in paths:
        raw = _at(value, path)
        if raw is _MISSING:
            continue
        if raw is None:
            count = _Count(state="null", path=path, presence="null")
        elif type(raw) is int and raw >= 0:
            count = _Count(
                raw, "observed" if native else "normalized", path, surface if native else "unknown"
            )
        else:
            count = _Count(state="invalid", path=path, presence="invalid")
        if selected.path is None:
            selected = count
        elif (count.value, count.state) != (selected.value, selected.state):
            warnings.append(f"alias_conflict:{field}")
    if selected.state == "invalid":
        warnings.append(f"invalid_counter:{field}")
    return selected


def _derived(value: int | None, state: str = "derived") -> _Count:
    return _Count(value, state if value is not None else "absent", presence="derived")


def _merge(
    previous: dict[str, object],
    incoming: Mapping[str, object],
    warnings: list[str],
    path: str = "",
    finalized: bool = False,
) -> None:
    for key, value in incoming.items():
        name = f"{path}.{key}" if path else key
        old = previous.get(key)
        if isinstance(old, dict) and isinstance(value, Mapping):
            _merge(old, value, warnings, name, finalized)
        else:
            if finalized and key in previous and old != value:
                warnings.append("conflicting_final_usage")
            if type(old) is int and type(value) is int and value < old:
                warnings.append(f"decreasing_cumulative_counter:{name}")
            previous[key] = value


def _collect(payload: object, warnings: list[str]) -> tuple[object, str, str, bool | None, bool]:
    events: object = payload
    if not isinstance(events, (list, tuple)):
        for key in ("events", "chunks"):
            candidate = _at(payload, key)
            if isinstance(candidate, (list, tuple)):
                events = candidate
                break
    if not isinstance(events, (list, tuple)):
        usage, state = _locate(payload)
        return usage, state, _surface(usage), None, False
    merged: dict[str, object] = {}
    surface = "mapping"
    complete = False
    final_usage = False
    sequence: int | None = None
    if len(events) > _LIMIT:
        warnings.append("stream_snapshot_limit")
    for event in events[:_LIMIT]:
        finalized = complete or final_usage
        if event == "[DONE]":
            complete = True
            continue
        if _at(event, "response.body") is not _MISSING or _at(event, "result") is not _MISSING:
            warnings.append("multiple_request_envelopes_require_individual_normalization")
            continue
        current = _at(event, "sequence_number")
        if type(current) is int:
            if sequence is not None and current <= sequence:
                warnings.append("out_of_order_or_duplicate_stream_sequence")
            sequence = current
        if _terminal(event) == "completed":
            complete = True
        usage, state = _locate(event)
        if state != "present":
            continue
        if _surface(usage) == "sdk_fields_set":
            surface = "sdk_fields_set"
        budget = [512]
        safe = _safe_tree(usage, vetted=True, preserve_invalid=True, budget=budget)
        if budget[0] <= 0:
            warnings.append("usage_snapshot_truncated")
        if isinstance(safe, dict):
            _merge(merged, safe, warnings, finalized=finalized)
        if _at(event, "object") == "chat.completion.chunk" and _at(event, "choices") == []:
            final_usage = bool(safe)
        if _at(event, "type") in ("response.completed", "response.incomplete", "response.failed"):
            final_usage = bool(safe)
    if not complete and not final_usage:
        warnings.append("incomplete_usage_stream")
    if len(events) > _LIMIT:
        complete = final_usage = False
    return merged, "present" if merged else "absent", surface, complete, final_usage


def _ttl(usage: object, spec: _Spec, surface: str, warnings: list[str]) -> dict[str, _Count]:
    result: dict[str, _Count] = {}
    for label, field in spec.ttl_fields:
        path = f"{spec.ttl_parent}.{field}"
        count = _read(usage, (path,), spec.native, surface, warnings, "write_ttl")
        if count.state != "absent":
            result[label] = count
    details = _at(usage, "cacheDetails")
    if spec is _SPECS["bedrock_converse"] and isinstance(details, (list, tuple)):
        for item in details[:64]:
            label_value = _at(item, "ttl")
            if not isinstance(label_value, str) or label_value not in ("5m", "1h"):
                warnings.append("unsupported_write_ttl")
                continue
            count = _read(item, ("inputTokens",), True, surface, warnings, "write_ttl")
            if label_value in result:
                warnings.append("duplicate_write_ttl")
                continue
            result[label_value] = count
    return result


def _empty(provider: str, usage_format: str, provenance: str) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "provider": provider,
        "usage_format": usage_format,
        "provenance": provenance,
        **dict.fromkeys(_FIELDS),
        "states": dict.fromkeys(_FIELDS, "absent"),
        "counter_provenance": {
            field: {"source_path": None, "native_presence": "absent", "basis": "unknown"}
            for field in _FIELDS
        },
        "warnings": [],
        "raw_usage": {},
        "unknown_fields": [],
        "unknown_field_count": 0,
        "usage_state": "absent",
        "observation_surface": "unknown",
        "terminal": "unknown",
        "usage_complete": False,
        "stream_complete": None,
        "writes_by_ttl": {},
        "write_ttl_states": {},
        "write_ttl_complete": None,
        "unattributed_cache_write_tokens": None,
    }


def normalize_usage(
    payload: object,
    provider: str = "unknown",
    usage_format: str = "auto",
    provenance: str = "unknown",
) -> dict[str, Any]:
    """Normalize one request/attempt; unavailable counters remain None.

    Choose an explicit format at the observation boundary. ``auto`` only uses
    distinctive schema fields and never guesses the meaning of ``input_tokens``.
    A sequence is cumulative stream snapshots, not independent requests; batch
    result lines must be normalized individually. SDK fields-set is instance
    presence evidence, never proof of original wire presence after reconstruction.
    """
    result = _empty(provider, usage_format, provenance)
    try:
        _normalize(payload, provider, usage_format, result)
    except Exception:
        # Telemetry must not interrupt inference or disclose exception messages.
        result = _empty(provider, usage_format, provenance)
        result["warnings"] = ["malformed_usage_payload"]
        result["usage_state"] = "invalid"
    return result


def _normalize(payload: object, provider: str, usage_format: str, result: dict[str, Any]) -> None:
    warnings: list[str] = result["warnings"]
    usage, state, surface, complete, final_usage = _collect(payload, warnings)
    if usage_format == "auto":
        usage_format = _infer(payload, usage)
    result.update(
        usage_format=usage_format,
        usage_state=state,
        observation_surface=surface,
        terminal=_terminal(payload),
        stream_complete=complete,
    )
    spec = _SPECS.get(usage_format)
    if usage_format in _CUSTOM:
        budget = [512]
        safe = _safe_tree(usage, budget=budget)
        if budget[0] <= 0:
            warnings.append("custom_usage_input_truncated")
        try:
            usage = _CUSTOM[usage_format](safe if isinstance(safe, dict) else {})
        except Exception:
            warnings.append("mapper_failed")
            return
        spec = _SPECS["normalized"]
        result["observation_surface"] = "custom_normalized"
    budget = [512]
    raw = _safe_tree(usage, vetted=True, budget=budget)
    if budget[0] <= 0:
        warnings.append("raw_usage_truncated")
    result["raw_usage"] = raw if isinstance(raw, dict) else {}
    node = _mapping(usage)
    if node is not None:
        # Unknown keys can themselves contain prompt text; retain only the count.
        result["unknown_field_count"] = sum(
            1
            for key in islice(node, 128)
            if key not in _RAW_KEYS and key not in _BLOCKED and key not in _ENVELOPE_KEYS
        )
    if spec is None:
        warnings.append("unsupported_usage_format")
        return
    counts = {
        field: _read(usage, spec.fields.get(field, ()), spec.native, surface, warnings, field)
        for field in _FIELDS
    }
    ttl = _ttl(usage, spec, surface, warnings)
    result["writes_by_ttl"] = {label: count.value for label, count in ttl.items()}
    result["write_ttl_states"] = {label: count.state for label, count in ttl.items()}
    write = counts["cache_write_tokens"].value
    if ttl:
        known = [count.value for count in ttl.values() if count.value is not None]
        total = sum(known)
        result["write_ttl_complete"] = (
            write is not None
            and len(known) == len(ttl)
            and total == write
            and (not spec.ttl_fields or len(ttl) == len(spec.ttl_fields))
            and "unsupported_write_ttl" not in warnings
            and "duplicate_write_ttl" not in warnings
        )
        if write is not None and total <= write:
            result["unattributed_cache_write_tokens"] = write - total
        if write is not None and total > write:
            warnings.append("inconsistent_write_ttl_total")
    ordinary = counts["ordinary_input_tokens"].value
    read = counts["cache_read_tokens"].value
    inclusive = counts["input_tokens"].value
    if spec.basis == "disjoint":
        if ordinary is not None and read is not None and write is not None:
            counts["input_tokens"] = _derived(ordinary + read + write)
    elif inclusive is not None and read is not None:
        if read > inclusive or (write is not None and read + write > inclusive):
            warnings.append("inconsistent_input_buckets")
            if ordinary is None:
                counts["ordinary_input_tokens"] = _Count(state="invalid", presence="derived")
        elif write is not None and ordinary is not None and ordinary + read + write != inclusive:
            warnings.append("inconsistent_input_buckets")
        elif write is not None and counts["ordinary_input_tokens"].state == "absent":
            counts["ordinary_input_tokens"] = _derived(inclusive - read - write)
    if usage_format == "deepseek_chat" and (
        inclusive is not None
        and read is not None
        and ordinary is not None
        and inclusive != ordinary + read
    ):
        warnings.append("inconsistent_input_buckets")
    if usage_format == "gemini_generate_content":
        parts = [
            counts[field].value
            for field in (
                "input_tokens",
                "output_tokens",
                "reasoning_output_tokens",
                "tool_input_tokens",
            )
        ]
        provider_total = counts["provider_total_tokens"].value
        if (
            provider_total is not None
            and all(part is not None for part in parts)
            and sum(part for part in parts if part is not None) != provider_total
        ):
            warnings.append("inconsistent_provider_total")
    for field, count in counts.items():
        result[field] = count.value
        result["states"][field] = count.state
        result["counter_provenance"][field] = {
            "source_path": count.path,
            "native_presence": count.presence,
            "basis": spec.basis if field.endswith("input_tokens") else usage_format,
        }
    complete_counts = all(counts[field].value is not None for field in _FIELDS[:5])
    anomalous = any(
        warning.startswith(
            ("invalid_counter", "inconsistent_", "decreasing_", "conflicting_", "out_of_order_")
        )
        for warning in warnings
    )
    result["usage_complete"] = (
        complete_counts and not anomalous and (complete is None or complete or final_usage)
    )
    result["warnings"] = list(dict.fromkeys(warnings))
