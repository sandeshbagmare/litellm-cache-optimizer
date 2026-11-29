# Technique playbook

These are scoped procedures and review candidates, not guarantees of cache hits or application equivalence.

## T_STATIC_PREFIX

### Preserve a stable prefix

Depends on: [OPENAI_PREFIX](claims.md#openai_prefix), [ANTHROPIC_ORDER](claims.md#anthropic_order), [REGRESSION_BOUNDARY](claims.md#regression_boundary), [QUALITY_INDEPENDENCE](claims.md#quality_independence).

1. Identify exact model/API/deployment and the application capture boundary.
2. Inspect ordered tools, roles, examples, context and history without importing target code.
3. Classify source findings as hypotheses and obtain explicit runtime evidence where needed.
4. Review any volatile-content relocation for semantics and evaluate quality.
5. Preserve exact prefix bytes in a declared baseline.

Worked example: Shared policy -> session material -> latest question is a review proposal, not proof of semantic equivalence.

Failure modes and review limits:

- Moving roles can change priority.
- Caller kwargs do not establish wire bytes.

## T_EXPLICIT_BOUNDARIES

### Place supported cache endpoints

Depends on: [OPENAI_MARKERS](claims.md#openai_markers), [OPENAI_MODES](claims.md#openai_modes), [ANTHROPIC_MARKERS](claims.md#anthropic_markers), [BEDROCK_MARKER](claims.md#bedrock_marker), [BEDROCK_CUMULATIVE_MINIMUM](claims.md#bedrock_cumulative_minimum).

1. Resolve marker dialect and model/API eligibility.
2. Count tool, root and content markers.
3. Measure cumulative prefix length with an appropriate tokenizer.
4. Propose a stable-content endpoint without automatic padding or wording reduction.
5. After acceptance, inspect actual payload and cold/warm usage.

Worked example: Responses input_text uses prompt_cache_breakpoint={mode: explicit}; Claude uses cache_control={type: ephemeral}.

Failure modes and review limits:

- Shapes are not interchangeable.
- Below-floor prefixes may miss.
- Native OpenAI explicit mode without markers does not cache; verify other provider/API mode semantics separately.

## T_TTL_ECONOMICS

### Cost retention and warming

Depends on: [OPENAI_TTL](claims.md#openai_ttl), [OPENAI_USAGE](claims.md#openai_usage), [ANTHROPIC_TTL_ORDER](claims.md#anthropic_ttl_order), [GEMINI_GENERATE_CONTENT](claims.md#gemini_generate_content), [AZURE_USAGE](claims.md#azure_usage).

1. Check the exact API lifetime options.
2. Estimate reuse intervals and include cold writes, creation and storage.
3. Order mixed TTLs according to provider rules.
4. Offer warming as a separately billed experiment.
5. Compare full cost with dated prices and disclose missing rates.

Worked example: Responses 12h writes are a different cost category from 30m; Chat request-level support is only 30m.

Failure modes and review limits:

- More cached reads can still cost more.
- TTL does not guarantee lower latency.

## T_KEYS

### Use provider-specific stable keys

Depends on: [OPENAI_KEY_SCOPE](claims.md#openai_key_scope), [XAI_KEYS](claims.md#xai_keys), [MISTRAL_KEY](claims.md#mistral_key), [FIREWORKS_ISOLATION](claims.md#fireworks_isolation), [DEEPSEEK_CONTROLS](claims.md#deepseek_controls).

1. Classify keys as routing, accounting, isolation or unsupported.
2. Choose stable permitted-reuse groups without sensitive identifiers.
3. Use deterministic sharding only where provider evidence and workload support it.
4. Keep local fingerprints separate from provider keys.
5. Verify payload and observed cache counts.

Worked example: Flag a fresh random UUID per request for review; do not replace it before reviewing tenant scope.

Failure modes and review limits:

- Affinity is not authorization.
- Ignored options cannot produce verified improvement.

## T_OBJECT_CACHES

### Manage scoped explicit objects

Depends on: [GEMINI_GENERATE_CONTENT](claims.md#gemini_generate_content), [GEMINI_RESOURCE_SCOPE](claims.md#gemini_resource_scope), [GEMINI_INTERACTIONS](claims.md#gemini_interactions).

1. Separate implicit-only APIs from explicit-object support.
2. Bind references to creation model and authorized account/project/location.
3. Preserve immutable content; create a new object for changes.
4. Account expiry updates, cleanup and storage.
5. Verify converted request order and usage.

Worked example: GenerateContent may reference cached_content=cache.name; Interactions cannot inherit that plan.

Failure modes and review limits:

- Expired or mismatched models fail.
- Cache IDs do not replace user permissions.

## T_USAGE_NORMALIZATION

### Normalize by native usage schema

Depends on: [OPENAI_USAGE](claims.md#openai_usage), [ANTHROPIC_USAGE](claims.md#anthropic_usage), [GEMINI_USAGE](claims.md#gemini_usage), [BEDROCK_USAGE](claims.md#bedrock_usage), [DEEPSEEK_USAGE](claims.md#deepseek_usage), [XAI_USAGE](claims.md#xai_usage), [TOGETHER_USAGE](claims.md#together_usage).

1. Record provider/API and native versus LiteLLM-normalized basis.
2. Validate nonnegative integer fields without coercing missing values to zero.
3. Retain read/write/TTL partitions and provider totals.
4. Subtract only from documented inclusive totals; add disjoint buckets exactly once.
5. Mark impossible or unsupported accounting unavailable.

Worked example: Synthetic native Claude ordinary=50/read=100/write=20 gives effective input=170; inclusive Responses 170/read=100/write=20 gives ordinary=50.

Failure modes and review limits:

- Double counting inclusive totals.
- Missing usage is not a miss.
- Thoughts/tool fees may require separate prices.

## T_CALLBACK_OBSERVER

### Observe calls and attempts safely

Depends on: [LITELLM_CALLBACKS](claims.md#litellm_callbacks), [TELEMETRY_EXCLUSIONS](claims.md#telemetry_exclusions), [TELEMETRY_FAILURES](claims.md#telemetry_failures), [OBSERVATION_CUMULATIVE](claims.md#observation_cumulative).

1. Bundled adapter status: final logical requests only; deployment-attempt hooks are no-ops and batch-line collection is unsupported. The broader observation steps below require a separately tested integration.
2. Verify installed callback signatures.
3. Append an observer while preserving current callbacks.
4. Track final numeric usage and logical request versus deployment attempts separately.
5. Allowlist metadata; never serialize arbitrary kwargs or responses.
6. Expose drops/parser/sink failures and preserve application behavior.
7. Exercise actual sync/async/stream/retry/fallback fixture paths.

Worked example: One logical request with two fallback attempts has one outcome and two potentially billed attempts.

Failure modes and review limits:

- Direct hook invocation does not prove dispatch.
- Final snapshots plus deltas can double-count.
- Hidden telemetry drops bias reports.

## T_STREAM_OBSERVATION

### Preserve streams and count once

Depends on: [SSE_FRAMING](claims.md#sse_framing), [OBSERVATION_CUMULATIVE](claims.md#observation_cumulative), [LITELLM_CALLBACKS](claims.md#litellm_callbacks), [TELEMETRY_FAILURES](claims.md#telemetry_failures).

1. Parse bounded UTF-8 events independently of network chunks.
2. Extract only recognized numeric usage.
3. Replace cumulative snapshots rather than summing.
4. Keep EOF/errors and usage completeness distinct.
5. Report partial coverage without altering forwarded content.

Worked example: Synthetic cumulative outputs 2,5,5 produce final 5, not 12.

Failure modes and review limits:

- finish_reason may precede usage.
- Malformed EOF is not a zero-token success.

## T_RESPONSE_SEPARATION

### Separate response and prefix caches

Depends on: [LITELLM_RESPONSE_CACHE](claims.md#litellm_response_cache), [OPENAI_PREFIX](claims.md#openai_prefix).

1. Label locally served responses independently.
2. Disclose their count and exclude them from provider-cache measurement.
3. Keep semantic reuse outside transparent prefix changes.
4. Control response caching during provider benchmarks.

Worked example: A Redis-served response is a response-cache hit, not provider cached_tokens.

Failure modes and review limits:

- Local latency is not provider speedup.
- Semantic reuse can change correctness.

## T_PREFIX_REGRESSION

### Check exact declared prefix

Depends on: [REGRESSION_BOUNDARY](claims.md#regression_boundary), [REGRESSION_HMAC](claims.md#regression_hmac), [REGRESSION_ASSERTIONS](claims.md#regression_assertions), [TELEMETRY_EXCLUSIONS](claims.md#telemetry_exclusions).

1. Declare rendered bytes, outgoing body or structured comparison.
2. Bind fingerprints to version/boundary/scope/key ID.
3. Use secret HMAC and unambiguous framing without exporting the key.
4. Preserve whitespace, Unicode and order.
5. Raise explicit sanitized failures under Python optimization.
6. Test one-space, line-ending and tool-order mutations.

Worked example: A trailing-space change inside the synthetic stable boundary fails; an excluded dynamic suffix can vary.

Failure modes and review limits:

- Canonical JSON is not exact HTTP bytes.
- Fingerprint equality does not guarantee provider residency.

## T_BASELINES

### Separate checking from approval

Depends on: [REGRESSION_SNAPSHOTS](claims.md#regression_snapshots), [REGRESSION_ASSERTIONS](claims.md#regression_assertions), [QUALITY_INDEPENDENCE](claims.md#quality_independence).

1. Adopt existing repository test/review conventions.
2. Fail read-only checks for missing or mismatched baselines.
3. Generate separate candidates and sanitized summaries.
4. Prevent normal apply/check from blessing changed expectations.
5. Use actual repository review controls; do not claim a flag identifies humans.

Worked example: A missing baseline fails instead of creating a passing expectation.

Failure modes and review limits:

- Automatic updates hide regressions.
- Better cache counts cannot approve worse quality.

## T_QUALITY

### Evaluate application quality separately

Depends on: [QUALITY_INDEPENDENCE](claims.md#quality_independence), [QUALITY_PAIRED](claims.md#quality_paired), [REGRESSION_ASSERTIONS](claims.md#regression_assertions).

1. Freeze representative cases and thresholds before changes.
2. Check tool permissions, structured outcomes and side effects deterministically where possible.
3. Pair cases by corpus, initial state and repeat.
4. Calibrate optional judges and preserve unknown verdicts.
5. Report quality, prefix and cache gates separately.

Worked example: A refund-once fixture must still perform one authorized refund even if cached usage improves.

Failure modes and review limits:

- Exact text can reject valid answers.
- Mock outputs do not prove live quality.
- Missing graders are unevaluated.

## T_MEASUREMENT

### Measure reproducibly and label evidence

Depends on: [QUALITY_PAIRED](claims.md#quality_paired), [OPENAI_USAGE](claims.md#openai_usage), [ANTHROPIC_USAGE](claims.md#anthropic_usage), [GEMINI_USAGE](claims.md#gemini_usage), [LITELLM_RESPONSE_CACHE](claims.md#litellm_response_cache).

1. Declare workload, sampling unit, API/model/tier and dated prices.
2. Keep cold establishment and warm reads, including paid failed attempts.
3. Pair conditions and disclose order/errors/missing observations.
4. Compute source-specific buckets and show coverage.
5. Label simulations, recordings and live calls separately.
6. Publish safe numeric records and exact method; leave unsupported savings unavailable.

Worked example: Synthetic inclusive input=1000/read=600 gives read-token fraction 0.6, not proof of money or latency savings.

Failure modes and review limits:

- Selective warm-only samples distort comparisons.
- Correlated turns are not independent trials.

## T_WRAPPERS

### Verify wrapper passthrough

Depends on: [LITELLM_INJECTION](claims.md#litellm_injection), [LITELLM_CALLBACKS](claims.md#litellm_callbacks), [OPENAI_MARKERS](claims.md#openai_markers), [ANTHROPIC_MARKERS](claims.md#anthropic_markers), [AZURE_OPTIONS](claims.md#azure_options).

1. Trace direct/Router/proxy/wrapper paths and resolved deployment identity.
2. Inspect signatures and allowlists without running target application code.
3. Prefer existing terminal deployment configuration.
4. Capture actual outgoing payloads in transport tests.
5. Only then propose a supported minimal adapter or extension.

Worked example: Accepting cache_control_injection_points at a caller is not proof the provider receives a supported marker.

Failure modes and review limits:

- API-shape compatibility is not cache compatibility.
- Wrappers can strip or ignore controls.
- A closed issue or merged upstream fix does not establish that the installed release preserves request order or controls.

## T_APPEND_ONLY

### Preserve append-only history

Depends on: [APPEND_ONLY_CONTEXT](claims.md#append_only_context), [REGRESSION_BOUNDARY](claims.md#regression_boundary), [QUALITY_INDEPENDENCE](claims.md#quality_independence).

1. Locate every mutation, truncation, summarization and retry reconstruction of history.
2. Capture ordered context at a declared safe boundary.
3. Prefer appending new turns over editing already-sent turns where behavior permits.
4. Review changes to preserve reasoning/tool history and validate quality.
5. Assert exact prefix and permitted effects in existing tests.

Worked example: A new tool result is appended; the earlier result is not shortened after it has already been sent.

Failure modes and review limits:

- Rewriting old turns can reset reuse and reasoning.
- Append-only policy cannot override context limits or application correctness.

## T_VOLATILITY_LAYERS

### Order volatility layers with review

Depends on: [OPENAI_PREFIX](claims.md#openai_prefix), [ANTHROPIC_ORDER](claims.md#anthropic_order), [APPEND_ONLY_CONTEXT](claims.md#append_only_context), [QUALITY_INDEPENDENCE](claims.md#quality_independence).

1. Identify global, tenant, session and per-call material with actual change observations.
2. Keep scope and role priority explicit.
3. Propose stable-first layering without rewriting instruction wording.
4. Treat relocation as review-required and evaluate representative outcomes.

Worked example: A shared policy stays stable while a current timestamp is proposed as later same-priority content.

Failure modes and review limits:

- Role changes can alter meaning.
- Semi-static user information cannot be shared outside its trust domain.

## T_STABLE_TOOLS

### Keep stable tools while controlling callable subsets

Depends on: [TOOL_STABILITY](claims.md#tool_stability), [LITELLM_CALLBACKS](claims.md#litellm_callbacks), [QUALITY_INDEPENDENCE](claims.md#quality_independence).

1. Capture tool names, order, schemas and permissions at the provider-bound boundary.
2. Flag reorderings and per-turn deletions.
3. Where supported, propose fixed definitions with none/allowed_tools controls.
4. Test that prohibited tools remain unavailable and serialized prefix stays stable.

Worked example: Retain weather/search definitions while allowing only weather for one turn.

Failure modes and review limits:

- Stable definitions do not authorize tool use.
- Other providers can have different tool-choice cache effects.

## T_SERIALIZATION

### Stabilize construction without masking drift

Depends on: [REGRESSION_BOUNDARY](claims.md#regression_boundary), [REGRESSION_HMAC](claims.md#regression_hmac), [AST_BYTE_COORDINATES](claims.md#ast_byte_coordinates).

1. Locate nondeterministic mapping/list construction, whitespace and encoding changes.
2. Distinguish a proposed deterministic builder from exact-byte measurement.
3. Do not automatically sort tool/example/RAG lists because order may matter.
4. Review canonical serialization at construction and snapshot actual declared bytes separately.

Worked example: A deterministic schema builder may be reviewed; the regression fingerprint still captures actual bytes without sorting them.

Failure modes and review limits:

- Canonical snapshots can hide real wire changes.
- AST byte columns are not character indices.

## T_COMPACTION

### Evaluate compaction as a cache and quality tradeoff

Depends on: [APPEND_ONLY_CONTEXT](claims.md#append_only_context), [QUALITY_INDEPENDENCE](claims.md#quality_independence), [OPENAI_USAGE](claims.md#openai_usage), [BENCHMARK_CROSS_CONTAMINATION](claims.md#benchmark_cross_contamination).

1. Record current context size, future reuse and actual read/write/output prices.
2. Measure total future cost after the changed prefix, not hit ratio alone.
3. Preserve stable instructions where supported and evaluate retained task state.
4. Review the proposed summary and run paired quality/cache trials.

Worked example: A shorter summary can reduce total input while temporarily lowering cache hits; report both effects.

Failure modes and review limits:

- Prefix invalidation may dominate early savings.
- Shorter text does not prove preserved evidence or reasoning.

## T_RETRIES_FALLBACKS

### Keep retries and fallbacks observable

Depends on: [LITELLM_CALLBACKS](claims.md#litellm_callbacks), [LITELLM_RESPONSE_CACHE](claims.md#litellm_response_cache), [LITELLM_CALLBACK_EXCLUSIONS](claims.md#litellm_callback_exclusions), [OPENAI_PREFIX](claims.md#openai_prefix).

1. Trace logical requests through retries, fallbacks, provider/model changes and wrappers.
2. Preserve reusable content and stable request construction when permitted.
3. Record each attempt and avoid charging request-level final usage twice.
4. Do not add automatic paid POST retries after uncertain completion.
5. Expose excluded/unobserved traffic separately.

Worked example: One final successful answer can include multiple billable attempts and different cache domains.

Failure modes and review limits:

- Retries may duplicate external effects.
- Different models/providers do not share one guaranteed cache.
- The bundled request-level adapter does not establish per-attempt billed usage.

## T_TENANT_PRIVACY

### Respect reuse and observation trust domains

Depends on: [FIREWORKS_ISOLATION](claims.md#fireworks_isolation), [XAI_KEYS](claims.md#xai_keys), [REGRESSION_HMAC](claims.md#regression_hmac), [TELEMETRY_EXCLUSIONS](claims.md#telemetry_exclusions).

1. Define tenant authorization separately from provider affinity/accounting keys.
2. Allow sharing only for intentionally shared material.
3. Use scoped keyed local fingerprints and keep secrets private.
4. Isolate reports and prevent cross-tenant probing through exposed hit metadata.
5. Review resource names, logs, browser report controls and metric labels.

Worked example: Two tenants may share a public policy while private retrieved documents remain authorization-scoped.

Failure modes and review limits:

- Affinity is not isolation.
- Pseudonyms preserve correlation and are not anonymous.

## T_ALERTS

### Alert on actionable regressions and observer health

Depends on: [ACTIONABLE_ALERTS](claims.md#actionable_alerts), [TELEMETRY_FAILURES](claims.md#telemetry_failures), [QUALITY_PAIRED](claims.md#quality_paired), [NORMALIZED_COUNTER_PRESENCE](claims.md#normalized_counter_presence).

1. Show usage provenance and observer coverage before ratios.
2. Use operator-declared sample/window/threshold policy.
3. Alert on sustained cost, latency, correctness or observation failures with evidence.
4. Keep a cache miss as diagnostic unless an actionable symptom is established.

Worked example: A sink failure triggers an observation-health warning rather than reporting perfect cache performance from missing traffic.

Failure modes and review limits:

- Small or selective samples cause noise.
- A normalized zero may not be native observed zero.

## T_RUNTIME_REFRESH

### Reverify all applicable facts at runtime

Depends on: [SOURCE_ORIGIN_FRESHNESS](claims.md#source_origin_freshness), [EVIDENCE_DEPENDENCY_COVERAGE](claims.md#evidence_dependency_coverage), [EVIDENCE_ANCHORS](claims.md#evidence_anchors), [EVIDENCE_SCHEMA_LIMIT](claims.md#evidence_schema_limit), [CONDITIONAL_REFRESH](claims.md#conditional_refresh).

1. Resolve direct and transitive applicable claim IDs before assessment.
2. Record retrieval method, assessment time, source date/revision/digest and freshness when known.
3. Locate exact API/model evidence and semantically assess it; valid URLs/check strings alone cannot confirm.
4. Give every applicable claim an outcome, including not-attempted and unreachable.
5. Use stored facts only with visible unverified/stale warnings; update successful refresh only after the required assessment closes.

Worked example: A 304 or matching digest records representation status while last_successful_refresh remains unchanged until semantic review is complete.

Failure modes and review limits:

- Search snapshots are not origin validation.
- Dependency omissions can make a partial check appear complete.

## T_NATIVE_PRESENCE

### Preserve native and normalized evidence boundaries

Depends on: [NORMALIZED_COUNTER_PRESENCE](claims.md#normalized_counter_presence), [SDK_FIELD_PRESENCE](claims.md#sdk_field_presence), [ANTHROPIC_USAGE](claims.md#anthropic_usage), [BEDROCK_USAGE](claims.md#bedrock_usage).

1. Label raw-wire, provider-SDK, LiteLLM-normalized or unknown surface.
2. For known SDKs use tested nested field-presence metadata.
3. Preserve absent/null/observed-zero independently.
4. If a wrapper erased presence, keep numeric normalized evidence but mark native presence unknown.
5. Test mappings, SDK objects, normalized defaults and conflicting aliases.

Worked example: An omitted native cache field becoming normalized zero is normalized-only evidence, not a measured native miss.

Failure modes and review limits:

- getattr None collapses absent/null.
- model_dump/exclude_none can erase distinctions.

## T_BATCH_COVERAGE

### Collect batch lines without overriding opt-outs

Depends on: [BATCH_USAGE_ENVELOPES](claims.md#batch_usage_envelopes), [LITELLM_BATCH_LINES](claims.md#litellm_batch_lines), [LITELLM_CALLBACK_EXCLUSIONS](claims.md#litellm_callback_exclusions).

1. Bundled status: documented native batch envelopes can be normalized, but the supplied LiteLLM callback does not collect batch lines or bypass logging opt-outs.
2. Separate submission/polling events from inference-line outcomes.
3. Enable a tested per-line observation surface when supported.
4. Join by explicit line identity and deduplicate repeated parts.
5. Preserve no-log/dynamic exclusions and state the unknown traffic denominator.
6. Keep unsuccessful batch billing rules scoped to the documented provider outcome.

Worked example: A repeated output-part delivery does not bill its line twice; a status-poll success is not an inference result.

Failure modes and review limits:

- Absent line usage is unavailable.
- Observer exclusions cannot be repaired by silently bypassing privacy settings.

## T_BENCHMARK_ISOLATION

### Prevent cross-arm cache contamination

Depends on: [BENCHMARK_CROSS_CONTAMINATION](claims.md#benchmark_cross_contamination), [QUALITY_PAIRED](claims.md#quality_paired), [OPENAI_KEY_SCOPE](claims.md#openai_key_scope), [FIREWORKS_ISOLATION](claims.md#fireworks_isolation).

1. Declare cache establishment and isolation before running conditions.
2. Do not concurrently run shared-prefix arms unless interference is measured.
3. Use only source-supported isolation controls or separate cold/warm periods.
4. Reset task state and disclose residual interference.
5. Keep own-overlap counterfactual estimates distinct from returned usage.

Worked example: Sequential documented cold/warm cohorts can be preferable to simultaneous arms sharing a prefix.

Failure modes and review limits:

- Routing keys alone do not prove isolation.
- Arm interference can masquerade as optimization.

## T_RAG_ORDERING_REVIEW

### Review cache-aware retrieved-evidence ordering

Depends on: [RAG_TRIE_ORDERING](claims.md#rag_trie_ordering), [BENCHMARK_CROSS_CONTAMINATION](claims.md#benchmark_cross_contamination), [QUALITY_INDEPENDENCE](claims.md#quality_independence).

1. Confirm document identities, revisions and allowed trust scope.
2. Treat trie/recency residency as approximate, not provider state.
3. Propose an ordering candidate that preserves the selected evidence set.
4. Require explicit review for position/reranker changes.
5. Run representative paired grounded-quality and latency tests before adoption.

Worked example: CacheWeaver-style ordering is advisory until the application validates position effects and actual reuse.

Failure modes and review limits:

- Unchanged evidence sets can produce different answers.
- Low adjacent reuse leaves little benefit.

## T_SAFE_TRANSFORMATION

### Constrain accepted syntax-aware changes

Depends on: [AST_BYTE_COORDINATES](claims.md#ast_byte_coordinates), [CALL_ARGUMENT_ORDER](claims.md#call_argument_order), [ATOMIC_REPLACE_SCOPE](claims.md#atomic_replace_scope), [REGRESSION_ASSERTIONS](claims.md#regression_assertions).

1. Bind accepted proposal IDs to exact source digests and a narrow edit schema.
2. Reject opaque unpacking, duplicate keywords, unresolved callees and unsafe paths.
3. Translate UTF-8 AST columns correctly and preserve untouched bytes/comments/encoding.
4. Parse and compile staged files without claiming semantic or provider success.
5. Preflight files, journal per-file installation and verify actual restoration hashes.
6. Distinguish already-applied no-op from stale-source refusal.

Worked example: One accepted literal parameter insertion is staged beside its target; a failed second replace reports per-file rollback outcomes.

Failure modes and review limits:

- Compile success is not runtime cache success.
- Atomic per-file replacement is not a transaction.
