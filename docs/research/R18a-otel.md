# R18a ? Current OpenTelemetry GenAI metrics and privacy boundaries

Owner: /root/maintainer/otel_source. Claimed and completed: 2026-11-29. Research-only, no product code. All sources retrieved through the web tool on 2026-11-29. Shared coordination updates belong to the lead.

## Findings

1. **High confidence, source location correction:** The previous OpenTelemetry semconv GenAI metrics page explicitly states it moved and is no longer maintained there [S1]. Its canonical link is `open-telemetry/semantic-conventions-genai`, not the guessed `semantic-conventions-gen-ai` (the latter returned 404). The new repo README calls itself the GenAI conventions repository and its schema URL section is still TODO [S2]. Do not advertise a stable schema URL that was not retrieved.
2. **High confidence, current source not stable contract:** The current repository's metrics, client-inference and token-metrics Markdown all mark status **Development** [S3,S4,S5]. Any exporter mapping must pin a checked source revision/snapshot and record its as-of date; do not call a mapping permanent or universally supported by all backends.
3. **High confidence, exact metric names:** Current token-consumption instruments are monotonic counters `gen_ai.client.inference.usage.input_tokens`, `.output_tokens`, `.cache_read.input_tokens`, `.cache_write.input_tokens`, and `.reasoning.output_tokens` [S3]. Unit is `{token}`. Cache read and write counters are subsets of inclusive input; reasoning is subset of output. The corresponding current span attribute is `gen_ai.usage.cache_write.input_tokens`, whereas the old moved registry used `cache_creation` [S6,S7]. Do not add subsets to already inclusive totals.
4. **High confidence, totals vs distribution:** Current source separates usage counters (consumption/spending rate/cost proxy) from per-operation `.operation.input_tokens` / `.operation.output_tokens` histograms (percentiles and outliers). The latter are not to be used for total usage/cost. It warns against unfiltered token aggregation across agent, gateway and inference spans and says to group/filter services and operations [S3]. The dashboard needs an authoritative observation layer; gateway+app reporting must not double-count the same request.
5. **High confidence, missing usage:** Current usage-counter definition records known strictly positive modality contributions, includes successful and failed inference operations, and uses `gen_ai.token.modality=unknown` when modality cannot be determined [S3]. Preserve unknowns in the plugin's own JSON event schema; do not fabricate zeros for unknown provider fields. OTel counters alone cannot encode complete observation coverage, so the dashboard should keep separate observed/missing counters (project design).
6. **High confidence, latency semantics:** For inference use `gen_ai.client.inference.duration`, not the generic `gen_ai.client.operation.duration` which says it SHOULD NOT be reported for inference [S4,S5]. Streaming `gen_ai.client.inference.time_to_first_chunk` is a histogram in seconds, measured from logical operation start before authentication/first attempt and including retry backoff; it MUST NOT be reported if no chunk arrived [S4]. A chunk metric must not be relabeled first content/token: separate application-specific first-content timing if available.
7. **High confidence, privacy:** Current client-inference source warns that messages, prompt variables, system instructions and tool definitions may contain sensitive content; even content-reference URIs can expose tenant/object/bucket metadata, and signed credentials in URIs are not recommended [S4]. A metadata-only default must exclude all of those content and reference fields (project design consistent with warnings). Current source says provider.name is the instrumentation's best knowledge and can differ from actual upstream through a proxy [S5,S6]; don't assert backend identity from OpenAI-compatible wire shape.
8. **High confidence, dimensions:** Current token-counter attributes include operation name, provider, modality, model where available and low-cardinality error type; model/provider/operation attributes are Development [S3,S6]. Prometheus cardinality policy is a separate research task; never place prompt fingerprints, tenant IDs, conversation IDs or full URLs on every metric merely because a span convention can carry them (project recommendation).

## Minimal exporter recommendation (design, not external fact)

The package's versioned JSONL metadata event schema remains authoritative. Optional OTel/Prometheus exporters map that schema through an explicitly selected, sourced convention snapshot. Default dashboard dimensions are provider, deployment/model, endpoint type and outcome, with bounded allowlists and clear unknown values. Counters for usage and observed/missing coverage support ratios; histograms carry timings. Keep request logical latency, attempt latency and first-content distinct. Do not bundle an OTel SDK solely for name compatibility before product requirements justify it. If generic exporter files use project metric names, label them as project metrics rather than claiming OTel conformance.

## Suggested tests

- Inclusive input is not incremented again by read/write subsets.
- Gateway/app duplicate observation is counted once at selected authoritative layer.
- Missing usage and missing first chunk do not become zero samples.
- Failed attempts with known usage count in spend; failed unknown usage remains flagged.
- No prompt/system/tool/tenant/secret/reference URI fields appear in default output.
- Metric naming map carries source snapshot and date; moved old names fail parity tests.

## Sources

- S1 https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-metrics/ ? moved/unmaintained page and canonical repository link.
- S2 https://github.com/open-telemetry/semantic-conventions-genai ? README, canonical repository and schema TODO.
- S3 https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-token-metrics.md ? exact current token counters, subset semantics, distribution separation, aggregation warnings.
- S4 https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/client-inference.md ? current inference metrics, timing and privacy warnings.
- S5 https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-metrics.md ? status, generic-vs-inference operation metric distinction.
- S6 https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/model/gen-ai/registry.yaml ? current exact cache_write attribute and provider-discriminator guidance.
- S7 https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/ ? moved/deprecated old cache_creation attribute and historical semantics; use as migration evidence only.

## Completion summary / leads

No provider API experiments. All source `main` URLs are mutable; final implementation should record an immutable source revision or accepted snapshot. Lead should log this material new discovery (OTel metric names changed/moved) and avoid claiming saturated research before integrating it. No unresolved factual conflict: old source says moved, new current source wins.
