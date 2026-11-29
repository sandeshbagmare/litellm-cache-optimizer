"""Loopback-only development relay; native translation remains in LiteLLM.

HTTP forwarding follows RFC 9110 section 7.6.1 (R17 T08/R22 S22-3).
This stdlib utility deliberately excludes public deployment, retries and DNS targets.
"""
from __future__ import annotations

import hmac
import http.client
import ipaddress
import json
import os
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from .common import utc_now
from .usage import normalize_usage

if TYPE_CHECKING:
    from .observer import Observer

_SIDECOPY_LIMIT = 65536
_REQUEST_LIMIT = 8 * 1024 * 1024
_TIMEOUT = 30
_ROUTES = frozenset(
    prefix + route
    for prefix in ("", "/v1")
    for route in ("/chat/completions", "/responses", "/messages", "/embeddings")
)
_HOP_HEADERS = frozenset({
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te",
    "trailer", "transfer-encoding", "upgrade", "proxy-connection",
})
_REQUEST_HEADERS = frozenset({
    "accept", "content-type", "anthropic-version", "anthropic-beta", "openai-beta",
})
_RESPONSE_HEADERS = frozenset({
    "content-type", "content-encoding", "content-language", "cache-control", "retry-after",
    "x-request-id", "request-id", "openai-processing-ms", "location", "www-authenticate",
    "x-ratelimit-limit-requests", "x-ratelimit-limit-tokens", "x-ratelimit-remaining-requests",
    "x-ratelimit-remaining-tokens", "x-ratelimit-reset-requests", "x-ratelimit-reset-tokens",
})
_DESTINATION_KEYS = frozenset({
    "api_base", "base_url", "api_url", "api_key", "api_token", "aws_access_key_id",
    "aws_secret_access_key", "aws_session_token", "proxy", "proxies", "user_config",
    "model_list", "litellm_params", "router_settings", "fallbacks", "context_window_fallbacks",
    "custom_llm_provider", "vertex_credentials",
})
_CONTENT_KEYS = frozenset({"messages", "input", "prompt", "tools", "functions", "response_format"})
_USAGE_KEYS = frozenset({
    "prompt_tokens", "completion_tokens", "total_tokens", "input_tokens", "output_tokens",
    "cache_read_input_tokens", "cache_creation_input_tokens", "cached_tokens", "cache_write_tokens",
    "prompt_tokens_details", "completion_tokens_details", "input_tokens_details",
    "output_tokens_details", "reasoning_tokens", "cache_creation", "ephemeral_5m_input_tokens",
    "ephemeral_1h_input_tokens", "cache_write_tokens_details", "ttl_30m_tokens", "ttl_12h_tokens",
})


def _numeric_usage(value: object, depth: int = 0) -> dict[str, Any]:
    if not isinstance(value, dict) or depth > 3:
        return {}
    result: dict[str, Any] = {}
    for key in _USAGE_KEYS:
        item = value.get(key)
        if type(item) is int and 0 <= item <= 2**63 - 1:
            result[key] = item
        elif isinstance(item, dict):
            nested = _numeric_usage(item, depth + 1)
            if nested:
                result[key] = nested
    return result


class _UsageSidecopy:
    """Bounded SSE/JSON side parser; only vetted numeric usage survives."""

    def __init__(self, stream: bool) -> None:
        self.stream = stream
        self.buffer = bytearray()
        self.parse_errors = 0
        self.usage: dict[str, Any] = {}
        self._data: list[bytes] = []
        self._size = 0
        self._discard = False
        self._after_cr = False
        self._first_line = True
        self.failed = False
        self.terminal = "unknown"

    def feed(self, chunk: bytes) -> None:
        if not self.stream:
            if not self._discard and len(self.buffer) + len(chunk) <= _SIDECOPY_LIMIT:
                self.buffer.extend(chunk)
            elif not self._discard:
                self.parse_errors += 1
                self.buffer.clear()
                self._discard = True
            return
        for byte in chunk:
            if self._after_cr:
                self._after_cr = False
                if byte == 10:
                    continue
            if byte in (10, 13):
                self._line(bytes(self.buffer))
                self.buffer.clear()
                self._after_cr = byte == 13
            elif len(self.buffer) < _SIDECOPY_LIMIT:
                self.buffer.append(byte)
            elif not self._discard:
                self.parse_errors += 1
                self._discard = True

    def _line(self, line: bytes) -> None:
        if self._first_line:
            line = line.removeprefix(b"\xef\xbb\xbf")
            self._first_line = False
        if not line:
            if self._data and not self._discard:
                self._parse(b"\n".join(self._data))
            self._data.clear()
            self._size = 0
            self._discard = False
        elif (line == b"data" or line.startswith(b"data:")) and not self._discard:
            data = line[5:]
            if data.startswith(b" "):
                data = data[1:]
            self._size += len(data) + 1
            if self._size <= _SIDECOPY_LIMIT:
                self._data.append(data)
            else:
                self.parse_errors += 1
                self._discard = True
                self._data.clear()

    def _parse(self, raw: bytes) -> None:
        if raw == b"[DONE]":
            self.terminal = "completed"
            return
        try:
            payload = json.loads(raw)
        except (ValueError, UnicodeError, RecursionError):
            self.parse_errors += 1
            return
        if not isinstance(payload, dict):
            return
        event_type = payload.get("type")
        if "error" in payload or event_type in ("error", "response.failed"):
            self.failed = True
            self.terminal = "failed"
        elif event_type in ("message_stop", "response.completed"):
            self.terminal = "completed"
        elif event_type == "response.incomplete" or payload.get("status") == "incomplete":
            self.terminal = "incomplete"
        candidate = payload.get("usage")
        for field in ("response", "message"):
            nested = payload.get(field)
            if isinstance(nested, dict) and "usage" in nested:
                candidate = nested["usage"]
        for key, value in _numeric_usage(candidate).items():
            if isinstance(value, dict) and isinstance(self.usage.get(key), dict):
                self.usage[key].update(value)
            else:
                self.usage[key] = value

    def finish(self) -> dict[str, Any]:
        if not self.stream and not self._discard:
            self._parse(bytes(self.buffer))
        elif self.stream and (self.buffer or self._data or self._discard):
            self.parse_errors += 1
        self.buffer.clear()
        self._data.clear()
        return self.usage


def _loopback(host: str) -> bool:
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _routing_override(payload: object) -> bool:
    """Inspect configuration recursively, excluding endpoint-native content at the root."""
    pending = [payload]
    remaining = 10000
    while pending:
        item = pending.pop()
        remaining -= 1
        if remaining < 0:
            return True
        if isinstance(item, dict):
            if _DESTINATION_KEYS.intersection(item):
                return True
            pending.extend(value for key, value in item.items()
                           if item is not payload or key not in _CONTENT_KEYS)
        elif isinstance(item, list):
            pending.extend(item)
    return False


class _RelayServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address: tuple[str, int], handler: type[BaseHTTPRequestHandler]) -> None:
        if ":" in address[0]:
            self.address_family = socket.AF_INET6
        super().__init__(address, handler)

    def handle_error(self, request: Any, client_address: Any) -> None:
        # BaseServer prints exception text; request/transport errors can contain secrets.
        pass


def make_server(
    upstream: str, observer: Observer, host: str = "127.0.0.1", port: int = 8765,
) -> HTTPServer:
    """Create an authenticated, fixed-destination local development relay.

    Require distinct CACHEOPT_PROXY_TOKEN and CACHEOPT_UPSTREAM_TOKEN environment
    values. Upstream must be an explicit loopback IP, with optional /v1 base path.
    Only the configured proxy decides which provider/native adapter handles a route.
    """
    try:
        parsed = urlsplit(upstream)
        upstream_host = parsed.hostname or ""
        upstream_port = parsed.port
    except ValueError:
        raise ValueError("Upstream must be a valid loopback HTTP(S) URL.") from None
    if not _loopback(host):
        raise ValueError("Gateway bind must be a loopback IP literal.")
    if (
        parsed.scheme not in {"http", "https"} or not _loopback(upstream_host)
        or parsed.username is not None or parsed.password is not None
        or parsed.query or parsed.fragment or parsed.path.rstrip("/") not in {"", "/v1"}
    ):
        raise ValueError("Upstream must be a fixed loopback HTTP(S) URL with optional /v1.")
    local_token = os.environ.get("CACHEOPT_PROXY_TOKEN", "")
    upstream_token = os.environ.get("CACHEOPT_UPSTREAM_TOKEN", "")
    if not local_token:
        raise ValueError("Set CACHEOPT_PROXY_TOKEN before starting the relay.")
    if not upstream_token:
        raise ValueError("Set CACHEOPT_UPSTREAM_TOKEN before starting the relay.")
    if local_token == upstream_token or any(
        len(token) > 4096 or not all(33 <= ord(char) <= 126 for char in token)
        for token in (local_token, upstream_token)
    ):
        raise ValueError("Gateway and upstream tokens must be distinct visible ASCII values.")
    local_auth = ("Bearer " + local_token).encode("utf-8")
    base_path = parsed.path.rstrip("/")
    counter_lock = threading.Lock()
    health = {"observed": 0, "parse_errors": 0, "capture_errors": 0}

    class Handler(BaseHTTPRequestHandler):
        server: _RelayServer
        protocol_version = "HTTP/1.1"
        server_version = "cacheopt"
        sys_version = ""

        def setup(self) -> None:
            super().setup()
            self.connection.settimeout(_TIMEOUT)

        def log_message(self, format: str, *args: object) -> None:
            pass

        def _error(self, status: int) -> None:
            self.close_connection = True
            body = b'{"error":"local gateway request rejected"}'
            self.send_response_only(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            self.wfile.flush()

        def _authorized(self) -> bool:
            authorization = self.headers.get_all("Authorization", [])
            if len(authorization) != 1 or not hmac.compare_digest(
                authorization[0].encode("utf-8"), local_auth,
            ):
                self._error(401)
                return False
            expected_host = f"[{host}]" if ":" in host else host
            authority = f"{expected_host}:{self.server.server_port}"
            if self.headers.get_all("Host", []) != [authority] or self.headers.get_all("Origin"):
                self._error(403)
                return False
            return True

        def do_GET(self) -> None:
            if not self._authorized():
                return
            if self.path not in {"/health", "/metrics", "/dashboard"}:
                self._error(404)
                return
            try:
                if self.path == "/health":
                    with counter_lock:
                        report: dict[str, Any] = dict(health)
                    try:
                        report["observer"] = {
                            key: value for key, value in observer.stats().items()
                            if key in {"observed", "recorded", "dropped", "parse_errors", "write_errors",
                                       "unknown_usage", "pending", "capture_ns_total", "capture_ns_max"}
                            and type(value) is int and value >= 0
                        }
                    except Exception:
                        report["observer"] = {"available": False}
                    body = json.dumps(report).encode("ascii")
                    content_type = "application/json"
                else:
                    from .dashboard import dashboard_html, prometheus
                    events = observer.events()
                    render = prometheus if self.path == "/metrics" else dashboard_html
                    body = render(events).encode("utf-8")
                    content_type = (
                        "text/plain; version=0.0.4; charset=utf-8" if self.path == "/metrics"
                        else "text/html; charset=utf-8"
                    )
            except Exception:
                self._error(503)
                return
            self.send_response_only(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_CONNECT(self) -> None:
            self._error(405)

        def do_POST(self) -> None:
            started = time.perf_counter()
            created_at = utc_now()
            if not self._authorized():
                return
            if self.path not in _ROUTES:
                self._error(404)
                return
            lengths = self.headers.get_all("Content-Length", [])
            if (
                self.headers.get("Transfer-Encoding") is not None or len(lengths) != 1
                or len(lengths[0]) > 12 or not lengths[0].isascii() or not lengths[0].isdigit()
            ):
                self._error(400)
                return
            length = int(lengths[0])
            if length > _REQUEST_LIMIT or self.headers.get("Content-Encoding") is not None:
                self._error(413)
                return
            try:
                body = self.rfile.read(length)
            except (OSError, TimeoutError):
                self._error(400)
                return
            if len(body) != length:
                self._error(400)
                return
            try:
                payload = json.loads(body)
            except (ValueError, UnicodeError):
                payload = None  # Leave ordinary malformed JSON validation to the upstream.
            except RecursionError:
                self._error(400)
                return
            if _routing_override(payload):
                self._error(400)
                return
            nominated = {
                name.strip().lower()
                for value in self.headers.get_all("Connection", []) for name in value.split(",")
            }
            headers = {
                key: value for key, value in self.headers.items()
                if key.lower() in _REQUEST_HEADERS and key.lower() not in nominated | _HOP_HEADERS
            }
            headers["Authorization"] = "Bearer " + upstream_token
            headers["Accept-Encoding"] = "identity"
            path = self.path
            if base_path and not path.startswith(base_path + "/"):
                path = base_path + path
            self._forward(path, headers, body, started, created_at)

        def _forward(
            self, path: str, headers: dict[str, str], body: bytes, started: float, created_at: str,
        ) -> None:
            connection_type = (
                http.client.HTTPSConnection if parsed.scheme == "https"
                else http.client.HTTPConnection
            )
            connection = connection_type(upstream_host, upstream_port, timeout=_TIMEOUT)
            sidecopy: _UsageSidecopy | None = None
            status, first_byte, overhead = "failure", None, 0.0
            sent_headers = False
            http_status = 502
            self.close_connection = True
            try:
                connection.request("POST", path, body, headers)
                response = connection.getresponse()
                http_status = response.status
                has_body = http_status >= 200 and http_status not in {204, 304}
                response_headers = response.getheaders()
                nominated = {
                    name.strip().lower() for key, value in response_headers
                    if key.lower() == "connection" for name in value.split(",")
                }
                self.send_response_only(http_status)
                for key, value in response_headers:
                    if key.lower() in _RESPONSE_HEADERS and key.lower() not in nominated | _HOP_HEADERS:
                        self.send_header(key, value)
                # Reframe decoded bytes; omit the terminal chunk on upstream truncation.
                if has_body:
                    self.send_header("Transfer-Encoding", "chunked")
                self.send_header("Connection", "close")
                self.end_headers()
                sent_headers = True
                stamp = time.perf_counter()
                try:
                    if has_body and not response.getheader("Content-Encoding"):
                        sidecopy = _UsageSidecopy(
                            stream=response.getheader("Content-Type", "").startswith("text/event-stream"),
                        )
                except Exception:
                    with counter_lock:
                        health["parse_errors"] += 1
                overhead += time.perf_counter() - stamp
                while has_body and (chunk := response.read1(16384)):
                    if first_byte is None:
                        first_byte = time.perf_counter()
                    self.wfile.write(f"{len(chunk):x}\r\n".encode("ascii") + chunk + b"\r\n")
                    self.wfile.flush()
                    stamp = time.perf_counter()
                    try:
                        if sidecopy is not None:
                            sidecopy.feed(chunk)
                    except Exception:
                        sidecopy = None
                        with counter_lock:
                            health["parse_errors"] += 1
                    overhead += time.perf_counter() - stamp
                if has_body and response.length not in (None, 0):
                    raise http.client.IncompleteRead(b"")
                if has_body:
                    self.wfile.write(b"0\r\n\r\n")
                self.wfile.flush()
                status = "success" if 200 <= http_status < 300 else "failure"
            except (OSError, http.client.HTTPException):
                if sent_headers:
                    status = "partial"
                else:
                    self._error(502)
            finally:
                connection.close()
                self._observe(sidecopy, status, http_status, started, first_byte, overhead, created_at)

        def _observe(
            self, sidecopy: _UsageSidecopy | None, status: str, http_status: int,
            started: float, first_byte: float | None, overhead: float, created_at: str,
        ) -> None:
            ended = time.perf_counter()
            with counter_lock:
                health["observed"] += 1
            try:
                stamp = time.perf_counter()
                raw_usage = sidecopy.finish() if sidecopy else {}
                if sidecopy and sidecopy.failed:
                    status = "failure"
                elif sidecopy and sidecopy.stream and sidecopy.terminal != "completed":
                    status = "partial"
                endpoint = (
                    "messages" if self.path.endswith("/messages") else
                    "responses" if self.path.endswith("/responses") else
                    "embeddings" if self.path.endswith("/embeddings") else "chat"
                )
                usage_format = {
                    "messages": "litellm_messages", "responses": "litellm_responses",
                    "chat": "litellm_chat", "embeddings": "litellm_chat",
                }[endpoint]
                usage = normalize_usage(
                    {"usage": raw_usage, "status": (
                        "failed" if status == "failure" else
                        "incomplete" if status == "partial" else "completed"
                    )}, provider="unknown", usage_format=usage_format,
                    provenance="gateway",
                )
                usage["stream_complete"] = (
                    status == "success" if sidecopy and sidecopy.stream else None
                )
                overhead += time.perf_counter() - stamp
                with counter_lock:
                    health["parse_errors"] += sidecopy.parse_errors if sidecopy else 0
                observer.capture({
                    "capture_surface": "gateway", "created_at": created_at, "status": status,
                    "started_at": created_at, "timestamp": created_at,
                    "observation_level": "request", "endpoint": endpoint,
                    "http_status": http_status, "provider": "unknown", "usage": usage,
                    "usage_format": usage_format,
                    "stream": bool(sidecopy and sidecopy.stream), "complete": status != "partial",
                    "duration_seconds": ended - started, "latency_ms": (ended - started) * 1000,
                    "duration_ms": (ended - started) * 1000,
                    "first_byte_ms": (first_byte - started) * 1000 if first_byte else None,
                    "first_byte_seconds": first_byte - started if first_byte else None,
                    "overhead_ms": overhead * 1000,
                })
            except Exception:
                with counter_lock:
                    health["capture_errors"] += 1

    return _RelayServer((host, port), Handler)
