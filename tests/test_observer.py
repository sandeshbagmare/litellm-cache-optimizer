"""Content-free, fail-open observation behavior and optional real integration."""
from __future__ import annotations

import asyncio
import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from cacheopt.common import fingerprint
from cacheopt.observer import Observer


def test_observer_persists_vetted_counts_without_content(tmp_path: Path) -> None:
    path = tmp_path / "observations.db"
    observer = Observer(path, b"workspace-key")
    observer.capture({
        "provider": "openai", "model": "SECRET_MODEL_CANARY",
        "status": "success", "request_id": "SECRET_REQUEST_CANARY",
        "messages": [{"content": "PROMPT_CANARY"}],
        "authorization": "Bearer SECRET_TOKEN_CANARY",
        "error": RuntimeError("SECRET_ERROR_CANARY"),
        "api_base": "https://SECRET_URL_CANARY.invalid",
        "usage": {"input_tokens": 100, "cache_read_tokens": 70, "output_tokens": 9,
                  "status": "partial", "provenance": "unknown",
                  "raw_numeric": {"SECRET_KEY_CANARY": 42},
                  "unknown": {"SECRET_NESTED_CANARY": "PROMPT_CANARY"}},
    })
    assert observer.flush(2)
    events = observer.events()
    observer.close()
    assert len(events) == 1
    event = events[0]
    assert event["provider"] == "openai"
    assert event["usage"]["input_tokens"] == 100
    assert event["usage"]["cache_read_tokens"] == 70
    assert event["usage"]["output_tokens"] == 9
    assert event["usage"]["provenance"] == "unknown"
    assert event["request_id"] != "SECRET_REQUEST_CANARY"
    serialized = json.dumps(events)
    assert "CANARY" not in serialized
    assert b"CANARY" not in path.read_bytes()


def test_declared_prefix_uses_shared_fingerprint_and_never_persists_bytes(tmp_path: Path) -> None:
    observer = Observer(tmp_path / "events.db", b"key")
    observer.capture({"prefix": b"PROMPT_CANARY", "prefix_scope": "tenant-a"})
    observer.capture({"prefix": b"PROMPT_CANARY", "prefix_scope": "tenant-b"})
    observer.capture({"messages": [{"content": "PROMPT_CANARY"}]})
    assert observer.flush(2)
    events = observer.events()
    observer.close()
    assert events[0]["prefix_fingerprint"] == fingerprint(b"PROMPT_CANARY", b"key", "tenant-a")
    assert events[1]["prefix_fingerprint"] != events[0]["prefix_fingerprint"]
    assert "prefix_fingerprint" not in events[2]
    assert "PROMPT_CANARY" not in json.dumps(events)


def test_missing_and_invalid_usage_remain_unknown_without_fabricated_zero(tmp_path: Path) -> None:
    observer = Observer(tmp_path / "events.db", b"key")
    observer.capture({})
    observer.capture({"usage": {"input_tokens": 100, "cache_read_tokens": 0}})
    observer.capture({"usage": {"input_tokens": True, "cache_read_tokens": -1,
                                "output_tokens": float("inf")}})
    assert observer.flush(2)
    events = observer.events()
    assert events[0]["usage"]["cache_read_tokens"] is None
    assert events[1]["usage"]["cache_read_tokens"] == 0
    assert events[2]["usage"]["input_tokens"] is None
    assert events[2]["usage"]["cache_read_tokens"] is None
    assert events[2]["usage"]["output_tokens"] is None
    assert observer.stats()["parse_errors"] >= 1
    observer.close()


def test_malformed_counter_does_not_erase_other_valid_counts(tmp_path: Path) -> None:
    observer = Observer(tmp_path / "events.db", b"key")
    observer.capture({"usage": {"input_tokens": 10**1000, "output_tokens": 4,
                                "cache_read_tokens": 1.0}})
    assert observer.flush(2)
    event = observer.events()[0]
    observer.close()
    assert event["usage"]["input_tokens"] is None
    assert event["usage"]["cache_read_tokens"] is None
    assert event["usage"]["output_tokens"] == 4


def test_storage_handles_are_released_on_close(tmp_path: Path) -> None:
    path = tmp_path / "events.db"
    observer = Observer(path, b"key")
    observer.capture({})
    assert len(observer.events()) == 1
    observer.close()
    path.unlink()
    assert not path.exists()


def test_usage_states_and_native_provenance_survive_privacy_boundary(tmp_path: Path) -> None:
    from cacheopt.usage import normalize_usage

    observer = Observer(tmp_path / "events.db", b"key")
    usage = normalize_usage({"usage": {"prompt_tokens": 100, "completion_tokens": 5,
        "prompt_tokens_details": {"cached_tokens": 0}}}, usage_format="litellm_chat",
        provenance="normalized")
    usage["raw_usage"]["SECRET_CANARY"] = 7
    usage["counter_provenance"]["output_tokens"]["source_path"] = "SECRET_PATH_CANARY"
    observer.capture({"usage": usage, "origin": "live", "usage_complete": False,
                      "first_byte_ms": 2.5, "overhead_ms": 0.1, "http_status": 200})
    assert observer.flush(2)
    event = observer.events()[0]
    observer.close()
    assert event["origin"] == "live"
    assert event["usage_complete"] is False
    assert event["first_byte_ms"] == 2.5
    assert event["usage"]["states"]["cache_read_tokens"] == "normalized"
    assert event["usage"]["counter_provenance"]["cache_read_tokens"] == {
        "source_path": "prompt_tokens_details.cached_tokens", "native_presence": "unknown",
        "basis": "litellm_chat"}
    assert event["usage"]["counter_provenance"]["output_tokens"]["source_path"] is None
    assert "CANARY" not in json.dumps(event)


def test_capture_does_not_serialize_hostile_objects_and_is_fail_open(tmp_path: Path) -> None:
    class Hostile:
        def __repr__(self) -> str:
            raise AssertionError("raw repr must not execute")

        def model_dump(self) -> object:
            raise AssertionError("unknown serializer must not execute")

    observer = Observer(tmp_path / "events.db", b"key")
    observer.capture({"usage": Hostile(), "model": Hostile(), "error": Hostile()})
    assert observer.flush(2)
    assert observer.events()[0]["usage"]["cache_read_tokens"] is None
    observer.close()


def test_raw_usage_has_a_total_size_budget_even_for_recursive_aliases(tmp_path: Path) -> None:
    raw: dict[str, Any] = {}
    for name in ("input_tokens_details", "prompt_tokens_details", "completion_tokens_details",
                 "output_tokens_details", "cache_creation"):
        raw[name] = raw
    observer = Observer(tmp_path / "events.db", b"key")
    observer.capture({"usage": {"input_tokens": 100, "raw_usage": raw,
        "unknown_field_count": 3, "raw_usage_truncated": True,
        "usage_snapshot_truncated": True}})
    assert observer.flush(2)
    event = observer.events()[0]
    observer.close()
    assert len(json.dumps(event)) < 32768
    assert event["usage"]["input_tokens"] == 100
    assert event["usage"]["unknown_field_count"] == 3
    assert event["usage"]["raw_usage_truncated"] is True
    assert event["usage"]["usage_snapshot_truncated"] is True


def test_invalid_unicode_identifier_does_not_erase_valid_usage(tmp_path: Path) -> None:
    observer = Observer(tmp_path / "events.db", b"key")
    observer.capture({"request_id": "\ud800", "usage": {"output_tokens": 4}})
    assert observer.flush(2)
    events = observer.events()
    observer.close()
    assert events[0]["usage"]["output_tokens"] == 4


def test_invalid_prefix_scope_does_not_erase_valid_usage(tmp_path: Path) -> None:
    observer = Observer(tmp_path / "events.db", b"key")
    observer.capture({"prefix": b"declared", "prefix_scope": "\ud800",
                      "usage": {"input_tokens": 20, "cache_read_tokens": 5}})
    assert observer.flush(2)
    events = observer.events()
    observer.close()
    assert events[0]["usage"]["input_tokens"] == 20
    assert events[0]["usage"]["cache_read_tokens"] == 5
    assert "prefix_fingerprint" not in events[0]


def test_queue_overflow_is_bounded_visible_and_flush_has_a_deadline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import cacheopt.observer as module

    started = threading.Event()
    release = threading.Event()
    persist = module._persist

    def slow_persist(connection: sqlite3.Connection, record: str) -> None:
        started.set()
        assert release.wait(3)
        persist(connection, record)

    monkeypatch.setattr(module, "_persist", slow_persist)
    observer = Observer(tmp_path / "events.db", b"key", queue_size=1)
    try:
        observer.capture({})
        assert started.wait(1)
        observer.capture({})
        observer.capture({})
        before = time.monotonic()
        assert not observer.flush(0.02)
        assert time.monotonic() - before < 0.5
        stats = observer.stats()
        assert stats["pending"] == 2
        assert stats["dropped"] == 1
        assert stats["queue_size"] == 1
    finally:
        release.set()
        observer.close()
    assert len(observer.events()) == 2


def test_storage_failure_is_visible_and_never_escapes_capture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import cacheopt.observer as module

    def failed_persist(connection: sqlite3.Connection, record: str) -> None:
        raise sqlite3.OperationalError("SECRET_DISK_ERROR_CANARY")

    monkeypatch.setattr(module, "_persist", failed_persist)
    observer = Observer(tmp_path / "events.db", b"key")
    observer.capture({"status": "success"})
    assert not observer.flush(2)
    stats = observer.stats()
    observer.close()
    assert stats["write_errors"] == 1
    assert stats["dropped"] == 1
    assert stats["recorded"] == 0
    assert "CANARY" not in json.dumps(stats)


def test_no_log_and_batch_submission_are_excluded(tmp_path: Path) -> None:
    observer = Observer(tmp_path / "events.db", b"key")
    observer.capture({"no-log": True, "usage": {"input_tokens": 1}})
    observer.capture({"call_type": "create_batch", "usage": {"input_tokens": 2}})
    observer.capture({"call_type": "retrieve_batch", "usage": {"input_tokens": 3}})
    assert observer.flush(2)
    assert observer.events() == []
    assert observer.stats()["excluded"] == 3
    observer.close()


def test_close_is_idempotent_and_later_capture_counts_as_dropped(tmp_path: Path) -> None:
    observer = Observer(tmp_path / "events.db", b"key")
    observer.capture({})
    observer.close()
    observer.close()
    observer.capture({})
    assert len(observer.events()) == 1
    assert observer.stats()["dropped"] == 1


def test_constructor_rejects_unusable_configuration(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        Observer(tmp_path / "events.db", b"")
    with pytest.raises(ValueError):
        Observer(tmp_path / "events.db", b"key", queue_size=0)
    with pytest.raises(sqlite3.Error):
        Observer(tmp_path, b"key")


@pytest.mark.litellm
def test_real_custom_logger_hooks_count_final_usage_once(tmp_path: Path) -> None:
    pytest.importorskip("litellm", reason="real optional LiteLLM is not installed")
    from litellm.integrations.custom_logger import CustomLogger

    from cacheopt.integrations.litellm import create_callback

    observer = Observer(tmp_path / "events.db", b"key")
    callback = create_callback(observer)
    assert isinstance(callback, CustomLogger)
    kwargs: dict[str, Any] = {"litellm_call_id": "request-one", "model": "gpt-4o",
                              "custom_llm_provider": "openai", "stream": True}
    response = {"usage": {"prompt_tokens": 100, "completion_tokens": 5,
                          "prompt_tokens_details": {"cached_tokens": 80}}}
    callback.log_stream_event(kwargs, response, 1.0, 2.0)
    callback.log_success_event(kwargs, response, 1.0, 2.0)
    asyncio.run(callback.async_log_success_event(kwargs, response, 1.0, 2.0))
    assert observer.flush(2)
    events = observer.events()
    observer.close()
    assert len(events) == 1
    assert events[0]["usage"]["input_tokens"] == 100
    assert events[0]["usage"]["cache_read_tokens"] == 80
    assert events[0]["observation_level"] == "request"


@pytest.mark.litellm
@pytest.mark.parametrize("stream", [False, True])
@pytest.mark.parametrize("asynchronous", [False, True])
def test_actual_litellm_sdk_dispatches_final_request_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stream: bool, asynchronous: bool,
) -> None:
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    litellm = pytest.importorskip("litellm", reason="real optional LiteLLM is not installed")
    from cacheopt.integrations.litellm import create_callback

    delivered = threading.Event()

    class SignallingObserver(Observer):
        def capture(self, event: dict[str, Any]) -> None:
            super().capture(event)
            delivered.set()

    observer = SignallingObserver(tmp_path / "events.db", b"key")
    callback = create_callback(observer)
    for name in ("input_callback", "success_callback", "failure_callback",
                 "_async_success_callback", "_async_failure_callback", "_async_input_callback"):
        monkeypatch.setattr(litellm, name, list(getattr(litellm, name)))
    previous = list(litellm.callbacks)
    monkeypatch.setattr(litellm, "callbacks", [*previous, callback])
    monkeypatch.setattr(litellm, "suppress_debug_info", True)
    arguments = {"model": "openai/gpt-4o-mini",
                 "messages": [{"role": "user", "content": "PROMPT_CANARY"}],
                 "mock_response": "RESPONSE_CANARY", "stream": stream}
    try:
        if asynchronous:
            async def run() -> None:
                result = await litellm.acompletion(**arguments)
                if stream:
                    async for _ in result:
                        pass
                assert await asyncio.to_thread(delivered.wait, 5)
                from litellm.litellm_core_utils.logging_worker import GLOBAL_LOGGING_WORKER
                await asyncio.wait_for(GLOBAL_LOGGING_WORKER.flush(), timeout=5)

            asyncio.run(run())
        else:
            result = litellm.completion(**arguments)
            if stream:
                list(result)
        assert delivered.wait(5), "installed SDK did not dispatch final callback"
        assert observer.flush(2)
        events = observer.events()
        assert len(events) == 1
        assert events[0]["status"] == "success"
        assert events[0]["stream"] == stream
        assert events[0]["observation_level"] == "request"
        assert events[0]["usage"]["input_tokens"] is not None
        assert callback.stats()["callback_errors"] == 0
        assert "CANARY" not in json.dumps(events)
    finally:
        observer.close()


@pytest.mark.litellm
def test_callback_failure_is_sanitized_and_no_log_is_respected(tmp_path: Path) -> None:
    pytest.importorskip("litellm", reason="real optional LiteLLM is not installed")
    from cacheopt.integrations.litellm import create_callback

    observer = Observer(tmp_path / "events.db", b"key")
    callback = create_callback(observer)
    kwargs = {"litellm_call_id": "failure-one", "stream": True,
              "exception": RuntimeError("SECRET_ERROR_CANARY")}
    callback.log_failure_event(kwargs, {}, 1.0, 2.0)
    callback.log_success_event({"litellm_params": {"no-log": True}}, {}, 1.0, 2.0)
    callback.log_success_event({"call_type": "create_batch"}, {}, 1.0, 2.0)
    assert observer.flush(2)
    events = observer.events()
    observer.close()
    assert len(events) == 1
    assert events[0]["status"] == "failure"
    assert events[0]["stream_complete"] is False
    assert events[0]["usage"]["usage_complete"] is False
    assert events[0]["usage"]["cache_read_tokens"] is None
    assert callback.stats()["excluded"] == 2
    assert "CANARY" not in json.dumps(events)


@pytest.mark.litellm
def test_callback_invalid_optional_metadata_does_not_erase_usage(tmp_path: Path) -> None:
    pytest.importorskip("litellm", reason="real optional LiteLLM is not installed")
    from cacheopt.integrations.litellm import create_callback

    observer = Observer(tmp_path / "events.db", b"key")
    callback = create_callback(observer)
    response = {"usage": {"prompt_tokens": 20, "completion_tokens": 4,
                          "prompt_tokens_details": {"cached_tokens": 5}}}
    callback.log_success_event({"litellm_call_id": "\ud800"}, response, 1.0, 2.0)
    callback.log_success_event({"litellm_call_id": "request-two", "call_type": []},
                               response, 1.0, 10**1000)
    assert observer.flush(2)
    events = observer.events()
    observer.close()
    assert len(events) == 2
    assert [event["usage"]["cache_read_tokens"] for event in events] == [5, 5]
    assert events[1]["duration_seconds"] is None
    assert callback.stats()["unidentified"] == 1
    assert callback.stats()["callback_errors"] == 0


@pytest.mark.litellm
@pytest.mark.parametrize("asynchronous", [False, True])
def test_actual_litellm_failure_is_preserved_and_observed_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, asynchronous: bool,
) -> None:
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    litellm = pytest.importorskip("litellm", reason="real optional LiteLLM is not installed")
    from cacheopt.integrations.litellm import create_callback

    delivered = threading.Event()

    class SignallingObserver(Observer):
        def capture(self, event: dict[str, Any]) -> None:
            super().capture(event)
            delivered.set()

    observer = SignallingObserver(tmp_path / "events.db", b"key")
    callback = create_callback(observer)
    for name in ("callbacks", "input_callback", "success_callback", "failure_callback",
                 "_async_success_callback", "_async_failure_callback", "_async_input_callback"):
        monkeypatch.setattr(litellm, name, list(getattr(litellm, name)))
    litellm.callbacks.append(callback)
    monkeypatch.setattr(litellm, "suppress_debug_info", True)
    arguments = {"model": "openai/gpt-4o-mini", "num_retries": 0,
                 "messages": [{"role": "user", "content": "fixture"}],
                 "mock_response": "litellm.RateLimitError"}
    try:
        if asynchronous:
            async def run() -> None:
                with pytest.raises(litellm.RateLimitError):
                    await litellm.acompletion(**arguments)
                assert await asyncio.to_thread(delivered.wait, 5)
                from litellm.litellm_core_utils.logging_worker import GLOBAL_LOGGING_WORKER
                await asyncio.wait_for(GLOBAL_LOGGING_WORKER.flush(), timeout=5)

            asyncio.run(run())
        else:
            with pytest.raises(litellm.RateLimitError):
                litellm.completion(**arguments)
        assert delivered.wait(5)
        assert observer.flush(2)
        events = observer.events()
        assert len(events) == 1
        assert events[0]["status"] == "failure"
        assert events[0]["usage_complete"] is False
        assert events[0]["usage"]["cache_read_tokens"] is None
        assert callback.stats()["callback_errors"] == 0
    finally:
        observer.close()


@pytest.mark.litellm
def test_actual_litellm_result_survives_broken_observation_sink(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    litellm = pytest.importorskip("litellm", reason="real optional LiteLLM is not installed")
    import cacheopt.observer as module
    from cacheopt.integrations.litellm import create_callback

    def failed_persist(connection: sqlite3.Connection, record: str) -> None:
        raise sqlite3.OperationalError("SECRET_ERROR_CANARY")

    monkeypatch.setattr(module, "_persist", failed_persist)
    delivered = threading.Event()

    class SignallingObserver(Observer):
        def capture(self, event: dict[str, Any]) -> None:
            super().capture(event)
            delivered.set()

    observer = SignallingObserver(tmp_path / "events.db", b"key")
    callback = create_callback(observer)
    for name in ("callbacks", "input_callback", "success_callback", "failure_callback",
                 "_async_success_callback", "_async_failure_callback", "_async_input_callback"):
        monkeypatch.setattr(litellm, name, list(getattr(litellm, name)))
    litellm.callbacks.append(callback)
    try:
        result = litellm.completion(model="openai/gpt-4o-mini",
            messages=[{"role": "user", "content": "fixture"}], mock_response="fixture reply")
        assert result.choices[0].message.content == "fixture reply"
        assert delivered.wait(5)
        assert not observer.flush(2)
        assert observer.stats()["write_errors"] == 1
        assert observer.stats()["dropped"] == 1
    finally:
        observer.close()


@pytest.mark.litellm
def test_actual_litellm_no_log_excludes_collector_without_claiming_coverage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    litellm = pytest.importorskip("litellm", reason="real optional LiteLLM is not installed")
    from litellm.integrations.custom_logger import CustomLogger

    from cacheopt.integrations.litellm import create_callback

    drained = threading.Event()

    class _PROXY_DrainBarrier(CustomLogger):
        # Installed LiteLLM's accounting exemption supplies a positive drain
        # barrier; the production collector never enables this exemption.
        async def async_log_success_event(self, *args: Any, **kwargs: Any) -> None:
            drained.set()

        def log_success_event(self, *args: Any, **kwargs: Any) -> None:
            drained.set()

    observer = Observer(tmp_path / "events.db", b"key")
    callback = create_callback(observer)
    for name in ("callbacks", "input_callback", "success_callback", "failure_callback",
                 "_async_success_callback", "_async_failure_callback", "_async_input_callback"):
        monkeypatch.setattr(litellm, name, list(getattr(litellm, name)))
    litellm.callbacks.extend([callback, _PROXY_DrainBarrier()])
    try:
        async def run() -> None:
            result = await litellm.acompletion(model="openai/gpt-4o-mini",
                messages=[{"role": "user", "content": "fixture"}], mock_response="fixture reply",
                **{"no-log": True})
            assert result.choices[0].message.content == "fixture reply"
            assert await asyncio.to_thread(drained.wait, 5)
            from litellm.litellm_core_utils.logging_worker import GLOBAL_LOGGING_WORKER
            await asyncio.wait_for(GLOBAL_LOGGING_WORKER.flush(), timeout=5)

        asyncio.run(run())
        assert observer.events() == []
        assert observer.stats()["observed"] == 0
        assert callback.stats()["excluded"] == 0
    finally:
        observer.close()
