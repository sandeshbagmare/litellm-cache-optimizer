"""Bounded, content-free local telemetry; capture never raises into inference.

Create an observer in each process, and close it before process shutdown. Forked
children must initialize their own observer rather than use an inherited worker.
SQLite and keyed pseudonyms do not establish filesystem confidentiality.
"""
from __future__ import annotations

import json
import math
import os
import queue
import sqlite3
import threading
import time
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Any

from cacheopt.common import fingerprint, utc_now

_PROVIDERS = frozenset({
    "unknown", "openai", "anthropic", "google", "gemini", "vertex_ai", "bedrock", "azure",
    "deepseek", "xai", "mistral", "fireworks", "together", "groq", "zai", "dashscope",
    "qwen", "minimax", "moonshot", "litellm", "mock",
})
_ENUMS: dict[str, frozenset[str]] = {
    "status": frozenset({"success", "failure", "partial", "cancelled", "unknown"}),
    "capture_surface": frozenset({"callback", "gateway", "import", "synthetic", "unknown"}),
    "observation_level": frozenset({"request", "attempt", "batch_line", "unknown"}),
    "usage_format": frozenset({"auto", "native", "normalized", "litellm", "unknown"}),
    "origin": frozenset({"live", "recorded", "simulation", "synthetic", "native", "normalized",
                         "unknown"}),
    "endpoint": frozenset({"chat", "responses", "messages", "generate_content", "converse",
                           "embeddings", "unknown"}),
}
_COUNTERS = (
    "input_tokens", "ordinary_input_tokens", "cache_read_tokens", "cache_write_tokens",
    "output_tokens", "total_tokens", "cache_write_5m_tokens", "cache_write_1h_tokens",
    "reasoning_output_tokens", "tool_input_tokens", "provider_total_tokens",
    "unattributed_cache_write_tokens",
)
_USAGE_STATES = frozenset({
    "known", "partial", "unknown", "unavailable", "invalid", "missing", "observed", "normalized",
    "native", "conflict", "unsupported", "complete", "incomplete", "mapped", "unmapped",
    "derived", "absent", "null", "present",
})
_PROVENANCE = frozenset({
    "unknown", "native", "normalized", "litellm", "provider", "provider_native", "sdk",
    "gateway", "callback", "synthetic", "fixture", "imported", "reported", "live_capture",
    "recorded_capture", "synthetic_test", "simulation", "normalized_only",
})
_FORMATS = frozenset({
    "auto", "native", "unknown", "normalized", "litellm", "litellm_chat", "openai_chat",
    "openai_responses", "litellm_responses", "litellm_messages", "anthropic_messages",
    "bedrock_converse", "gemini_generate_content",
    "gemini_interactions", "deepseek_chat",
})
_PRESENCE = frozenset({"mapping", "sdk_fields_set", "unknown", "derived", "absent", "null",
                       "invalid"})
_SURFACES = frozenset({"mapping", "sdk_fields_set", "unknown", "custom_normalized"})
_TERMINAL = frozenset({"completed", "incomplete", "failed", "cancelled", "canceled", "expired",
                       "errored", "queued", "in_progress", "unknown"})
_RAW_KEYS = frozenset({
    *_COUNTERS, "prompt_tokens", "completion_tokens", "inputTokens", "outputTokens",
    "totalTokens", "cacheReadInputTokens", "cacheWriteInputTokens", "cacheReadInputTokenCount",
    "cacheWriteInputTokenCount", "cache_read_input_tokens", "cache_creation_input_tokens",
    "prompt_tokens_details", "input_tokens_details", "completion_tokens_details",
    "output_tokens_details", "cached_tokens", "cache_write_tokens_details", "ttl_30m_tokens",
    "ttl_12h_tokens", "cache_creation", "cache_creation_tokens", "cache_creation_token_details",
    "ephemeral_5m_input_tokens", "ephemeral_1h_input_tokens", "cacheDetails", "ttl",
    "promptTokenCount", "prompt_token_count", "cachedContentTokenCount", "cached_content_token_count",
    "candidatesTokenCount", "candidates_token_count", "thoughtsTokenCount", "thoughts_token_count",
    "toolUsePromptTokenCount", "tool_use_prompt_token_count", "totalTokenCount", "total_token_count",
    "total_cached_tokens", "prompt_cache_hit_tokens", "prompt_cache_miss_tokens", "reasoning_tokens",
})
_MAX_COUNTER = (1 << 53) - 1
_MAX_ID_BYTES = 4096
_MAX_PREFIX_BYTES = 1024 * 1024


def _enum(value: object, allowed: frozenset[str], default: str = "unknown") -> str:
    return value if type(value) is str and len(value) <= 64 and value in allowed else default


def _number(value: object, *, integer: bool = True) -> int | float | None:
    if integer:
        return value if type(value) is int and 0 <= value <= _MAX_COUNTER else None
    if type(value) not in (int, float) or not isinstance(value, (int, float)):
        return None
    if value < 0 or value > _MAX_COUNTER:
        return None
    if not math.isfinite(value):
        return None
    return value


def _raw_usage(value: object, budget: list[int], depth: int = 0) -> dict[str, Any]:
    if type(value) is not dict or depth > 4 or budget[0] <= 0:
        return {}
    safe: dict[str, Any] = {}
    for name in _RAW_KEYS:
        if budget[0] <= 0:
            break
        if name not in value:
            continue
        budget[0] -= 1
        child = value.get(name)
        if type(child) is dict:
            safe[name] = _raw_usage(child, budget, depth + 1)
        elif type(child) is list and name == "cacheDetails":
            safe[name] = [_raw_usage(item, budget, depth + 1) for item in child[:16]]
        elif type(child) is str and name == "ttl" and child in {"5m", "1h"}:
            safe[name] = child
        elif name in value and (child is None or _number(child) is not None):
            safe[name] = child
    return safe


def _source_path(value: object) -> str | None:
    if type(value) is not str or len(value) > 192:
        return None
    parts = value.split(".")
    return value if len(parts) <= 6 and all(part in _RAW_KEYS for part in parts) else None


def _timestamp(value: object) -> str | None:
    if type(value) is not str or len(value) > 64:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.isoformat() if parsed.tzinfo is not None else None
    except (ValueError, OverflowError):
        return None


def _persist(connection: sqlite3.Connection, record: str) -> None:
    connection.execute("INSERT INTO observations(record) VALUES (?)", (record,))
    connection.commit()


class Observer:
    """Persist only allowlisted counters and enums, with bounded asynchronous IO.

    Caller-supplied identifiers and model labels are keyed pseudonyms. Only an
    explicitly supplied ``prefix: bytes`` is fingerprinted; messages are never
    inspected to guess its boundary. ``prefix_scope`` defaults to ``local`` to
    match regression snapshots. ``usage`` is the normalized usage envelope.
    """

    def __init__(self, path: Path, key: bytes, queue_size: int = 1024) -> None:
        if type(key) is not bytes or not key:
            raise ValueError("Observer requires a nonempty workspace fingerprint key.")
        if type(queue_size) is not int or queue_size < 1:
            raise ValueError("Observer queue_size must be a positive integer.")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._key = key
        self._pid = os.getpid()
        self._queue: queue.Queue[str] = queue.Queue(maxsize=queue_size)
        self._condition = threading.Condition()
        self._stop = threading.Event()
        self._closed = False
        self._health = dict.fromkeys((
            "observed", "captured", "recorded", "dropped", "parse_errors", "write_errors",
            "unknown_usage", "excluded", "pending", "capture_ns_total", "capture_ns_max",
        ), 0)
        with closing(sqlite3.connect(self.path, timeout=0.1)) as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS observations "
                "(id INTEGER PRIMARY KEY AUTOINCREMENT, record TEXT NOT NULL)"
            )
            connection.commit()
        self._worker = threading.Thread(target=self._run, name="cacheopt-observer", daemon=True)
        self._worker.start()

    def _identity(self, value: object, scope: str) -> str | None:
        if type(value) is not str or len(value) > _MAX_ID_BYTES:
            return None
        try:
            encoded = value.encode("utf-8")
        except UnicodeEncodeError:
            return None
        if len(encoded) > _MAX_ID_BYTES:
            return None
        return fingerprint(encoded, self._key, scope)

    def _sanitize(self, event: dict[str, Any]) -> tuple[dict[str, Any], int]:
        now = utc_now()
        record: dict[str, Any] = {"schema_version": 1, "timestamp": now, "captured_at": now}
        invalid = 0
        record["provider"] = _enum(event.get("provider"), _PROVIDERS)
        # Model names are untrusted free text. Preserve grouping without copying them.
        record["model"] = "unknown"
        for name in ("model", "request_id", "logical_request_id", "attempt_id", "flow_id",
                     "deployment", "route"):
            identity = self._identity(event.get(name), "observer:" + name)
            if identity is not None:
                record["model_fingerprint" if name == "model" else name] = identity
        for name, values in _ENUMS.items():
            record[name] = _enum(event.get(name), values)
        for name in ("started_at", "created_at", "timestamp"):
            stamp = _timestamp(event.get(name))
            if stamp is not None:
                record[name] = stamp
        for name in ("duration_seconds", "latency_ms", "duration_ms", "first_byte_ms",
                     "first_byte_seconds", "first_content_seconds", "overhead_ms",
                     "cost", "estimated_cost"):
            value = event.get(name)
            record[name] = _number(value, integer=False)
            invalid += int(value is not None and record[name] is None)
        for name in ("stream", "response_cache_hit", "complete", "usage_complete", "stream_complete"):
            value = event.get(name)
            if type(value) is bool:
                record[name] = value
        status_code = _number(event.get("status_code"))
        if status_code is not None and 100 <= status_code <= 599:
            record["status_code"] = status_code
        http_status = _number(event.get("http_status"))
        if http_status is not None and 100 <= http_status <= 599:
            record["http_status"] = http_status
        prefix = event.get("prefix")
        if type(prefix) is bytes:
            scope = event.get("prefix_scope", "local")
            if (len(prefix) <= _MAX_PREFIX_BYTES and type(scope) is str
                    and 0 < len(scope) <= 256 and "\0" not in scope):
                try:
                    record["prefix_fingerprint"] = fingerprint(prefix, self._key, scope)
                except UnicodeEncodeError:
                    invalid += 1
            else:
                invalid += 1
        elif prefix is not None:
            invalid += 1
        usage = event.get("usage")
        clean: dict[str, Any] = {}
        source = usage if type(usage) is dict else {}
        for name in _COUNTERS:
            value = source.get(name)
            clean[name] = _number(value)
            invalid += int(value is not None and clean[name] is None)
        clean["status"] = _enum(source.get("status"), _USAGE_STATES)
        clean["provenance"] = _enum(source.get("provenance"), _PROVENANCE)
        clean["usage_format"] = _enum(source.get("usage_format"), _FORMATS)
        clean["usage_state"] = _enum(source.get("usage_state"), _USAGE_STATES)
        clean["observation_surface"] = _enum(source.get("observation_surface"), _SURFACES)
        clean["terminal"] = _enum(source.get("terminal"), _TERMINAL)
        states = source.get("states")
        states = states if type(states) is dict else {}
        provenance = source.get("counter_provenance")
        provenance = provenance if type(provenance) is dict else {}
        clean["states"] = {}
        clean["counter_provenance"] = {}
        for name in _COUNTERS:
            clean["states"][name] = (
                "invalid" if source.get(name) is not None and clean[name] is None
                else _enum(states.get(name), _USAGE_STATES)
            )
            detail = provenance.get(name)
            detail = detail if type(detail) is dict else {}
            clean["counter_provenance"][name] = {
                "source_path": _source_path(detail.get("source_path")),
                "native_presence": _enum(detail.get("native_presence"), _PRESENCE),
                "basis": _enum(detail.get("basis"), _FORMATS | {"inclusive", "disjoint", "format"}),
            }
        raw_budget = [128]
        clean["raw_usage"] = _raw_usage(source.get("raw_usage"), raw_budget)
        unknown = source.get("unknown_fields")
        unknown_count = _number(source.get("unknown_field_count"))
        clean["unknown_field_count"] = (
            min(unknown_count, 128) if unknown_count is not None
            else min(len(unknown), 128) if type(unknown) is list else 0
        )
        clean["writes_by_ttl"] = {}
        clean["write_ttl_states"] = {}
        ttl_counts = source.get("writes_by_ttl")
        ttl_states = source.get("write_ttl_states")
        if type(ttl_counts) is dict:
            for ttl in ("5m", "1h", "30m", "12h"):
                if ttl in ttl_counts:
                    clean["writes_by_ttl"][ttl] = _number(ttl_counts[ttl])
                    clean["write_ttl_states"][ttl] = _enum(
                        ttl_states.get(ttl) if type(ttl_states) is dict else None, _USAGE_STATES
                    )
        for name in ("usage_complete", "stream_complete", "write_ttl_complete"):
            value = source.get(name)
            clean[name] = value if type(value) is bool else None
        clean["raw_usage_truncated"] = source.get("raw_usage_truncated") is True or raw_budget[0] <= 0
        clean["usage_snapshot_truncated"] = source.get("usage_snapshot_truncated") is True
        warnings = source.get("warnings")
        clean["warning_count"] = min(len(warnings), 128) if type(warnings) is list else 0
        for name in ("cache_read_state", "cache_write_state", "input_state", "output_state"):
            if name in source:
                clean[name] = _enum(source[name], _USAGE_STATES)
        record["usage"] = clean
        return record, invalid

    def capture(self, event: dict[str, Any]) -> None:
        """Validate a fixed-size envelope and enqueue without waiting for storage."""
        # Inherited locks may be held forever after fork; never touch them here.
        if os.getpid() != self._pid:
            return
        started = time.perf_counter_ns()
        try:
            with self._condition:
                self._health["observed"] += 1
                if self._closed:
                    self._health["dropped"] += 1
                    return
            if type(event) is not dict:
                raise ValueError("Invalid observation envelope.")
            call_type = event.get("call_type")
            excluded = event.get("no-log") is True or event.get("no_log") is True
            excluded |= type(call_type) is str and len(call_type) <= 64 and "batch" in call_type.lower()
            if excluded:
                with self._condition:
                    self._health["excluded"] += 1
                return
            record, invalid = self._sanitize(event)
            encoded = json.dumps(record, separators=(",", ":"), allow_nan=False)
            with self._condition:
                self._health["parse_errors"] += int(invalid > 0)
                self._health["unknown_usage"] += int(
                    record["usage"]["cache_read_tokens"] is None
                )
                if self._closed:
                    self._health["dropped"] += 1
                    return
                try:
                    self._queue.put_nowait(encoded)
                except queue.Full:
                    self._health["dropped"] += 1
                else:
                    self._health["captured"] += 1
                    self._health["pending"] += 1
        except Exception:
            with self._condition:
                self._health["parse_errors"] += 1
                self._health["dropped"] += 1
        finally:
            elapsed = time.perf_counter_ns() - started
            with self._condition:
                self._health["capture_ns_total"] += elapsed
                self._health["capture_ns_max"] = max(self._health["capture_ns_max"], elapsed)

    def _run(self) -> None:
        connection: sqlite3.Connection | None = None
        while not self._stop.is_set() or not self._queue.empty():
            try:
                record = self._queue.get(timeout=0.05)
            except queue.Empty:
                continue
            failed = False
            try:
                if connection is None:
                    connection = sqlite3.connect(self.path, timeout=0.1)
                _persist(connection, record)
            except Exception:
                failed = True
                if connection is not None:
                    try:
                        connection.close()
                    except sqlite3.Error:
                        pass
                    connection = None
            finally:
                with self._condition:
                    self._health["pending"] -= 1
                    self._health["recorded"] += int(not failed)
                    self._health["write_errors"] += int(failed)
                    self._health["dropped"] += int(failed)
                    self._condition.notify_all()
                self._queue.task_done()
        if connection is not None:
            connection.close()

    def flush(self, timeout: float = 5.0) -> bool:
        """Wait at most timeout seconds; false exposes pending or failed writes."""
        if os.getpid() != self._pid:
            return False
        if not math.isfinite(timeout) or timeout < 0:
            raise ValueError("Flush timeout must be finite and nonnegative.")
        deadline = time.monotonic() + timeout
        with self._condition:
            while self._health["pending"]:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                self._condition.wait(remaining)
            return self._health["write_errors"] == 0

    def events(self) -> list[dict[str, Any]]:
        """Read recorded events; unrecorded observations remain visible in stats."""
        self.flush()
        with closing(sqlite3.connect(self.path, timeout=0.1)) as connection:
            rows = connection.execute("SELECT record FROM observations ORDER BY id").fetchall()
        return [json.loads(row[0]) for row in rows]

    def stats(self) -> dict[str, int]:
        """Fixed-size in-memory health and cumulative capture timing counters."""
        if os.getpid() != self._pid:
            return {"forked": 1, "closed": 1}
        with self._condition:
            return {**self._health, "queue_size": self._queue.qsize(),
                    "queue_capacity": self._queue.maxsize, "closed": int(self._closed)}

    def close(self) -> None:
        """Best-effort bounded drain. A closed observer drops subsequent events."""
        if os.getpid() != self._pid:
            return
        with self._condition:
            if self._closed:
                return
            self._closed = True
        self._stop.set()
        self.flush(5.0)
        self._worker.join(timeout=0.2)
