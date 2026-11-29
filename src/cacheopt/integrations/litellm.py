"""Optional real LiteLLM CustomLogger; importing the core never imports LiteLLM.

Register the returned instance in the application's existing ``litellm.callbacks``.
Only final request success/failure hooks are collected. Deployment hooks are
deliberately inherited no-ops: request totals must not be charged again as
deployment attempts. Batch-line observation and excluded traffic are unsupported.
"""
from __future__ import annotations

import hmac
import math
import os
import threading
import uuid
from collections import OrderedDict
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from litellm.integrations.custom_logger import CustomLogger

from cacheopt.observer import Observer
from cacheopt.usage import normalize_usage

_IDENTITY_LIMIT = 4096
_DEDUP_LIMIT = 4096


def _get(value: object, name: str, default: object = None) -> object:
    return value.get(name, default) if isinstance(value, Mapping) else default


def _duration(start: object, end: object) -> float | None:
    try:
        if isinstance(start, datetime) and isinstance(end, datetime):
            seconds = (end - start).total_seconds()
        elif type(start) in (int, float) and type(end) in (int, float):
            seconds = float(end) - float(start)  # type: ignore[arg-type]
        else:
            return None
    except (TypeError, ValueError, OverflowError):
        return None
    return seconds if math.isfinite(seconds) and seconds >= 0 else None


def _format(call_type: object) -> tuple[str, str]:
    if type(call_type) is not str or len(call_type) > 64:
        return "litellm_chat", "chat"
    if call_type in {"responses", "aresponses"}:
        return "litellm_responses", "responses"
    if call_type in {"anthropic_messages", "aanthropic_messages"}:
        return "litellm_messages", "messages"
    # Final completion ModelResponse usage is normalized across providers.
    return "litellm_chat", "chat"


class LiteLLMCallback(CustomLogger):  # type: ignore[misc, unused-ignore]
    """Bounded, fail-open final-request observer for the supported callback API.

    Duplicate sync/async deliveries are suppressed for the latest 4096 identified
    calls. Without LiteLLM's call ID each delivery remains independent rather than
    guessing that two real calls with equal usage are the same request.
    """

    def __init__(self, observer: Observer) -> None:
        super().__init__(turn_off_message_logging=True)
        # LiteLLM deduplicates logger instances by public scalar configuration.
        self.cacheopt_instance_id = uuid.uuid4().hex
        self._observer = observer
        self._lock = threading.Lock()
        self._dedup_key = os.urandom(32)
        self._seen: OrderedDict[bytes, None] = OrderedDict()
        self._health = {"callback_errors": 0, "duplicates": 0, "unidentified": 0,
                        "stream_chunks_ignored": 0, "excluded": 0}

    def stats(self) -> dict[str, int]:
        with self._lock:
            return {**self._health, "dedup_entries": len(self._seen)}

    def _observe(self, kwargs: object, response: object, start: object, end: object,
                 status: str) -> None:
        try:
            params = _get(kwargs, "litellm_params", {})
            call_type = _get(kwargs, "call_type")
            if (_get(kwargs, "no-log") is True or _get(params, "no-log") is True
                    or type(call_type) is str and len(call_type) <= 64
                    and "batch" in call_type.lower()):
                with self._lock:
                    self._health["excluded"] += 1
                return
            request_id = _get(kwargs, "litellm_call_id", _get(params, "litellm_call_id"))
            encoded: bytes | None = None
            if type(request_id) is str and len(request_id) <= _IDENTITY_LIMIT:
                try:
                    encoded = request_id.encode("utf-8")
                except UnicodeEncodeError:
                    pass
            if encoded is not None and len(encoded) <= _IDENTITY_LIMIT:
                identity = hmac.digest(self._dedup_key, encoded, "sha256")
                with self._lock:
                    if identity in self._seen:
                        self._health["duplicates"] += 1
                        return
                    self._seen[identity] = None
                    if len(self._seen) > _DEDUP_LIMIT:
                        self._seen.popitem(last=False)
            else:
                with self._lock:
                    self._health["unidentified"] += 1
            provider = _get(kwargs, "custom_llm_provider", _get(params, "custom_llm_provider"))
            provider = provider if type(provider) is str else "unknown"
            usage_format, endpoint = _format(call_type)
            # Streaming success hooks receive the assembled final response. Chunks
            # never enter this path and are never summed as independent calls.
            usage = normalize_usage(response, provider=provider,
                                    usage_format=usage_format, provenance="normalized")
            if status != "success":
                usage["usage_complete"] = False
                usage["stream_complete"] = False if _get(kwargs, "stream") is True else None
                usage["terminal"] = "failed"
            event = {
                "provider": provider, "model": _get(kwargs, "model"),
                "request_id": request_id, "logical_request_id": request_id,
                "capture_surface": "callback", "observation_level": "request",
                "origin": "normalized", "status": status, "endpoint": endpoint,
                "duration_seconds": _duration(start, end), "usage": usage,
                "usage_complete": usage["usage_complete"],
                "stream": _get(kwargs, "stream") is True,
                "stream_complete": status == "success" if _get(kwargs, "stream") is True else None,
            }
            if isinstance(start, datetime) and start.tzinfo is not None:
                event["started_at"] = start.isoformat()
            self._observer.capture(event)
        except Exception:
            # Never format exception text or kwargs, even for callback diagnostics.
            with self._lock:
                self._health["callback_errors"] += 1

    def log_success_event(self, kwargs: Any, response_obj: Any, start_time: Any,
                          end_time: Any) -> None:
        self._observe(kwargs, response_obj, start_time, end_time, "success")

    def log_failure_event(self, kwargs: Any, response_obj: Any, start_time: Any,
                          end_time: Any) -> None:
        self._observe(kwargs, response_obj, start_time, end_time, "failure")

    def log_stream_event(self, kwargs: Any, response_obj: Any, start_time: Any,
                         end_time: Any) -> None:
        with self._lock:
            self._health["stream_chunks_ignored"] += 1

    async def async_log_success_event(self, kwargs: Any, response_obj: Any, start_time: Any,
                                     end_time: Any) -> None:
        self._observe(kwargs, response_obj, start_time, end_time, "success")

    async def async_log_failure_event(self, kwargs: Any, response_obj: Any, start_time: Any,
                                     end_time: Any) -> None:
        self._observe(kwargs, response_obj, start_time, end_time, "failure")

    async def async_log_stream_event(self, kwargs: Any, response_obj: Any, start_time: Any,
                                    end_time: Any) -> None:
        self.log_stream_event(kwargs, response_obj, start_time, end_time)


def create_callback(observer: Observer) -> LiteLLMCallback:
    """Create a logger without mutating global callbacks or provider settings."""
    return LiteLLMCallback(observer)
