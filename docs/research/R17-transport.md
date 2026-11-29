# R17 ? Callback and transparent gateway transport contracts

Owner: /root/litellm. Claimed/completed research 2026-11-29. Source retrieval date for every entry: **2026-11-29**. State: done; lead serializes shared board/log. No product code or plugin manifest written. Current main is not an installed-release guarantee.

## Source-backed contracts

### T01 ? Exact public callback method shapes
Confidence: high for inspected current source.
Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/integrations/custom_logger.py

All methods below are instance methods (`self` omitted):

| Kind | Signature |
|---|---|
| sync pre-observation | `log_pre_api_call(model: str, messages: object, kwargs: Mapping[str, object])` |
| sync post-observation | `log_post_api_call(kwargs, response_obj, start_time, end_time)` |
| sync final/failure/chunk | `log_success_event(kwargs, response_obj, start_time, end_time)`, `log_failure_event(...)`, `log_stream_event(...)` |
| async final/failure/chunk | `async_log_success_event(kwargs, response_obj, start_time, end_time)`, `async_log_failure_event(...)`, `async_log_stream_event(...)` |
| async pre-observation | `async_log_pre_api_call(model, messages, kwargs)` |
| deployment pre | `async_pre_call_deployment_hook(kwargs: dict[str, object], call_type) -> dict[str, object] | None` |
| deployment success | `async_post_call_success_deployment_hook(request_data, response, call_type) -> object` |
| deployment failure | `async_post_call_failure_deployment_hook(request_data, exception: Exception, call_type, fallback_depth: int | None = None) -> None` |
| deployment chunk | `async_post_call_streaming_deployment_hook(request_data, response_chunk, call_type) -> object | None` |

`CustomLogger(turn_off_message_logging=True)` requests redaction in standard logging payloads. Its base logging methods are no-ops. Transformation hooks are separate from observations. Deployment-failure hooks run on the error path; slow overrides delay propagation. No equivalent sync deployment hooks were established here.

### T02 ? Registration and request/attempt distinction
Confidence: high for official documented contract; verify pinned release.
Source: https://docs.litellm.ai/docs/observability/custom_callback
Register a `CustomLogger` instance in `litellm.callbacks`; the page documents SDK sync and async support. Request-level success/failure hooks differ from deployment-attempt hooks, which see retries and fallbacks. The docs identify `async_pre_call_hook` and `async_post_call_success_hook` as proxy-only. They recommend async I/O and quick callbacks. Printed examples expose full kwargs; these examples are inappropriate privacy defaults for this project.
Design deduction: append a callback idempotently while preserving existing callbacks. Registering both request and attempt hooks must not charge the same upstream work twice. Treat attempt metrics and request metrics as separate views, correlated with safe local identifiers. Use failure class/status, not exception repr or body, as telemetry.

### T03 ? Stream callback receives assembled final response
Confidence: high for inspected current source, surface/version dependent.
Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/litellm_core_utils/litellm_logging.py
Inspected sync dispatch around 4792?4822 and async dispatch around 5199?5242: unfinished stream callbacks use `log_stream_event` / `async_log_stream_event`; final delivery uses success hooks with assembled response. Sync assembly stores `complete_streaming_response` and `complete_response`; async stores `async_complete_streaming_response`. Final cost calculation can yield None. Dispatch selects sync versus async implementations and avoids some duplicate delivery; a collector still needs explicit observation identity and tested counting.
Design deduction: consume `response_obj.usage` from final success. Do not sum every streaming callback as a complete request. Do not depend solely on internal kwargs response-key names. Consume incomplete/error streams as partial/unknown, even if some usage was observed.

### T04 ? Stream completion can arrive after finish_reason
Confidence: high for inspected current source.
Source: https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/litellm_core_utils/streaming_handler.py
The inspected EOF paths build a complete response, propagate usage and queue end-of-stream logging. Comments explain some upstreams report usage after `finish_reason`; the wrapper updates final hidden usage. Error EOF paths record partial usage then route failure handling. Therefore finish_reason alone is not an adequate collection-stop condition. Preserve end-of-stream/failure state separately from token counts. See R06a for historical terminal-chunk regression tests.

### T05 ? SSE is framed independently of transport chunks
Confidence: high, normative specification.
Source: https://html.spec.whatwg.org/multipage/server-sent-events.html
The standard specifies UTF-8, blank-line event dispatch, colon comments, multiple `data:` lines joined with newlines, and ignoring unfinished final events at EOF. CR/LF variants and incremental character boundaries matter. Transport bytes do not equal complete events.
Design deduction: forward original response bytes while a bounded side observer incrementally parses only supported usage events. Parsing failures must mark telemetry incomplete and never corrupt forwarded content. Bound event and buffer sizes. Retain no response text after extracting numeric fields. A `[DONE]` sentinel is a provider convention, not a generic SSE rule established by this specification.

### T06 ? Stdlib server is suitable for bounded local fixtures, not production gateway claims
Confidence: high for Python warning and API; feasibility is a design inference.
Source: https://docs.python.org/3.14/library/http.server.html
The official docs warn `http.server` is not recommended for production and only implements basic security checks. `ThreadingHTTPServer` handles requests in threads. `BaseHTTPRequestHandler` exposes input/output streams, protocol headers and per-method handlers; HTTP/1.1 requires correct framing.
Design deduction: stdlib is feasible for a loopback-only development relay and test stub with explicit limits, timeouts, close semantics and restricted upstream. It should not be marketed as a scalable production gateway. Prefer LiteLLM's existing proxy callback when present. A new production gateway should use an optional mature server/client stack, with end-to-end cancellation and concurrency tests. No framework benchmark was run.

### T07 ? Stdlib can preserve upstream HTTP error bodies
Confidence: high.
Source: https://docs.python.org/3.14/library/urllib.error.html
`HTTPError` exposes status (`code`), response headers and a file-like error body. Catching it separately can forward an upstream error rather than replacing every non-2xx with a generic success/error JSON. `URLError` represents transport failure and has no guaranteed upstream status.
Design deduction: retain status/body/end-to-end headers; never persist sensitive body text. Map connection failures to an explicitly local gateway error. Do not automatically retry forwarded POSTs: uncertain upstream execution can duplicate work. Disable redirects for credential-bearing upstream requests unless a constrained policy validates the new origin.

### T08 ? Hop-by-hop headers must be removed
Confidence: high, normative.
Source: https://datatracker.ietf.org/doc/html/rfc9110#section-7.6.1
An intermediary removes `Connection` and every field named in that header before forwarding, plus fields whose semantics require removal/replacement (including Transfer-Encoding, Keep-Alive and Upgrade). Therefore copying every header blindly is not transparent forwarding.
Design deduction: when an HTTP client decodes upstream framing, recalculate downstream Content-Length or chunk/close framing. Never forward stale length/transfer fields. Preserve duplicate permitted headers where applicable; do not flatten arbitrary repeated headers into a dict. Fix the upstream target in configuration rather than accepting a request URL to avoid creating an open proxy.

### T09 ? Optional HTTPX streaming supports resource cleanup
Confidence: high for official API, not measured performance.
Source: https://www.python-httpx.org/async/
`AsyncClient.stream` and async iterators support streaming response content; manual `send(..., stream=True)` needs explicit `Response.aclose()`. The docs warn against creating clients in a hot loop because that loses pooling benefits. The page includes a Starlette streaming-response forwarding example with background close.
Design deduction: reuse a scoped client, close upstream on disconnect/error/finalization, and propagate cancellation. Use raw bytes when preserving content encoding; choosing a decoded iterator requires matching outgoing content headers. This can justify an optional transport dependency rather than a bespoke production server.

### T10 ? Bounded nonblocking telemetry queue
Confidence: high for stdlib semantics; design policy is an inference.
Source: https://docs.python.org/3.14/library/queue.html
`Queue(maxsize=N)` bounds item count; ordinary put can block, while `put_nowait` raises Full when capacity is exhausted. Queue supports thread synchronization.
Design deduction: callback only validates a small allowlist, normalizes numbers and enqueues a bounded record. On queue full increment a drop counter and return. A worker handles storage/export. Catch telemetry exceptions at its boundary; failures must not alter prompts, return values or model exceptions. Report dropped counts/coverage prominently. Shutdown drains with a finite timeout and exposes losses; it must not hang the application. Do not promise lossless and fail-open delivery simultaneously under bounded memory.

## Callback/gateway fixture methodology (proposed acceptance tests)

These are project test requirements inferred from T01?T10, not observed live performance:

1. Install the pinned LiteLLM test dependency and collect callback evidence from actual completion/acompletion against a local recorded-response server. Calling hook methods directly only tests collector logic, not LiteLLM dispatch.
2. Matrix: sync/async, nonstream/stream, SDK ModelResponse/dict usage, stream terminal choices=[] versus choices-bearing usage, no usage, explicit zero, None, malformed bucket, mid-stream provider error, network EOF, client cancellation, retries and fallbacks. Verify request and attempt totals independently.
3. Byte-compare gateway output with upstream for successful JSON, unknown JSON keys, 400/401/429 bodies, SSE comments, multiline data, CRLF, events split at every byte boundary, Unicode split boundaries, usage after finish_reason, explicit stream error, truncated event and upstream disconnect. Preserve status and applicable headers.
4. Inject unwritable storage, serialization errors, queue exhaustion, exporter timeout and callback exception. Model result/stream/errors must match the uninstrumented run; diagnostics must report collection loss. Assert no Authorization/API-key headers, raw kwargs, prompt text, tool arguments or response text reach stored output.
5. Use a local deterministic upstream to benchmark collector enabled/disabled at several concurrencies. Publish median/p95 and memory/drop counts with environment and schedule. This isolates instrumentation overhead, not provider speed. No overhead bound is measured yet.
6. Drain asynchronous logging before assertions with a bounded completion barrier; do not use blind sleeps or assume response return implies all background callbacks finished.

## Material additions and remaining gaps

Material additions to wave1: exact callback signatures; final-stream dispatch versus chunk hooks; late usage after finish_reason; bounded fail-open queue policy; error/body and hop-header transparency requirements; explicit production limitation for stdlib HTTP server. These warrant a build contract update.

Open leads: immutable LiteLLM version/source pin and actual dispatch fixture execution; shutdown/drain hooks by installed release; data-race behavior for callbacks shared across loops/threads; cancellation/HTTP2/proxy tests for optional transport; comparative overhead experiment. No live provider or relay experiment occurred. Starlette docs returned 502; its API is supported here only as the example on HTTPX's primary docs, not independently verified. An attempted LiteLLM streaming docs route was unavailable; source rather than guessed docs establishes current stream dispatch.

## Task update for lead

R17 done. Output knowledge/notes/R17-transport.md. No shared coordination edits. Preferred integration: supported CustomLogger first; optional mature streaming transport second; stdlib local dev/test only. No provider savings or overhead claims established.
