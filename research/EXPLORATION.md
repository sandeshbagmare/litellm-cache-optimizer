# Exploration report and self-review
Date:2026-11-29. Gate: OPEN for evidence-bounded implementation described below.

## Program and saturation
Research used a twelve-slot initial wave, addendum-specific second wave, twelve fresh independent S sweeps, and twelve fresh independent F sweeps, with narrow child investigations and registry extraction. 61 detailed notes; 384 distinct URL strings catalogued (URL count is evidence inventory, not independent claims or every page freshly retrieved). 58 machine claims and 28 techniques; full confidence, source scopes and uncertainties are in knowledge/claims.json and notes. At least12 concurrent research workers were launched in each broad wave; completed slots were reused, but continuous12-worker occupancy was not instrumented and is not asserted. Platform runtime reports101 total concurrency slots; this is runtime metadata, not a public platform limit guarantee.

The S wave found material gaps (native/normalized presence, SDK fieldsets, batch exclusions, collision resolution and experiment contamination). Those were integrated in R29 and the proposal. The final F01-F12 wave found no new generally safe caching technique or material reversal inside the scoped conservative design; F03 narrowed existing batch abstention, F07 closed ContextPilot source inspection as review-only, F11 reiterated registry coverage additions now R29. This is bounded research saturation, not proof that the web has no undiscovered caching method or that the repository is the world's most complete reference.

## Sources by category
Official provider guides/API references/changelogs: Anthropic/OpenAI/Google/Bedrock/Azure/DeepSeek/xAI/Mistral/Fireworks/Together/Qwen and others. SDK/LiteLLM code and tests, actual OpenCode/Codex/Aider/Cline/Continue implementations and issue/PR records. Primary papers include SGLang, Prompt Cache, CacheBlend, CacheWeaver, Context Has a Price, SAFE-KV, Marconi and ContextPilot. Specifications: Python AST/tokenize, RFC8785/HTTP/SSE/HMAC, OTel, OpenMetrics/Prometheus, Agent Skills/Agent Plugins, Claude/Copilot, packaging. Full exact URLs/retrieval dates/confidence and unresolved areas stay in each note; bibliography generated from this corpus.

## Technique inventory
- T_STATIC_PREFIX: Preserve a stable prefix; confidence derives from OPENAI_PREFIX, ANTHROPIC_ORDER, REGRESSION_BOUNDARY, QUALITY_INDEPENDENCE and their scopes.
- T_EXPLICIT_BOUNDARIES: Place supported cache endpoints; confidence derives from OPENAI_MARKERS, OPENAI_MODES, ANTHROPIC_MARKERS, BEDROCK_MARKER, BEDROCK_CUMULATIVE_MINIMUM and their scopes.
- T_TTL_ECONOMICS: Cost retention and warming; confidence derives from OPENAI_TTL, OPENAI_USAGE, ANTHROPIC_TTL_ORDER, GEMINI_GENERATE_CONTENT, AZURE_USAGE and their scopes.
- T_KEYS: Use provider-specific stable keys; confidence derives from OPENAI_KEY_SCOPE, XAI_KEYS, MISTRAL_KEY, FIREWORKS_ISOLATION, DEEPSEEK_CONTROLS and their scopes.
- T_OBJECT_CACHES: Manage scoped explicit objects; confidence derives from GEMINI_GENERATE_CONTENT, GEMINI_RESOURCE_SCOPE, GEMINI_INTERACTIONS and their scopes.
- T_USAGE_NORMALIZATION: Normalize by native usage schema; confidence derives from OPENAI_USAGE, ANTHROPIC_USAGE, GEMINI_USAGE, BEDROCK_USAGE, DEEPSEEK_USAGE, XAI_USAGE, TOGETHER_USAGE and their scopes.
- T_CALLBACK_OBSERVER: Observe calls and attempts safely; confidence derives from LITELLM_CALLBACKS, TELEMETRY_EXCLUSIONS, TELEMETRY_FAILURES, OBSERVATION_CUMULATIVE and their scopes.
- T_STREAM_OBSERVATION: Preserve streams and count once; confidence derives from SSE_FRAMING, OBSERVATION_CUMULATIVE, LITELLM_CALLBACKS, TELEMETRY_FAILURES and their scopes.
- T_RESPONSE_SEPARATION: Separate response and prefix caches; confidence derives from LITELLM_RESPONSE_CACHE, OPENAI_PREFIX and their scopes.
- T_PREFIX_REGRESSION: Check exact declared prefix; confidence derives from REGRESSION_BOUNDARY, REGRESSION_HMAC, REGRESSION_ASSERTIONS, TELEMETRY_EXCLUSIONS and their scopes.
- T_BASELINES: Separate checking from approval; confidence derives from REGRESSION_SNAPSHOTS, REGRESSION_ASSERTIONS, QUALITY_INDEPENDENCE and their scopes.
- T_QUALITY: Evaluate application quality separately; confidence derives from QUALITY_INDEPENDENCE, QUALITY_PAIRED, REGRESSION_ASSERTIONS and their scopes.
- T_MEASUREMENT: Measure reproducibly and label evidence; confidence derives from QUALITY_PAIRED, OPENAI_USAGE, ANTHROPIC_USAGE, GEMINI_USAGE, LITELLM_RESPONSE_CACHE and their scopes.
- T_WRAPPERS: Verify wrapper passthrough; confidence derives from LITELLM_INJECTION, LITELLM_CALLBACKS, OPENAI_MARKERS, ANTHROPIC_MARKERS, AZURE_OPTIONS and their scopes.
- T_APPEND_ONLY: Preserve append-only history; confidence derives from APPEND_ONLY_CONTEXT, REGRESSION_BOUNDARY, QUALITY_INDEPENDENCE and their scopes.
- T_VOLATILITY_LAYERS: Order volatility layers with review; confidence derives from OPENAI_PREFIX, ANTHROPIC_ORDER, APPEND_ONLY_CONTEXT, QUALITY_INDEPENDENCE and their scopes.
- T_STABLE_TOOLS: Keep stable tools while controlling callable subsets; confidence derives from TOOL_STABILITY, LITELLM_CALLBACKS, QUALITY_INDEPENDENCE and their scopes.
- T_SERIALIZATION: Stabilize construction without masking drift; confidence derives from REGRESSION_BOUNDARY, REGRESSION_HMAC, AST_BYTE_COORDINATES and their scopes.
- T_COMPACTION: Evaluate compaction as a cache and quality tradeoff; confidence derives from APPEND_ONLY_CONTEXT, QUALITY_INDEPENDENCE, OPENAI_USAGE, BENCHMARK_CROSS_CONTAMINATION and their scopes.
- T_RETRIES_FALLBACKS: Keep retries and fallbacks observable; confidence derives from LITELLM_CALLBACKS, LITELLM_RESPONSE_CACHE, LITELLM_CALLBACK_EXCLUSIONS, OPENAI_PREFIX and their scopes.
- T_TENANT_PRIVACY: Respect reuse and observation trust domains; confidence derives from FIREWORKS_ISOLATION, XAI_KEYS, REGRESSION_HMAC, TELEMETRY_EXCLUSIONS and their scopes.
- T_ALERTS: Alert on actionable regressions and observer health; confidence derives from ACTIONABLE_ALERTS, TELEMETRY_FAILURES, QUALITY_PAIRED, NORMALIZED_COUNTER_PRESENCE and their scopes.
- T_RUNTIME_REFRESH: Reverify all applicable facts at runtime; confidence derives from SOURCE_ORIGIN_FRESHNESS, EVIDENCE_DEPENDENCY_COVERAGE, EVIDENCE_ANCHORS, EVIDENCE_SCHEMA_LIMIT, CONDITIONAL_REFRESH and their scopes.
- T_NATIVE_PRESENCE: Preserve native and normalized evidence boundaries; confidence derives from NORMALIZED_COUNTER_PRESENCE, SDK_FIELD_PRESENCE, ANTHROPIC_USAGE, BEDROCK_USAGE and their scopes.
- T_BATCH_COVERAGE: Collect batch lines without overriding opt-outs; confidence derives from BATCH_USAGE_ENVELOPES, LITELLM_BATCH_LINES, LITELLM_CALLBACK_EXCLUSIONS and their scopes.
- T_BENCHMARK_ISOLATION: Prevent cross-arm cache contamination; confidence derives from BENCHMARK_CROSS_CONTAMINATION, QUALITY_PAIRED, OPENAI_KEY_SCOPE, FIREWORKS_ISOLATION and their scopes.
- T_RAG_ORDERING_REVIEW: Review cache-aware retrieved-evidence ordering; confidence derives from RAG_TRIE_ORDERING, BENCHMARK_CROSS_CONTAMINATION, QUALITY_INDEPENDENCE and their scopes.
- T_SAFE_TRANSFORMATION: Constrain accepted syntax-aware changes; confidence derives from AST_BYTE_COORDINATES, CALL_ARGUMENT_ORDER, ATOMIC_REPLACE_SCOPE, REGRESSION_ASSERTIONS and their scopes.

## Contradictions and resolution policy
OpenAI/Azure guide50 versus SDK80 matching boundaries remains unresolved: no automatic lookback constants. New-model explicit caches invalidate historical automatic-only assumptions; current per-model/API scopes win. Anthropic native counts disjoint while normalized LiteLLM totals inclusive; preserve usage_format and native provenance. Mistral64-block rule versus1008 example unresolved: no divisibility assertion. Gemini thresholds/objects vary by API/deployment/date; no model-name substring inheritance. LiteLLM docs, source comments and cost paths can disagree; defer installed-release transport verification. Existing third-party skills with blanket key guarantees or chars/4 minima rejected. Search snippets can be stale; canonical pages and exact source inspected, contradictions never silently resolved by convenience.

## Experiments before implementation
R08 synthetic Decimal arithmetic:7 assertions; R12 local AST/JSON:5 checks; S10 local Pydantic missing/null experiment:3 cases; S11 fixture arithmetic:3 checks. They demonstrate arithmetic/language mechanisms only. Live official-provider calls:0. Real response captures:0. Runtime endpoint compatibility:unverified. No provider speed or cost improvement claimed.

## Leads and exclusions
Closed primary code ContextPilot lead: ordering/reference dedup requires semantic/quality review, not safe automatic rewrite. Non-prefix KV reuse and cache-aware engine scheduling require engine integrations and are documented research, not fabricated prompt-only transforms. Unknown provider/model scopes stay unknown. Mutable source URLs cannot prove released implementation. Live TTL/routing/minimum/quality/transport claims remain blocked by unavailable package downloads/network and no verified official credentials. Closed remote workarounds: shell HTTPS and node fetch denied, GCM128/no credential, GH env absent, native browser service missing. No access-control bypass. Monthly owner refresh cannot be certified by a hash fetch; last_successful_refresh=null.

## Proposed architecture, packaging and gate decision
Adopt research/ARCHITECTURE_PROPOSAL.md as DESIGN.md. Small standard-library Python core permits installation and testing without unavailable build dependencies; R30 sources justify an in-tree standard PEP517 backend. No pip internals. Optional real LiteLLM subclass is isolated and explicitly unverified until package available. Gateway is a trusted local relay to an existing LiteLLM proxy (native protocol translation stays upstream); callbacks preferred for existing in-process routes. Strict limits are product behavior, not claims of complete provider support.

## Demanding self-review
The original request's universal exact static reconstruction is not computable for arbitrary Python/runtime dependencies; the source audit must expose symbolic/unresolved values and use optional exact-boundary captures. Sorting tools/history or altering prompts can change semantics; these stay review-required. Real-provider validation and public publishing cannot be fulfilled with current technical access; implement everything testable and preserve explicit acceptance gaps. No real captures fabricated. A12 sweep cannot prove every public fact for all future models; data must abstain and agents reverify. Same generator can hide shared omissions, so use independent required inventory and mutation tests. Architecture incorporates these findings. Gate permits bounded implementation now; missing evidence never becomes assumed support.
