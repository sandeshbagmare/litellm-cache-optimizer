# F10 Dashboard final fresh sweep

Owner: /root/final_dash. Claimed and completed: **2026-11-29**. State: in review. Scope: final bounded primary-source check of aggregation, alerts, export formats and privacy after R18/R18a/R25/R22. No product code, provider calls, dashboard execution, exporter parser test or measured overhead. Lead serializes TASKS/LOG/index updates.

## Result

**No material new correction or missing applicable dashboard technique found within this bounded scope.** Fresh retrieval corroborates the existing rules: a selected authoritative observation layer; bounded label cardinality; cache-read/write subsets not extra input; missing-usage coverage; aggregation from underlying observations rather than averaged quantiles; snapshot gauges rather than decreasing counters; symptom-based alerts; scoped pseudonymous drill-down; and safe rendering of untrusted metadata. This is one scoped sweep, not a claim of global saturation or completed runtime verification.

Read AGENTS.md, STATUS.md, TASKS.md, knowledge index and all four assigned notes. The first console read hit Windows output encoding/truncation; retried the relevant content with UTF-8. All primary sources below were opened directly through the web tool on 2026-11-29. Retrieval/assessment time is known; source-origin freshness beyond the tool's displayed metadata is unknown. Moving-main sources need a pinned accepted snapshot for an exporter compatibility claim.

## Independently rechecked evidence

| ID | Source and exact locator | Scoped finding | Confidence / disposition |
|---|---|---|---|
| FD01 | https://prometheus.io/docs/practices/instrumentation/ ? Do not overuse labels; Counter vs. gauge; Timestamps, not time since | Every label set adds a time series. Counters increase/reset; gauges can fall. Export last-event timestamps rather than an aging value requiring continuous updates. | High for documented Prometheus conventions. Corroborates R18 bounded allowlists, snapshot gauges and last-seen timestamp. Numeric cardinality examples are guidance, not a universal product hard limit. |
| FD02 | https://prometheus.io/docs/practices/histograms/ ? Overview, especially the contrast between precalculated quantiles and aggregatable distributions | Precomputed quantiles cannot be aggregated across workers; histograms preserve an aggregatable distribution. | High. Corroborates no averaged p95 and sample-count/time-window display. Raw-event retained-window percentiles are a separate local calculation. |
| FD03 | https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-token-metrics.md ? How to aggregate token usage; Inference token metrics; usage.input_tokens | Current Development conventions distinguish usage counters from per-operation distributions. Cache-read/write counters are subsets of input, and duplicate gateway/inference/agent layers must be filtered/grouped. Known failed-operation usage can contribute. | High for retrieved source, not stable API. Corroborates R18a and R25; never sum an app callback and gateway observation as independent consumption. |
| FD04 | https://prometheus.io/docs/practices/alerting/ ? introductory summary | Alerts should identify actionable symptoms with useful consoles for investigation. | High. Corroborates evidence-coverage/drop and matched cost/latency regression alerts; cache misses alone are not an asserted expiry diagnosis. |
| FD05 | https://prometheus.io/docs/instrumenting/exposition_formats/ ? Prometheus Text Format, Details, HTTP Content-Type requirements | Text format specifies UTF-8 and final newline, HELP/TYPE and escaping rules. A served metrics endpoint must use the declared supported media type; current docs say Prometheus 3.0 rejects unsupported/missing media types. | High. Existing R18 already requires an exact supported format and content type, so no new contract. Use file-export format metadata separately from HTTP serving. |
| FD06 | https://prometheus.io/docs/specs/om/open_metrics_spec_2_0/ ? title and metadata | The fetched 2.0 specification labels itself Experimental, version 2.0.0-rc1, October 2026. The exposition page still calls it draft. | High about retrieved metadata. No conflict requiring design reversal: R18 correctly avoids conflating 0.0.4, OpenMetrics 1.0 and experimental 2.0. Prefer the precise Experimental/rc1 descriptor if documenting 2.0 status. |
| FD07 | https://cheatsheetseries.owasp.org/cheatsheets/DOM_based_XSS_Prevention_Cheat_Sheet.html ? Rule 6, Rule 7 and Guidelines 1/4 | Treat untrusted content as display text; use safe DOM text properties rather than HTML interpretation or eval. | High. Corroborates dashboard textContent/escaping and no executable use of imported provider strings. Does not prove an implementation safe without injected-content tests. |
| FD08 | https://opentelemetry.io/docs/specs/otel/error-handling/ ? Basic principles, Guidance, Self-diagnostics | Runtime telemetry failures must be contained; initialization may fail fast. Suppressed errors need diagnostics, and arbitrary object string conversion can itself fail. | High as specification guidance. Corroborates R22 bounded extraction, no blanket object serialization and health counters independent of the failed sink. Does not establish this package's overhead or OTel conformance. |

## Design boundaries retained, not new facts

The following remain project choices/inferences already recorded in the assigned notes: sum comparable token numerators/denominators with explicit exclusions; do not combine currencies or price snapshots; use keyed, scoped fingerprints and keep them outside metric labels; distinguish all origins (live/recorded/simulation); keep provider cache and response-cache events separate; show unknowns instead of zero; and avoid causally attributing misses to TTL expiry without a controlled experiment. The sources above support the general monitoring boundaries; exact provider TTL/pricing/usage mappings still require their own registry claims and live checks.

The user's per-user/tenant/prompt drill-down requirement does not require unbounded Prometheus labels. R18/R22 already place bounded local correlation behind the appropriate trust boundary, while standard metric exports remain low-cardinality. Privacy-safe IDs are not anonymous and do not create authorization. No new backend dependency is justified by this sweep.

## Existing implementation tests that remain necessary

These are preexisting acceptance checks restated for handoff, not executed results:

- Same aggregate drives JSON/HTML/metric output; missing values, no traffic and partial coverage are distinct.
- Cache subsets are not double-counted and app+gateway duplicates are filtered at the selected observation layer.
- Retention eviction cannot make an exported monotonic lifetime counter decrease; snapshot gauges carry interval metadata.
- Unknown provider/usage and malformed records do not crash rendering; failed parser/sink remains visible in health.
- Repeated cumulative stream snapshots do not multiply usage. Percentiles use raw observations or valid merged histograms.
- Labels cannot grow from fingerprints, arbitrary route aliases, tenant IDs or attacker-supplied models; overflow is visible.
- Imported metadata containing HTML/script/quotes/newlines cannot execute or break JSON and exposition escaping.
- Metric parser/content-type tests validate the exact advertised format. No unchecked OpenMetrics/OTel conformity claim.
- TTL-pattern alert says observed gap/correlation and configured policy, not proven expiry. Missing usage never becomes a miss.

## Open work and task update

No new research lead is opened. Existing release/source pinning, actual provider recordings, overhead measurement, ACL checks and runtime dashboard/exporter fault tests remain open under their existing owners. Source availability/freshness is not experimental cache proof.

Suggested board row: F10 | Final dashboard aggregation/export/privacy sweep | /root/final_dash | in review | R18,R18a,R25,R22 | knowledge/notes/F10-dashboard.md.
Suggested log: 2026-11-29 /root/final_dash independently reopened eight primary surfaces; no material delta within bounded dashboard scope; retained unexecuted implementation checks and live-measurement blockers.
