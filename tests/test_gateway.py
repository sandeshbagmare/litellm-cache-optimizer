"""Local transport tests use a deterministic upstream, never a provider."""
from __future__ import annotations

import http.client
import json
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
from typing import Any

import pytest

from cacheopt import gateway


class Collector:
    def __init__(self, fail: bool = False) -> None:
        self.records: list[dict[str, Any]] = []
        self.fail = fail
        self.completed = threading.Event()

    def capture(self, event: dict[str, Any]) -> None:
        self.records.append(event)
        self.completed.set()
        if self.fail:
            raise RuntimeError("SECRET_SINK_EXCEPTION")


@contextmanager
def running(server: HTTPServer) -> Iterator[str]:
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
        assert not thread.is_alive()


@pytest.fixture(autouse=True)
def tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CACHEOPT_PROXY_TOKEN", "SECRET_LOCAL_TOKEN")
    monkeypatch.setenv("CACHEOPT_UPSTREAM_TOKEN", "SECRET_UPSTREAM_TOKEN")


@pytest.fixture
def upstream() -> Iterator[tuple[HTTPServer, list[dict[str, Any]], dict[str, Any]]]:
    requests: list[dict[str, Any]] = []
    reply: dict[str, Any] = {"status": 200, "body": b'{"usage":{"prompt_tokens":10}}'}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            requests.append({"path": self.path, "headers": self.headers, "body": body})
            self.send_response(reply["status"])
            self.send_header("Content-Type", reply.get("type", "application/json"))
            self.send_header("Connection", "X-Upstream-Hop")
            self.send_header("X-Upstream-Hop", "SECRET_HOP")
            self.send_header("X-Request-Id", "upstream-id")
            self.send_header("Retry-After", "3")
            self.send_header("Set-Cookie", "SECRET_COOKIE")
            self.send_header("Content-Length", str(len(reply["body"]) + reply.get("extra_length", 0)))
            self.end_headers()
            self.wfile.write(reply["body"])
            self.wfile.flush()

        def log_message(self, format: str, *args: object) -> None:
            pass

    try:
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    except PermissionError:
        pytest.skip("Local loopback sockets unavailable; real transport integration not executed")
    with running(server):
        yield server, requests, reply


def request(
    server: HTTPServer, path: str = "/v1/chat/completions", body: bytes = b'{}',
    headers: dict[str, str] | None = None, method: str = "POST",
) -> tuple[int, list[tuple[str, str]], bytes]:
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
    try:
        connection.request(method, path, body, headers or {
            "Authorization": "Bearer SECRET_LOCAL_TOKEN", "Content-Type": "application/json",
        })
        response = connection.getresponse()
        return response.status, response.getheaders(), response.read()
    finally:
        connection.close()


def relay(upstream: HTTPServer, collector: Collector) -> HTTPServer:
    return gateway.make_server(
        f"http://127.0.0.1:{upstream.server_port}", collector, port=0,  # type: ignore[arg-type]
    )


@pytest.mark.parametrize("path", [
    "/chat/completions", "/v1/chat/completions", "/responses", "/v1/responses",
    "/messages", "/v1/messages", "/embeddings", "/v1/embeddings",
])
def test_preserves_native_route_tools_and_multimodal_bytes(upstream: Any, path: str) -> None:
    server, received, reply = upstream
    body = b'{"model":"SECRET_MODEL","messages":[{"content":[{"image_url":{"url":"data:x"}}]}],"tools":[{"name":"x"}]}'
    reply["body"] = b'{"choices":[{"message":{"content":null,"tool_calls":[{"id":"x"}]}}],"extension":"SECRET_RESPONSE","usage":{"prompt_tokens":10,"completion_tokens":2}}'
    collector = Collector()
    relay_server = relay(server, collector)
    with running(relay_server):
        status, headers, result = request(relay_server, path, body)
        assert collector.completed.wait(2)
    assert status == 200
    assert result == reply["body"]
    assert received[0]["body"] == body
    assert received[0]["path"] == path
    assert ("X-Request-Id", "upstream-id") in headers
    assert not any(name.lower() in {"set-cookie", "x-upstream-hop"} for name, _ in headers)
    assert len(collector.records) == 1
    assert "SECRET" not in json.dumps(collector.records)


def test_consumes_local_auth_and_only_forwards_permitted_end_to_end_headers(upstream: Any) -> None:
    server, received, _ = upstream
    collector = Collector()
    relay_server = relay(server, collector)
    with running(relay_server):
        status, _, _ = request(relay_server, headers={
            "Authorization": "Bearer SECRET_LOCAL_TOKEN", "Content-Type": "application/json",
            "Connection": "Anthropic-Beta", "Anthropic-Beta": "SECRET_NOMINATED",
            "Anthropic-Version": "2023-06-01", "Proxy-Authorization": "SECRET_PROXY",
            "Cookie": "SECRET_COOKIE", "X-Forwarded-For": "SECRET_IDENTITY",
            "X-Arbitrary": "SECRET_CUSTOM",
        })
    assert status == 200
    forwarded = received[0]["headers"]
    assert forwarded["Authorization"] == "Bearer SECRET_UPSTREAM_TOKEN"
    assert forwarded["Anthropic-Version"] == "2023-06-01"
    for name in ["Anthropic-Beta", "Proxy-Authorization", "Cookie", "X-Forwarded-For", "X-Arbitrary"]:
        assert forwarded[name] is None
    assert "SECRET_LOCAL_TOKEN" not in str(forwarded)


@pytest.mark.parametrize("status", [302, 400, 401, 429, 500])
def test_upstream_errors_are_not_retried_translated_or_followed(upstream: Any, status: int) -> None:
    server, received, reply = upstream
    reply.update(status=status, body=b'{"error":"SECRET_PROVIDER_ERROR"}')
    relay_server = relay(server, Collector())
    with running(relay_server):
        actual, headers, body = request(relay_server)
    assert actual == status
    assert body == reply["body"]
    assert ("Retry-After", "3") in headers
    assert len(received) == 1


@pytest.mark.parametrize("headers", [
    {}, {"Authorization": "Bearer wrong"},
    {"Authorization": "Bearer SECRET_LOCAL_TOKEN", "Host": "evil.example"},
    {"Authorization": "Bearer SECRET_LOCAL_TOKEN", "Origin": "https://evil.example"},
])
def test_auth_host_and_origin_rejection_never_calls_upstream(upstream: Any, headers: Any) -> None:
    server, received, _ = upstream
    relay_server = relay(server, Collector())
    with running(relay_server):
        status, _, body = request(relay_server, headers={"X-Test": "x", **headers})
    assert status in {401, 403}
    assert not received
    assert "SECRET" not in body.decode()


@pytest.mark.parametrize("path,body,method", [
    ("http://169.254.169.254/v1/chat/completions", b"{}", "POST"),
    ("/v1/../chat/completions", b"{}", "POST"),
    ("/v1/chat/completions?api_base=http://evil", b"{}", "POST"),
    ("/v1/batches", b"{}", "POST"),
    ("/v1/chat/completions", b'{"api_base":"http://evil"}', "POST"),
    ("/v1/chat/completions", b'{"base_url":"http://evil"}', "POST"),
    ("/v1/chat/completions", b"{}", "CONNECT"),
])
def test_rejects_destination_override_and_unsupported_routes(
    upstream: Any, path: str, body: bytes, method: str,
) -> None:
    server, received, _ = upstream
    relay_server = relay(server, Collector())
    with running(relay_server):
        status, _, _ = request(relay_server, path, body, method=method)
    assert status in {400, 403, 404, 405}
    assert not received


@pytest.mark.parametrize("upstream,host", [
    ("http://example.com", "127.0.0.1"), ("http://127.0.0.1", "0.0.0.0"),
    ("http://user:pass@127.0.0.1", "127.0.0.1"),
    ("http://127.0.0.1?query=x", "127.0.0.1"),
    ("file:///tmp/x", "127.0.0.1"), ("http://127.0.0.1/arbitrary", "127.0.0.1"),
])
def test_invalid_or_remote_configuration_fails_before_serving(upstream: str, host: str) -> None:
    with pytest.raises(ValueError):
        gateway.make_server(upstream, Collector(), host=host, port=0)  # type: ignore[arg-type]


def test_missing_auth_configuration_fails_without_including_values(monkeypatch: Any) -> None:
    monkeypatch.delenv("CACHEOPT_PROXY_TOKEN")
    with pytest.raises(ValueError, match="CACHEOPT_PROXY_TOKEN"):
        gateway.make_server("http://127.0.0.1", Collector(), port=0)  # type: ignore[arg-type]


def test_stream_copy_handles_every_byte_split_and_cumulative_usage_once() -> None:
    sidecopy = gateway._UsageSidecopy(stream=True)
    wire = (
        b': comment\r\nevent: chunk\r\ndata: {"choices":[{"delta":{"content":"\xe2\x82\xac"}}]}\r\n\r\n'
        b'data: {"choices":[{"finish_reason":"stop"}]}\n\n'
        b'data: {"usage":{"prompt_tokens":10,\n'
        b'data: "completion_tokens":1}}\n\n'
        b'data: {"usage":{"prompt_tokens":10,"completion_tokens":2}}\r\r'
        b'data: [DONE]\n\n'
        b'data: {"usage":{"prompt_tokens":999}}'
    )
    for byte in wire:
        sidecopy.feed(bytes([byte]))
    usage = sidecopy.finish()
    assert usage == {"prompt_tokens": 10, "completion_tokens": 2}


def test_messages_stream_merges_input_and_final_output_without_double_counting() -> None:
    sidecopy = gateway._UsageSidecopy(stream=True)
    sidecopy.feed(
        b'data: {"type":"message_start","message":{"usage":{"input_tokens":5,"cache_read_input_tokens":20}}}\n\n'
        b'data: {"type":"message_delta","usage":{"output_tokens":1}}\n\n'
        b'data: {"type":"message_delta","usage":{"output_tokens":3}}\n\n'
    )
    assert sidecopy.finish() == {"input_tokens": 5, "cache_read_input_tokens": 20, "output_tokens": 3}


def test_sidecopy_bounds_unknown_fields_and_discards_invalid_usage() -> None:
    sidecopy = gateway._UsageSidecopy(stream=True)
    sidecopy.feed(b'data: {"usage":{"SECRET_KEY":"SECRET_VALUE","prompt_tokens":true}}\n\n')
    sidecopy.feed(b'data: ' + b'x' * (gateway._SIDECOPY_LIMIT + 1) + b'\n\n')
    sidecopy.feed(b'data: {"usage":{"prompt_tokens":12}}\n\n')
    assert sidecopy.finish() == {"prompt_tokens": 12}
    assert sidecopy.parse_errors >= 1
    assert len(sidecopy.buffer) <= gateway._SIDECOPY_LIMIT


def test_instrumentation_failure_and_malformed_response_preserve_raw_bytes(
    upstream: Any, capsys: pytest.CaptureFixture[str],
) -> None:
    server, _, reply = upstream
    reply.update(body=b'SECRET_RESPONSE not json', type="application/json")
    collector = Collector(fail=True)
    relay_server = relay(server, collector)
    with running(relay_server):
        status, _, body = request(relay_server)
        assert collector.completed.wait(2)
    assert status == 200
    assert body == reply["body"]
    assert "SECRET" not in repr(collector.records)
    assert "SECRET" not in str(capsys.readouterr())


def test_stream_forwarded_bytes_and_timing_are_recorded_after_forward(upstream: Any) -> None:
    server, _, reply = upstream
    reply.update(type="text/event-stream", body=b':\r\ndata: {"usage":{"prompt_tokens":7}}\r\n\r\ndata: [DONE]\n\n')
    collector = Collector()
    relay_server = relay(server, collector)
    with running(relay_server):
        status, _, body = request(relay_server)
        assert collector.completed.wait(2)
    assert status == 200
    assert body == reply["body"]
    event = collector.records[0]
    assert event["duration_ms"] >= event["first_byte_ms"] >= 0
    assert event["overhead_ms"] >= 0
    assert event["status"] == "success"



def test_response_disconnect_stays_partial_and_fails_client_framing(upstream: Any) -> None:
    server, received, reply = upstream
    reply.update(body=b'{"usage":{"prompt_tokens":7}}', extra_length=50)
    collector = Collector()
    relay_server = relay(server, collector)
    with running(relay_server):
        with pytest.raises(http.client.IncompleteRead):
            request(relay_server)
        assert collector.completed.wait(2)
    assert len(received) == 1
    assert collector.records[0]["status"] == "partial"


def test_parser_failure_isolated_and_reported_without_changing_output(
    upstream: Any, monkeypatch: pytest.MonkeyPatch,
) -> None:
    server, _, reply = upstream
    def broken_feed(self: object, chunk: bytes) -> None:
        raise RuntimeError("SECRET_PARSER_FAILURE")
    monkeypatch.setattr(gateway._UsageSidecopy, "feed", broken_feed)
    collector = Collector()
    relay_server = relay(server, collector)
    with running(relay_server):
        status, _, body = request(relay_server)
        health_status, _, health_body = request(relay_server, "/health", method="GET")
        assert collector.completed.wait(2)
    assert (status, body) == (200, reply["body"])
    assert health_status == 200
    assert json.loads(health_body)["parse_errors"] == 1


def test_sink_failure_visible_in_authenticated_health(upstream: Any) -> None:
    server, _, _ = upstream
    collector = Collector(fail=True)
    relay_server = relay(server, collector)
    with running(relay_server):
        assert request(relay_server)[0] == 200
        assert collector.completed.wait(2)
        status, _, health_body = request(relay_server, "/health", method="GET")
        denied, _, _ = request(relay_server, "/health", headers={"X-Test": "x"}, method="GET")
    assert status == 200
    assert json.loads(health_body)["capture_errors"] == 1
    assert denied == 401


def test_same_auth_tokens_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CACHEOPT_UPSTREAM_TOKEN", "SECRET_LOCAL_TOKEN")
    with pytest.raises(ValueError):
        gateway.make_server("http://127.0.0.1", Collector(), port=0)  # type: ignore[arg-type]


def test_request_size_and_ambiguous_framing_rejected_without_upstream(upstream: Any) -> None:
    server, received, _ = upstream
    relay_server = relay(server, Collector())
    with running(relay_server):
        for extra in [
            {"Content-Length": "999999999"}, {"Transfer-Encoding": "chunked"},
            {"Content-Encoding": "gzip"},
        ]:
            status, _, _ = request(relay_server, headers={
                "Authorization": "Bearer SECRET_LOCAL_TOKEN", **extra,
            })
            assert status in {400, 413}
    assert not received



@pytest.mark.parametrize("override", [
    {"user_config": {"model_list": [{"model_name": "route", "litellm_params": {
        "model": "openai/fixture", "api_base": "http://127.0.0.1:1/v1",
    }}]}},
    {"extra_body": {"api_base": "http://127.0.0.1:1"}},
    {"metadata": {"config": [{"base_url": "http://127.0.0.1:1"}]}},
])
def test_rejects_nested_routing_configuration_before_upstream(upstream: Any, override: Any) -> None:
    server, received, _ = upstream
    relay_server = relay(server, Collector())
    body = json.dumps({"model": "route", "messages": [], **override}).encode()
    with running(relay_server):
        assert request(relay_server, body=body)[0] == 400
    assert not received


def test_user_content_and_tool_schema_fields_are_opaque(upstream: Any) -> None:
    server, received, _ = upstream
    body = json.dumps({
        "messages": [{"role": "user", "content": '{"api_base":"text"}'}],
        "tools": [{"type": "function", "function": {"name": "lookup", "parameters": {
            "type": "object", "properties": {"api_base": {"type": "string"}},
        }}}],
        "response_format": {"type": "json_schema", "json_schema": {
            "name": "output", "schema": {"properties": {"api_base": {"type": "string"}}},
        }},
    }).encode()
    relay_server = relay(server, Collector())
    with running(relay_server):
        assert request(relay_server, body=body)[0] == 200
    assert received[0]["body"] == body


def test_gateway_normalizes_usage_before_real_observer_storage(upstream: Any, tmp_path: Any) -> None:
    from cacheopt.observer import Observer
    server, _, reply = upstream
    reply["body"] = b'{"usage":{"prompt_tokens":10,"completion_tokens":2,"prompt_tokens_details":{"cached_tokens":6}}}'
    observer = Observer(tmp_path / "events.db", b"local-test-key")
    relay_server = gateway.make_server(f"http://127.0.0.1:{server.server_port}", observer, port=0)
    try:
        with running(relay_server):
            assert request(relay_server)[0] == 200
        assert observer.flush(2)
        records = observer.events()
    finally:
        observer.close()
    assert len(records) == 1
    assert records[0]["usage"]["input_tokens"] == 10
    assert records[0]["usage"]["cache_read_tokens"] == 6
    assert records[0]["usage"]["output_tokens"] == 2
    assert records[0]["status"] == "success"
    assert records[0]["capture_surface"] == "gateway"
    assert records[0]["observation_level"] == "request"
    assert records[0]["endpoint"] == "chat"
    assert records[0]["timestamp"] == records[0]["created_at"]
    assert records[0]["started_at"] <= records[0]["captured_at"]
    assert records[0]["duration_ms"] >= records[0]["first_byte_ms"] >= 0


@pytest.mark.parametrize("wire,status", [
    (b'data: {"usage":{"prompt_tokens":7}}\n\n', "partial"),
    (b'event: error\ndata: {"error":{"message":"SECRET_STREAM_ERROR"}}\n\n', "failure"),
    (b'data: {"type":"response.incomplete","response":{"usage":{"input_tokens":7}}}\n\n', "partial"),
])
def test_native_stream_end_state_does_not_fabricate_success(
    upstream: Any, wire: bytes, status: str,
) -> None:
    server, _, reply = upstream
    reply.update(type="text/event-stream", body=wire)
    collector = Collector()
    relay_server = relay(server, collector)
    with running(relay_server):
        actual, _, body = request(relay_server)
        assert collector.completed.wait(2)
    assert (actual, body) == (200, wire)
    assert collector.records[0]["status"] == status
    assert "SECRET" not in json.dumps(collector.records)


def test_slow_observer_cannot_delay_completed_model_response(upstream: Any) -> None:
    server, _, reply = upstream
    entered, release = threading.Event(), threading.Event()
    class BlockingCollector(Collector):
        def capture(self, event: dict[str, Any]) -> None:
            entered.set()
            assert release.wait(2)
            super().capture(event)
    collector = BlockingCollector()
    relay_server = relay(server, collector)
    try:
        with running(relay_server):
            status, _, body = request(relay_server)
            assert entered.wait(1)
            assert not release.is_set()
            assert (status, body) == (200, reply["body"])
            release.set()
            assert collector.completed.wait(2)
    finally:
        release.set()


def test_metrics_and_dashboard_use_authenticated_sanitized_observer(upstream: Any, tmp_path: Any) -> None:
    from cacheopt.observer import Observer
    server, received, _ = upstream
    observer = Observer(tmp_path / "metrics.db", b"test-metrics-key")
    relay_server = gateway.make_server(f"http://127.0.0.1:{server.server_port}", observer, port=0)
    try:
        with running(relay_server):
            for path in ("/metrics", "/dashboard"):
                status, _, body = request(relay_server, path, method="GET")
                assert status == 200
                assert body
                assert b"SECRET" not in body
                assert request(relay_server, path, headers={"X-Test": "x"}, method="GET")[0] == 401
    finally:
        observer.close()
    assert not received


def test_empty_sse_data_lines_are_bounded_as_event_bytes() -> None:
    sidecopy = gateway._UsageSidecopy(stream=True)
    sidecopy.feed(b'data:\n' * (gateway._SIDECOPY_LIMIT + 1))
    sidecopy.feed(b'data: {"usage":{"prompt_tokens":99}}\n\n')
    sidecopy.feed(b'data: {"usage":{"prompt_tokens":4}}\n\n')
    assert sidecopy.finish() == {"prompt_tokens": 4}
    assert sidecopy.parse_errors >= 1


def test_sse_utf8_bom_and_unicode_chunk_boundaries() -> None:
    sidecopy = gateway._UsageSidecopy(stream=True)
    for byte in b'\xef\xbb\xbfdata: {"usage":{"prompt_tokens":8}}\n\ndata: [DONE]\n\n':
        sidecopy.feed(bytes([byte]))
    assert sidecopy.finish() == {"prompt_tokens": 8}


@pytest.mark.parametrize("name,value", [
    ("CACHEOPT_UPSTREAM_TOKEN", "not ascii \u20ac"),
    ("CACHEOPT_PROXY_TOKEN", "bad\ttoken"),
])
def test_invalid_header_token_rejected_at_startup(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str,
) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(ValueError):
        gateway.make_server("http://127.0.0.1", Collector(), port=0)  # type: ignore[arg-type]


def test_no_content_status_has_no_transfer_body(upstream: Any) -> None:
    server, _, reply = upstream
    reply.update(status=204, body=b'')
    relay_server = relay(server, Collector())
    with running(relay_server):
        status, headers, body = request(relay_server)
    assert status == 204
    assert body == b''
    assert not any(key.lower() == "transfer-encoding" for key, _ in headers)


def test_proxy_zero_usage_remains_normalized_without_native_presence(upstream: Any) -> None:
    server, _, reply = upstream
    reply["body"] = b'{"usage":{"prompt_tokens":10,"prompt_tokens_details":{"cached_tokens":0}}}'
    collector = Collector()
    relay_server = relay(server, collector)
    with running(relay_server):
        assert request(relay_server)[0] == 200
        assert collector.completed.wait(2)
    usage = collector.records[0]["usage"]
    assert usage["cache_read_tokens"] == 0
    assert usage["states"]["cache_read_tokens"] == "normalized"
    assert usage["counter_provenance"]["cache_read_tokens"]["native_presence"] == "unknown"
