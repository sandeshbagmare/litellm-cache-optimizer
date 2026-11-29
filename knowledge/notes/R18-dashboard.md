# R18 ? Local dashboard, metric semantics and exports

Owner: /root/maintainer. Claimed/retrieved: 2026-11-29. Status: research complete; canonical GenAI naming cross-check R18a completed and reviewed. No product code. Lead serializes shared coordination updates.

## Evidence register

| ID | Primary-source finding | Source | Confidence / consequence |
|---|---|---|---|
| D01 | Prometheus treats each label set as an additional time series with resource cost; unbounded IDs are unsuitable labels. Counters grow and reset, gauges may decrease. | S1, S2 | High. Keep dimensionality bounded; export telemetry coverage separately. |
| D02 | Prometheus uses base time units seconds, accumulating counts conventionally end `_total`, ratios are 0?1. | S2 | High. Conversion occurs at the exporter boundary. |
| D03 | Histogram buckets/count/sum can aggregate; averaging independently computed quantiles is statistically invalid. Histogram quantiles have estimation error. | S3 | High. Do not average p95s across time buckets/workers. |
| D04 | Prometheus text exposition specifies UTF-8, final newline, HELP/TYPE declarations, label escaping, ordered cumulative histogram buckets and +Inf equal to count. OpenMetrics 1.0 and 2.0 draft are distinct formats. | S4 | High. Declare the exact supported export format; do not claim arbitrary text is OpenMetrics. |
| D05 | OTel metric data model distinguishes delta/cumulative temporality and records start/end times needed to interpret rates/restarts. Overlapping writers require identity or aggregation control. | S5 | High. Keep process/source identity internally; do not sum duplicate cumulative snapshots. |
| D06 | Current legacy OTel GenAI registry marks many conventions moved/deprecated; cache-read input is included in total input. | S6 | High for retrieved page; canonical destination/version is R18a follow-up. Avoid claiming the whole GenAI API stable. |
| D07 | Python hmac supports keyed fixed-size digests; ordinary hashing is not a privacy policy. | S7 | High API fact; using scoped secret HMAC and bounded storage below is project design. |
| D08 | JSON number syntax excludes NaN/Infinity. OWASP identifies textContent as safer than interpreting untrusted HTML. | S8, S9 | High. Unknown dashboard values are JSON null/text, never NaN or injected HTML. |
| D09 | Prometheus alerting guidance favors actionable user-visible symptoms, slack for brief fluctuations and monitoring telemetry itself. | S10 | High. Cache misses are diagnostic; sustained cost/latency/error regressions plus adequate evidence may alert. |

All sources opened through web on 2026-11-29. Existing R08-measurement.md is the measurement contract source for provider bucket semantics and coverage. This note adds aggregation/export/UI rules, not a replacement adapter.

## Proposed minimal local dashboard (project design)

Consume metadata-only JSONL from the approved callback/gateway observer; generate one self-contained static HTML dashboard plus JSON summary and Prometheus text snapshot. No charting CDN, cloud account, external scripts, default listener, or automatic upload is necessary. A browser File input permits explicit local import without fetch/CORS dependencies. If a later live server is added, bind loopback by default and document its security boundary separately. A static report can be regenerated periodically; label its generated-at timestamp and observation window clearly.

The same aggregate object must drive HTML, JSON and metric export. It contains schema/adapter version, captured provider/model/endpoint, capability/price snapshot IDs, source provenance, observation origin (live/recorded/simulation), interval start/end, sample counts, dropped/invalid/unknown counts, deduplication policy and supported metrics. A fixture report is visibly a fixture report even when mixed with imported files. Unknown provider usage cannot silently become a zero cache-hit rate.

### Main panels

1. **Coverage first:** complete observed attempts, missing usage, partial streams, failed attempts, telemetry drops and last-seen timestamp. No traffic has a distinct empty state from failed instrumentation.
2. **Token buckets:** total input, provider read, provider write by verified TTL category, ordinary input, output, and unknown counts. Response-cache hits are separate because no upstream provider call may occur. The totals retain provider/endpoint usage-format provenance.
3. **Hit metrics:** token-weighted read/input ratio only on requests where both comparable values are complete; request-hit ratio separately. Show numerator, denominator and excluded requests. A cacheable-prefix ratio is unavailable unless actual eligible prefix tokens were measured/declared with a method.
4. **Latency:** separate logical end-to-end requests from upstream attempts; first byte, first content and full completion are distinct series. Plot sample count with median/p95. Request retries/fallbacks remain visible, not hidden inside a success-only average.
5. **Cost:** decimal estimates with currency, price source, effective date and coverage. Include cache writes, storage and retries where known. No price means unknown. ?Savings? requires a matched explicit baseline; an estimated counterfactual must be labeled estimated rather than measured.
6. **Stability and findings:** counts of new exact-prefix HMACs, tool-schema changes and history mutation findings within an explicit window/scope. Link findings to local evidence without exposing prompts. This is diagnostic correlation, not a statement that a particular change caused a miss.
7. **Facts verified this run:** live confirmed, changed and unreachable source checks, plus stored source as-of dates. Changed provider semantics warn before an old expected-hit calculation is shown.

Time buckets use observed UTC event time and state interval boundaries (proposed one minute default, adjustable). Durations use monotonic measurement at capture. Out-of-order events are sorted/bucketed by event time; warn on clock skew. Do not interpolate gaps into zero traffic or join a line across unknown spans. Retention may discard old events, so retained-window aggregates are gauges, not falsely monotonic lifetime counters.

### Fingerprint and privacy boundary

Never persist prompt text, tool arguments, raw user/tenant/session IDs, API keys, authorization headers or exception bodies by default. Compute optional exact-prefix fingerprints in memory from the actual model-bound payload when available, using HMAC-SHA256 with a run/environment secret and explicit trust-domain/epoch scoping. A byte boundary/serialization version must be unambiguous. Do not sort/normalize content before computing an exact-prefix fingerprint: that would conceal the very drift being diagnosed. Any semantic/canonical comparison is a separately labeled analysis.

A fingerprint establishes equality only inside the chosen scope/representation; it is not proof of provider token-prefix equality after unknown transport transformations. HMACs preserve correlation and are not anonymous. Do not export their secret. Do not export fingerprints, arbitrary route IDs, request IDs, session IDs, trace IDs or raw model strings as metric labels. Cap local fingerprint cardinality/retention, group overflow as ?other?, and record evictions. Multi-tenant reports must isolate trust domains, even when a shared global prefix is intentionally tested. Cross-domain aggregate dashboards are operator-only and must not expose one tenant's traffic to another. R22 owns the full privacy threat model.

### Aggregation and export contract

Project-defined metric names below are proposals, not claimed OTel standard names:

- `cacheopt_attempts_total{provider,operation,status,origin}`: cumulative completed attempt count within one continuous exporter lifetime.
- `cacheopt_input_tokens_total{provider,operation,bucket,origin}`: disjoint ordinary/read/write buckets only for complete supported input accounting; output separately.
- `cacheopt_usage_unknown_total{provider,operation,reason}` and `cacheopt_telemetry_dropped_total{reason}`: explicitly counted evidence gaps.
- `cacheopt_attempt_duration_seconds` histogram with bounded provider/operation/status dimensions; first-content duration separate when actually observed.
- `cacheopt_last_observation_timestamp_seconds` gauge; dashboard computes current age.
- If export is a retained JSONL report rather than a continuous process, use documented snapshot gauges (e.g. `cacheopt_window_input_tokens`) and interval metadata. Do not append repeated cumulative exports as if each were a new delta observation.

Labels are from bounded allowlists; unknown values go to `other` with a counter, and there is a configurable series budget. Users may opt into a bounded model allowlist but arbitrary aliases must not create unlimited series. Currency/price snapshot mixing is rejected or split in JSON, never added into a meaningless money total. Provenance origin must not be filtered away accidentally: live and simulated data cannot share an aggregate presented as live.

Prometheus 0.0.4 is a reasonable small initial target, using official escaping/rules from S4; advertise `text/plain; version=0.0.4; charset=utf-8` only if implementing it. OpenMetrics requires its own declared version/terminator/validation, not a renamed extension. A native official client library is preferable if already available; otherwise tiny fixed-format output needs parser/promtool fixture verification. JSON exports `schema_version`, explicit nulls, units, origins, coverage and finite nonnegative numbers. Unknown metrics are omitted from Prometheus with accompanying unknown counters, not fabricated zeros.

## TTL inference and alerts: strict limits

A read after N minutes demonstrates an observed read for that request/context, not a universal lifetime. A miss can reflect eviction, route/model/region changes, insufficient cacheable length, different tools/prefix, missing usage or expired retention. Cache-read pricing is not necessarily evidence of retained KV/latency (R02/R08). Therefore no dashboard can infer the provider's guaranteed TTL or root cause from hit/miss timestamps alone. Show ?observed reuse after gap? with model/route/scope and exact sample method; compare to the sourced configured retention separately. Deliberate cold/TTL experiments belong in the benchmark harness and must record controls/uncertainty.

Suggested alerts are explicit project policies: incomplete usage coverage, sustained telemetry drops, changed capability evidence, sustained input-cost or latency regression in matched windows, or new stable-prefix churn. Minimum sample count/window/threshold are user configuration and displayed in the alert. Avoid a universal ?hit rate below X means broken? default; changing traffic mix makes it misleading. Include observed symptom, coverage, affected route class, local report link and a concrete investigation step. Never automatically rotate keys, warm cache or rewrite prompts from an alert.

## Failure containment and meaningful tests

Observation must not make the user's LLM call fail. Validate at capture, queue a bounded metadata event, and count drop/error reasons. Do not block token streaming on dashboard render, file locks or a metrics scrape. Never silently drop all evidence: expose health to caller/log in sanitized form. Concurrency writes need a serialized writer/atomic record boundary and process ownership; multi-process overlapping events require deduplication identifiers kept internal.

Tests should cover: empty input vs unknown coverage; explicit read=0 vs missing; partial streams/cumulative usage snapshots; retries/fallback attribution; duplicate attempts; integer overflow/negative/NaN/Infinity; malformed JSONL line and truncated final record; UTC ordering/clock skew; counter restart and retained-window gauge semantics; out-of-order capture; fingerprints changing only when byte prefix changes; HMAC scope/epoch differences; bounded label cardinality; strings containing quotes, backslashes, newlines and `</script>`; no external HTML dependencies; offline keyboard access and table alternatives; price/currency mismatch; high-volume bounded memory; all three exports agreeing on the same aggregate. Test that errors in sink/render never alter the LLM result, while drops become visible. Test TTL displays as inconclusive rather than inferred causality.

## Fresh gap sweep and leads

Meaningful new gap: old OTel GenAI pages are deprecating/moving names, so an unversioned exporter built from remembered attributes can falsely claim compatibility. R18a completed the canonical-source cross-check: current repository is `open-telemetry/semantic-conventions-genai`, with Development-status `gen_ai.client.inference.usage.*` token counters, `cache_write` replacing old `cache_creation`, and inference-specific duration metrics. See R18a-otel.md for exact raw source paths and timing/subset semantics. Gateway plus app observations must not be double-counted; select an authoritative observation layer. No need to block a project-owned JSON schema/Prometheus exporter on optional OTel support; add a versioned mapping only after current spec and installed library are pinned.

Meaningful new gap: repeated cumulative snapshots, mixed price/currency windows and retained-window counter decreases can independently falsify dashboard savings even with correct provider adapters. These tests belong in B15, not only usage-normalizer tests.

Task R18 complete for lead review; R18a delegated and completed at knowledge/notes/R18a-otel.md, with exact sourced naming and privacy/aggregation findings reviewed by parent. All numerical defaults/metric names above are proposed engineering policy, not measured outcomes or provider promises.

## Primary sources (retrieved 2026-11-29)

- S1 https://prometheus.io/docs/practices/instrumentation/ ? label cardinality, counters/gauges and timestamp metrics.
- S2 https://prometheus.io/docs/practices/naming/ ? names, units and unbounded-label caution.
- S3 https://prometheus.io/docs/practices/histograms/ ? mergeable histograms, invalid average quantiles, estimation error.
- S4 https://prometheus.io/docs/instrumenting/exposition_formats/ ? exact supported format syntax and OpenMetrics version distinction.
- S5 https://opentelemetry.io/docs/specs/otel/metrics/data-model/ ? event/stream model, temporal intervals, reset/gap and writer semantics.
- S6 https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/ ? moved GenAI convention pointers and cache read inclusion; R18a independently locates current repository.
- S7 https://docs.python.org/3/library/hmac.html ? keyed fixed-digest API. Implementation must pin the actual Python version; this moving URL currently resolves to newer docs than installed interpreter.
- S8 https://www.rfc-editor.org/rfc/rfc8259.html#section-6 ? JSON finite number grammar.
- S9 https://cheatsheetseries.owasp.org/cheatsheets/DOM_based_XSS_Prevention_Cheat_Sheet.html ? safe DOM text rendering.
- S10 https://prometheus.io/docs/practices/alerting/ ? symptom-oriented low-noise alerting and metamonitoring.
