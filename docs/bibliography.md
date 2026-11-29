# Primary-source bibliography

Exact registry URLs, claim IDs, dates and locators. Reachability is not semantic confirmation; research documents and live experiments are distinct evidence surfaces.

- [https://developers.openai.com/api/docs/guides/prompt-caching](https://developers.openai.com/api/docs/guides/prompt-caching)
  - OPENAI_PREFIX (2026-11-29; What is the prompt cache? / How prefix matching works); OPENAI_KEY_SCOPE (2026-11-29; Prompt cache keys / Separate cache accounting); OPENAI_USAGE (2026-11-29; Usage cost example)

- [https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_input_text_param.py](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_input_text_param.py)
  - OPENAI_MARKERS (2026-11-29; PromptCacheBreakpoint / ResponseInputTextParam)

- [https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_create_params.py](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_create_params.py)
  - OPENAI_MODES (2026-11-29; PromptCacheOptions.mode); OPENAI_TTL (2026-11-29; PromptCacheOptions.ttl)

- [https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_usage.py](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_usage.py)
  - OPENAI_USAGE (2026-11-29; InputTokensDetails / ResponseUsage)

- [https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/chat/completion_create_params.py](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/chat/completion_create_params.py)
  - OPENAI_TTL (2026-11-29; PromptCacheOptions.ttl)

- [https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/cache_control_ephemeral_param.py](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/cache_control_ephemeral_param.py)
  - ANTHROPIC_MARKERS (2026-11-29; CacheControlEphemeralParam)

- [https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/text_block_param.py](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/text_block_param.py)
  - ANTHROPIC_MARKERS (2026-11-29; TextBlockParam.cache_control)

- [https://platform.claude.com/docs/en/build-with-claude/prompt-caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
  - ANTHROPIC_ORDER (2026-11-29; How prompt caching works); ANTHROPIC_USAGE (2026-11-29; Tracking performance); ANTHROPIC_TTL_ORDER (2026-11-29; Mixing TTLs / cache lifetime)

- [https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/message_create_params.py](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/message_create_params.py)
  - ANTHROPIC_AUTOMATIC (2026-11-29; MessageCreateParamsBase.cache_control)

- [https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/usage.py](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/usage.py)
  - ANTHROPIC_USAGE (2026-11-29; Usage cache fields)

- [https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/cache_creation.py](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/src/anthropic/types/cache_creation.py)
  - ANTHROPIC_USAGE (2026-11-29; CacheCreation)

- [https://aistudio.google.com/docs/caching?generate-content=true](https://aistudio.google.com/docs/caching?generate-content=true)
  - GEMINI_GENERATE_CONTENT (2026-11-29; Explicit caching / Python examples)

- [https://aistudio.google.com/api-reference/caching](https://aistudio.google.com/api-reference/caching)
  - GEMINI_RESOURCE_SCOPE (2026-11-29; CachedContent resource)

- [https://aistudio.google.com/api-reference/generate-content](https://aistudio.google.com/api-reference/generate-content)
  - GEMINI_USAGE (2026-11-29; UsageMetadata)

- [https://aistudio.google.com/docs/caching](https://aistudio.google.com/docs/caching)
  - GEMINI_INTERACTIONS (2026-11-29; Implicit caching / usage)

- [https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_CachePointBlock.html](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_CachePointBlock.html)
  - BEDROCK_MARKER (2026-11-29; CachePointBlock)

- [https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html)
  - BEDROCK_MARKER (2026-11-29; TTL support); BEDROCK_USAGE (2026-11-29; Usage and billing); BEDROCK_CUMULATIVE_MINIMUM (2026-11-29; Minimum checkpoint size)

- [https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_TokenUsage.html](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_TokenUsage.html)
  - BEDROCK_USAGE (2026-11-29; TokenUsage)

- [https://learn.microsoft.com/en-us/azure/foundry/reference/rest/chat-create-chat-completion](https://learn.microsoft.com/en-us/azure/foundry/reference/rest/chat-create-chat-completion)
  - AZURE_OPTIONS (2026-11-29; prompt_cache_options)

- [https://learn.microsoft.com/en-us/azure/foundry/reference/rest/create-response](https://learn.microsoft.com/en-us/azure/foundry/reference/rest/create-response)
  - AZURE_OPTIONS (2026-11-29; prompt_cache_options)

- [https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/prompt-caching](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/prompt-caching)
  - AZURE_OPTIONS (2026-11-29; Supported models/deployments); AZURE_USAGE (2026-11-29; Usage monitoring)

- [https://api-docs.deepseek.com/guides/responses_api/](https://api-docs.deepseek.com/guides/responses_api/)
  - DEEPSEEK_CONTROLS (2026-11-29; Unsupported parameters); DEEPSEEK_USAGE (2026-11-29; Usage)

- [https://api-docs.deepseek.com/guides/kv_cache/](https://api-docs.deepseek.com/guides/kv_cache/)
  - DEEPSEEK_USAGE (2026-11-29; Checking hits)

- [https://docs.x.ai/developers/advanced-api-usage/prompt-caching/maximizing-cache-hits](https://docs.x.ai/developers/advanced-api-usage/prompt-caching/maximizing-cache-hits)
  - XAI_KEYS (2026-11-29; Affinity precedence)

- [https://docs.x.ai/developers/advanced-api-usage/prompt-caching/best-practices](https://docs.x.ai/developers/advanced-api-usage/prompt-caching/best-practices)
  - XAI_KEYS (2026-11-29; FAQ)

- [https://docs.x.ai/developers/advanced-api-usage/prompt-caching/usage-and-pricing](https://docs.x.ai/developers/advanced-api-usage/prompt-caching/usage-and-pricing)
  - XAI_USAGE (2026-11-29; Usage by endpoint)

- [https://docs.mistral.ai/inference/conversations/advanced/prompt-caching](https://docs.mistral.ai/inference/conversations/advanced/prompt-caching)
  - MISTRAL_KEY (2026-11-29; Keys / usage)

- [https://docs.fireworks.ai/guides/prompt-caching](https://docs.fireworks.ai/guides/prompt-caching)
  - FIREWORKS_ISOLATION (2026-11-29; Cache isolation)

- [https://docs.together.ai/docs/inference/chat/prompt-caching.md](https://docs.together.ai/docs/inference/chat/prompt-caching.md)
  - TOGETHER_USAGE (2026-11-29; Monitoring usage)

- [https://docs.litellm.ai/docs/tutorials/prompt_caching](https://docs.litellm.ai/docs/tutorials/prompt_caching)
  - LITELLM_INJECTION (2026-11-29; Injection points)

- [https://docs.litellm.ai/docs/proxy/caching](https://docs.litellm.ai/docs/proxy/caching)
  - LITELLM_RESPONSE_CACHE (2026-11-29; Caching overview)

- [https://docs.litellm.ai/docs/observability/custom_callback](https://docs.litellm.ai/docs/observability/custom_callback)
  - LITELLM_CALLBACKS (2026-11-29; SDK and deployment hooks)

- [https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/integrations/custom_logger.py](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/integrations/custom_logger.py)
  - LITELLM_CALLBACKS (2026-11-29; CustomLogger methods); LITELLM_BATCH_LINES (2026-11-29; async_log_batch_line_items)

- [https://platform.claude.com/docs/en/build-with-claude/streaming](https://platform.claude.com/docs/en/build-with-claude/streaming)
  - OBSERVATION_CUMULATIVE (2026-11-29; Streaming event types)

- [https://www.rfc-editor.org/rfc/rfc8785.html](https://www.rfc-editor.org/rfc/rfc8785.html)
  - REGRESSION_BOUNDARY (2026-11-29; JSON Canonicalization Scheme)

- [https://docs.python.org/3.14/library/hmac.html](https://docs.python.org/3.14/library/hmac.html)
  - REGRESSION_HMAC (2026-11-29; HMAC.update / compare_digest)

- [https://www.rfc-editor.org/rfc/rfc2104.html](https://www.rfc-editor.org/rfc/rfc2104.html)
  - REGRESSION_HMAC (2026-11-29; HMAC construction)

- [https://github.com/syrupy-project/syrupy](https://github.com/syrupy-project/syrupy)
  - REGRESSION_SNAPSHOTS (2026-11-29; Usage > Basic Usage; CLI Options)

- [https://docs.python.org/3.14/reference/simple_stmts.html#the-assert-statement](https://docs.python.org/3.14/reference/simple_stmts.html#the-assert-statement)
  - REGRESSION_ASSERTIONS (2026-11-29; The assert statement)

- [https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
  - TELEMETRY_EXCLUSIONS (2026-11-29; Data to exclude / event collection)

- [https://opentelemetry.io/docs/specs/otel/error-handling/](https://opentelemetry.io/docs/specs/otel/error-handling/)
  - TELEMETRY_FAILURES (2026-11-29; Runtime principles / self-diagnostics)

- [https://www.anthropic.com/research/demystifying-evals-for-ai-agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)
  - QUALITY_INDEPENDENCE (2026-11-29; Design graders thoughtfully)

- [https://www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm](https://www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm)
  - QUALITY_PAIRED (2026-11-29; Paired observations)

- [https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html)
  - QUALITY_PAIRED (2026-11-29; paired parameter)

- [https://html.spec.whatwg.org/multipage/server-sent-events.html](https://html.spec.whatwg.org/multipage/server-sent-events.html)
  - SSE_FRAMING (2026-11-29; Parsing an event stream)

- [https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/anthropic/chat/transformation.py](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/anthropic/chat/transformation.py)
  - NORMALIZED_COUNTER_PRESENCE (2026-11-29; AnthropicConfig.calculate_usage)

- [https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/bedrock/chat/converse_transformation.py](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/bedrock/chat/converse_transformation.py)
  - NORMALIZED_COUNTER_PRESENCE (2026-11-29; _usage_count / transform_usage)

- [https://github.com/openai/openai-python#how-to-tell-whether-none-means-null-or-missing](https://github.com/openai/openai-python#how-to-tell-whether-none-means-null-or-missing)
  - SDK_FIELD_PRESENCE (2026-11-29; How to tell whether None means null or missing)

- [https://raw.githubusercontent.com/openai/openai-python/main/src/openai/_models.py](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/_models.py)
  - SDK_FIELD_PRESENCE (2026-11-29; BaseModel.to_dict / model_dump)

- [https://developers.openai.com/api/docs/guides/batch](https://developers.openai.com/api/docs/guides/batch)
  - BATCH_USAGE_ENVELOPES (2026-11-29; Retrieving results)

- [https://platform.claude.com/docs/en/build-with-claude/batch-processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing)
  - BATCH_USAGE_ENVELOPES (2026-11-29; Batch result types / billing)

- [https://docs.litellm.ai/release_notes/v1.108.0/v1-108-0](https://docs.litellm.ai/release_notes/v1.108.0/v1-108-0)
  - LITELLM_BATCH_LINES (2026-11-29; Batches and files / PR 41691)

- [https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/litellm_core_utils/litellm_logging.py](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/litellm_core_utils/litellm_logging.py)
  - LITELLM_CALLBACK_EXCLUSIONS (2026-11-29; Logging.should_run_callback)

- [https://www.rfc-editor.org/rfc/rfc9111.html#section-5.1](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.1)
  - SOURCE_ORIGIN_FRESHNESS (2026-11-29; Age)

- [https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.1](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.1)
  - SOURCE_ORIGIN_FRESHNESS (2026-11-29; Request cache directives)

- [https://www.w3.org/TR/prov-dm/#term-Derivation](https://www.w3.org/TR/prov-dm/#term-Derivation)
  - EVIDENCE_DEPENDENCY_COVERAGE (2026-11-29; Derivation and used entities)

- [https://agentskills.io/specification#optional-directories](https://agentskills.io/specification#optional-directories)
  - EVIDENCE_DEPENDENCY_COVERAGE (2026-11-29; Optional directories / progressive disclosure)

- [https://www.w3.org/TR/annotation-model/#text-quote-selector](https://www.w3.org/TR/annotation-model/#text-quote-selector)
  - EVIDENCE_ANCHORS (2026-11-29; Text Quote Selector)

- [https://www.w3.org/TR/annotation-model/#time-state](https://www.w3.org/TR/annotation-model/#time-state)
  - EVIDENCE_ANCHORS (2026-11-29; Time State)

- [https://json-schema.org/draft/2020-12/json-schema-validation#section-7.2.1](https://json-schema.org/draft/2020-12/json-schema-validation#section-7.2.1)
  - EVIDENCE_SCHEMA_LIMIT (2026-11-29; Format-Annotation and Format-Assertion)

- [https://arxiv.org/html/2611.22238v1](https://arxiv.org/html/2611.22238v1)
  - BENCHMARK_CROSS_CONTAMINATION (2026-11-29; Own-cache accounting / Concurrent conditions share caches)

- [https://arxiv.org/html/2606.19667v1](https://arxiv.org/html/2606.19667v1)
  - RAG_TRIE_ORDERING (2026-11-29; Sections 3.2-3.4 / Answer-Quality Invariance Checks / Limitations)

- [https://docs.python.org/3.14/library/ast.html](https://docs.python.org/3.14/library/ast.html)
  - AST_BYTE_COORDINATES (2026-11-29; AST column offsets / unparse)

- [https://docs.python.org/3.14/library/tokenize.html](https://docs.python.org/3.14/library/tokenize.html)
  - AST_BYTE_COORDINATES (2026-11-29; Token positions / untokenize)

- [https://docs.python.org/3.14/reference/expressions.html#calls](https://docs.python.org/3.14/reference/expressions.html#calls)
  - CALL_ARGUMENT_ORDER (2026-11-29; Calls)

- [https://docs.python.org/3.14/library/os.html#os.replace](https://docs.python.org/3.14/library/os.html#os.replace)
  - ATOMIC_REPLACE_SCOPE (2026-11-29; os.replace)

- [https://developers.openai.com/api/docs/guides/keep-prefix-unchanged](https://developers.openai.com/api/docs/guides/keep-prefix-unchanged)
  - APPEND_ONLY_CONTEXT (2026-11-29; What is a prefix change / integration updates)

- [https://developers.openai.com/api/docs/guides/reasoning](https://developers.openai.com/api/docs/guides/reasoning)
  - APPEND_ONLY_CONTEXT (2026-11-29; Keeping reasoning items in context)

- [https://developers.openai.com/api/docs/guides/function-calling](https://developers.openai.com/api/docs/guides/function-calling)
  - TOOL_STABILITY (2026-11-29; Tool choice / allowed_tools)

- [https://prometheus.io/docs/practices/alerting/](https://prometheus.io/docs/practices/alerting/)
  - ACTIONABLE_ALERTS (2026-11-29; Alerting / metamonitoring)

- [https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api#use-conditional-requests](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api#use-conditional-requests)
  - CONDITIONAL_REFRESH (2026-11-29; Use conditional requests)

- [https://www.rfc-editor.org/rfc/rfc9111.html](https://www.rfc-editor.org/rfc/rfc9111.html)
  - CONDITIONAL_REFRESH (2026-11-29; Validation)
