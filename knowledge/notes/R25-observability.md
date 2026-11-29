# R25 Observability prior art and missing-technique sweep

Owner: /root/oss_agents. Claimed/read coordination: 2026-11-29. State: complete research note. All sources retrieved **2026-11-29**. No product code, dependency installation, live provider experiment or upstream test execution. Moving-main source may differ from installed releases. Lead serializes coordination changes.

## Material additions to the existing knowledge base

1. Telemetry must preserve **unknown/unavailable** usage, not convert missing counters into cache misses or zero cost. Existing observability code often defaults missing usage to zero; this is convenient for accounting UI but unsuitable evidence for an optimizer benchmark.
2. Track **telemetry completeness and dropped events** alongside cache metrics. Nonblocking bounded export can lose samples; percentages calculated without a coverage count can be misleading.
3. Keep aggregate cache-write usage and TTL-specific subcategories without counting both. Maintain unattributed remainder separately.
4. Streaming and nonstreaming must pass a parity test for cache read/write details even when the inclusive prompt total matches.
5. Isolate parsing failures by field so an unfamiliar numeric schema does not erase every other event attribute.
6. Forked application workers need explicit exporter lifecycle/reinitialization to avoid lost threads or duplicate inherited queue events.

These are design proposals arising from source observations below, not claims of measured improvements.

## OB01 LiteLLM supported logging surfaces (high confidence, direct source)

Source: https://github.com/BerriAI/litellm/blob/main/litellm/integrations/custom_logger.py

`CustomLogger` exposes distinct sync and async pre-call, post-call, stream, success and failure methods. `async_pre_request_hook` is documented in source as a transformation surface, unlike logging-only `async_log_pre_api_call`. `logs_every_failed_attempt`, `reads_original_response`, and `turn_off_message_logging` are visible class/configuration knobs. Its initializer documents redaction of message and response from StandardLoggingPayload when message logging is disabled. A source-level method existing does not prove release support or which payload was sanitized before another custom hook sees it.

Applicable pattern: collect numeric usage at terminal success and count failures separately; avoid per-chunk summation of cumulative usage. Never use a logging callback to silently mutate cache parameters. Do not serialize `kwargs` or response bodies: an allowlist is stricter than a redaction flag. Exact callback execution placement and deployment-attempt semantics are already assigned to R17; do not duplicate implementation work.

## OB02 Langfuse flexible usage and TTL write reconciliation (high confidence, direct source)

Source: https://github.com/langfuse/langfuse/blob/main/packages/shared/src/server/ingestion/types.ts
Functions/schemas: `extractUsageCounts`, `splitAnthropicCacheCreation`, `OpenAICompletionUsageSchema`, `OpenAIResponseUsageSchema`, `UsageDetails`.

Observed implementation: raw usage retains valid nonnegative integer fields, including parseable string counters; OpenAI completion and Responses schemas accept unknown top-level keys and retain eligible numeric values while normalized keys take precedence. `splitAnthropicCacheCreation` recognizes nested five-minute and one-hour cache writes, puts them in separate buckets, and retains only positive aggregate remainder to prevent charging those writes twice. Source comments explicitly explain the double-pricing issue.

Applicable pattern: preserve bounded numeric extras for forensic/reprocessing use with their raw schema names, but keep them out of automatic metrics until mapped. Add precedence/alias tests, including duplicate aggregate plus split write counters. Unlike the upstream permissive string `parseInt` conversion, a strict local benchmark should reject trailing garbage and fractional/negative/nonfinite counters rather than silently repair them. That stricter behavior is a project design choice, not a claim about upstream correctness.

Important semantic distinction: Langfuse normalization removes detailed input categories from ordinary input while exposing them separately. An exported Langfuse `input` bucket cannot be assumed to be inclusive total provider input. Preserve exporter/schema identity when importing historical traces.

## OB03 Langfuse resource and tenancy lifecycle (high confidence, direct source)

Sources:
- https://github.com/langfuse/langfuse-python/blob/main/langfuse/_client/get_client.py
- https://github.com/langfuse/langfuse-python/blob/main/langfuse/_client/resource_manager.py

Observed implementation: `get_client` scopes clients by public key and context variable; with multiple configured projects and no explicit/context project it returns a disabled tracing client, documenting prevention of cross-project leakage. The manager's `_at_fork_reinit` replaces inherited locks, recreates internal API clients and consumer threads, and recreates queues rather than duplicating parent-owned records. It deliberately does not recreate custom user-supplied HTTP clients. Comments explain forked workers lose parent threads and inherited connections can corrupt concurrent traffic.

Applicable pattern: scope a collector explicitly per repository/session rather than a process-global implicit sink. Keep in-memory numeric event export small; avoid adding Langfuse as a mandatory dependency just to obtain a queue. A collector with background workers should document shutdown/fork behavior and expose explicit flush/close.

## OB04 OpenTelemetry nonblocking batching and a source/spec gap (high confidence)

Specification: https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/trace/sdk.md
Source: https://github.com/open-telemetry/opentelemetry-python/blob/main/opentelemetry-sdk/src/opentelemetry/sdk/_shared_internal/__init__.py

The spec's `OnStart`, `OnEnding`, `OnEnd` run synchronously and should not block or throw; batching has a bounded queue, synchronized exporter invocations, scheduled/batch-size/flush triggers, and finite export deadlines except a documented synchronous-output exception.

Observed `BatchProcessor`: `emit` appends into a bounded deque, wakes the worker when due, tracks drops when full/shut down, and contains exporter exceptions in `_export`. Fork reinitialization clears the inherited queue and recreates worker state. `force_flush` in the retrieved implementation invokes blocking export and includes a TODO that timeout use still needs fixing. Therefore **do not infer enforced flush deadlines from the method argument or the specification alone**. New implementation must test its own deadline semantics.

Applicable pattern: callback does bounded numeric extraction plus nonblocking queue insertion only; exporter thread owns disk/network. Surface queue capacity, dropped-event count, exporter failure count, pending count, and collection interval so a report can state coverage. No default background HTTP service or third-party exporter is necessary.

## OB05 OpenInference streaming cache-detail parity regression (high confidence for historical fix; current helper implementation not fully verified)

Primary issue: https://github.com/Arize-ai/openinference/issues/3487
Primary fix and inspected test change: https://github.com/Arize-ai/openinference/pull/3488/files
Current source:
- https://github.com/Arize-ai/openinference/blob/main/python/instrumentation/openinference-instrumentation-anthropic/src/openinference/instrumentation/anthropic/_stream.py
- https://github.com/Arize-ai/openinference/blob/main/python/instrumentation/openinference-instrumentation-anthropic/src/openinference/instrumentation/anthropic/_wrappers.py

Issue #3487 was closed through #3488 on 2026-08-04. Maintainer/author reproduced equal inclusive prompt totals but absent streaming `llm.token_count.prompt_details.cache_read`/`.cache_write` attributes. The proposed test matrix compared stream=False, create(stream=True), messages.stream(), with read/write both present, independently zero, and both zero. These reported test results are upstream evidence, not tests run by this project.

Current `_stream.py` delegates token counts to `_get_token_counts(snapshot.usage, completion_known=...)` and contains a narrow try/except explaining why partial/delta-shaped usage must not discard previously extracted attributes. `_wrappers.py` imports the same helper. The web retriever returned an older flattened `_utils.py` lacking that helper, so the exact helper body was **not verified**; do not infer its present numerical normalization. The primary source/spec page `spec/semantic_conventions.md` returned 404 despite search indexing an older page; use current implementation or re-resolve its new location before publishing semantic-convention guarantees.

Applicable tests: parity across all transport paths; early cancellation before terminal output usage; malformed token detail does not blank valid timestamp/model/counter fields; zero is distinct from unavailable. This adds a failure mode beyond provider marker placement.

## OB06 Helicone parsing patterns and anti-patterns (high confidence for inspected code)

Sources:
- https://github.com/Helicone/helicone/blob/main/packages/cost/usage/openAIUsageProcessor.ts
- https://github.com/Helicone/helicone/blob/main/packages/cost/usage/anthropicUsageProcessor.ts

OpenAI `consolidateStreamData` searches backward for the last Responses `response.usage` event or Chat Completions usage chunk; it does not add all cumulative chunks. Its extractor handles both prompt/input token aliases, cache reads, gateway write details, modalities, and cost. Anthropic `consolidateStreamUsage` merges message_start usage with later message_delta fields. Missing/unrecognized data returns zero counters in these extractors. The OpenAI parser uses a numerical heuristic (`cached > prompt`) to distinguish an exclusive convention and assumes an unknown write TTL is the common five-minute category. These are observed implementation heuristics, **not recommendations or verified provider truths**.

Do not copy those two assumptions into a provider-agnostic benchmark. Exclusive usage can have cache reads smaller than ordinary input, making a magnitude comparison ambiguous. Unknown TTL should remain unknown cost rather than silently priced. Our measurements should require an explicit schema basis and return unavailable fields plus blockers for unrecognized shapes. Primary tests at guessed `packages/cost/usage/openAIUsageProcessor.test.ts` returned 404; this note does not claim Helicone lacks tests.

## Suggested minimal project event contract (proposal)

- schema_version, capture_surface, provider/model/deployment alias, usage_schema, logical_request_id, attempt_id, flow_id, timestamp, duration_seconds; identifiers are locally generated or privacy-scoped.
- numeric optional ordinary_input, inclusive_input_total, cache_read, cache_write, split_write_by_ttl, output; no automatic zero for absent values.
- response_cache_hit separately from provider cache reads; terminal/partial/cancelled status and reason.
- raw_numeric_usage bounded by field count/depth/name/value lengths; unknown mappings flagged, never treated as cache misses.
- collector health summary: captured/dropped/parse_failed/export_failed/pending; denominator includes coverage rather than implying all application calls were observed.
- no prompts, generated text, raw tools, arbitrary kwargs, raw tenant/user identity, API keys or request headers.

## Tests to transfer, not extra dependencies to adopt

1. Identical usage via sync, async, both streaming shapes produces identical normalized input/cache buckets.
2. Zero cache read is a miss observation; absent cache read is unknown; truncated stream remains partial.
3. Aggregate writes + per-TTL writes reconcile without duplication and reject totals below known component sums.
4. Unknown numeric schema retained, unknown strings and secret-looking fields excluded, no magnitude heuristic.
5. Queue saturation never blocks inference; drops counted; export failure never changes provider result; flush behavior bounded and tested.
6. Concurrent callbacks preserve attribution; multi-process/fork does not duplicate parent queue; shutdown reports unsent events.
7. Existing callbacks remain registered; collector does not mutate messages, tools, kwargs or response object.

## Open leads and saturation result

Material new findings exist: telemetry coverage metrics, unpriced unknown TTLs, exporter shutdown guarantees, stream parity and project scoping. This track therefore **does not establish saturation**.

- L25-01: pin and inspect current OpenInference `_get_token_counts` helper because retrieved file versions disagreed. Medium priority, do not use unverified body.
- L25-02: unknown usage-schema import should require explicit normalization basis; an implementation test closes this design lead without adding a backend dependency.
- L25-03: broader third-party dashboard adapters can be deferred; emitted numeric JSONL plus documented schema is a smaller interoperability boundary.

Completion update: R25 ready for lead review; source-backed prior art for LiteLLM, Langfuse, OpenInference/Phoenix-compatible traces, OTel and Helicone. No provider performance claims accepted.
