# R05 Qwen cache semantics

Task: R05-Qwen. Owner: /root/other_providers/qwen. State: completed research, pending lead review. Claimed and completed: 2026-11-29. Retrieval date for every source below: **2026-11-29**. No product code or live provider experiment was run.

## Evidence register

| ID | Primary source | Source date | Confidence and scope |
|---|---|---|---|
| Q1 | [Context Cache](https://www.alibabacloud.com/help/en/model-studio/context-cache) | Updated 2026-11-24 | High for documented classic semantics; actual endpoint/model must be checked |
| Q2 | [Explicit cache (Qwen4)](https://www.alibabacloud.com/help/en/model-studio/explicit-cache-qwen4) | Updated 2026-11-16 | High for documented Qwen4 semantics; not live verified |
| Q3 | [Responses guide, session cache](https://www.alibabacloud.com/help/en/model-studio/compatibility-with-openai-responses-api) | Retrieved 2026-11-29 | High for guide statements; header passthrough untested |
| Q4 | [Responses API reference](https://www.alibabacloud.com/help/en/model-studio/qwen-api-via-openai-responses) | Updated 2026-11-20 | High for API parameter and regional endpoint statements |
| Q5 | [LiteLLM DashScope Chat transformation source](https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/dashscope/chat/transformation.py) | main, retrieved 2026-11-29 | High for inspected source; version unpinned, installed behavior unverified |

## Accepted claims: classic Model Studio cache [Q1]

Both cache modes require at least 1,024 tokens. Explicit uses content-block `cache_control: {type: ephemeral}`, at most four markers, looking back up to 20 content blocks. Cache creation completes after the model response. Its 5-minute TTL refreshes on hits; implicit caching is automatic, cannot be disabled, has indeterminate expiry and no guaranteed hit. Modes are mutually exclusive. Typical explicit creation/read multipliers are 1.25/0.1; implicit reads typically 0.2; consult model billing. Cache is isolated by account and model.

Support is region AND deployment-scope dependent. The table includes `qwen3.8-max` and `qwen4-max` in Singapore International and Beijing, plus selected Global scopes. Frankfurt EU lists `qwen-plus`, `qwen3.8-flash`, `qwen3.5-flash`, `qwen3-vl-plus`, not every Global model. Do not infer every Qwen or every region supports markers.

OpenAI-compatible examples read `usage.prompt_tokens_details.cache_creation_input_tokens` and `.cached_tokens`; Anthropic-compatible uses `cache_creation_input_tokens` / `cache_read_input_tokens`. The minimum is an eligibility condition, not proof of a hit. Source paraphrase: cache must be created before a subsequent request can reuse it. [Q1]

## Accepted claims: Qwen4-specific behavior [Q2]

Only Qwen4 series: minimum 1,024; last four valid breakpoints retained; automatic breakpoint consumes one; lookback 20 content blocks. `prompt_cache_breakpoint: {mode: explicit}` marks a block; legacy `cache_control` interoperates, but never mix both in one request. `prompt_cache_options.mode=implicit` enables explicit automatic caching at input end; this differs from unconfigured implicit caching. `mode=explicit` requires manual markers. TTL choices `5m` (default), `1h`. Chat TTL alone does not enable explicit caching.

Moving a marker renews current markers only, not earlier boundaries merely read. Renewal preserves later expiry/higher tier. Upgrading 5m to 1h bills upgraded tokens as creation; response generation consumes TTL. Concurrent writes can overwrite expiry. Typical creation multipliers: 1.25 for 5m, 2 for 1h.

Chat usage: `prompt_tokens_details.cached_tokens`, `cache_write_tokens`; `cache_creation_input_tokens` aliases writes—never add both. Responses: `input_tokens_details.cached_tokens`, `cache_write_tokens`, `cache_write_tokens_details.ttl_5m_tokens/ttl_1h_tokens`. Anthropic `input_tokens` excludes reads/writes; total input adds all three. Chat streaming uses `stream_options.include_usage`; Responses uses `response.completed.usage`. [Q2]

## Accepted claims: Responses session caching [Q3]

Enable with HTTP header `x-dashscope-session-cache: enable`; `disable` is default. This is distinct from automatic implicit caching. A supported explicit-cache model uses explicit cache when session caching is enabled; otherwise an implicit-capable model uses implicit cache. Disabling session caching does not disable implicit cache.

The guide's example uses `previous_response_id` to connect turns and reads `usage.input_tokens_details.cached_tokens`. Its example states caching begins once accumulated context exceeds 1,024 tokens. This is a guide, not a live guarantee for every model or deployment. [Q3]

## Accepted claims: API and deployment boundaries [Q4]

Responses `prompt_cache_options` and content `prompt_cache_breakpoint` are documented only for `qwen4-max`; other available model names do not imply these controls work. Only explicitly listed parameters are processed; others are ignored. This makes a successful HTTP call insufficient evidence that an optimization was applied.

Current workspace-specific Responses base URLs follow `https://{WorkspaceId}.{region}.maas.aliyuncs.com/compatible-mode/v1`, with documented regions `ap-southeast-1`, `cn-beijing`, `us-east-1`, `eu-central-1`, `cn-hongkong`, `ap-northeast-1`. Request path is `/responses`. Workspace ID and region must come from user configuration, never be invented. The legacy `/api/v2/apps/protocols/compatible-mode/v1/responses` is no longer maintained. [Q4]

## Source inspection [Q5]

`DashScopeChatConfig` subclasses `OpenAIGPTConfig`. It overrides `remove_cache_control_flag_from_messages_and_tools` to return messages/tools unchanged; the comment explicitly says to preserve DashScope `cache_control`. `get_supported_openai_params` adds `reasoning_effort` to the superclass list. This small file alone does not establish `prompt_cache_options`, new block marker, session header or Responses passthrough. Those require outbound-request inspection on the installed LiteLLM version. [Q5]

## Design recommendations (proposals, not measured results)

- Represent Qwen classic, Qwen4 Chat, Qwen4 Responses, and Responses session-cache as separate capability variants. A blanket Anthropic-compatible capability would discard important differences.
- Audit the exact model, API endpoint, region/scope, wrapper whitelist and final serialized request before proposing markers.
- Keep mode naming literal in reports: explicitly explain Qwen4 `implicit` option versus unconfigured implicit cache.
- Record raw usage plus protocol. Normalize aliases once. Never sum write aliases or assume Anthropic `input_tokens` includes cached tokens.
- Baseline and optimized runs should include marker movement, a 5m-to-1h upgrade, absent/unsupported parameters and sufficiently long prefixes. Confirm effect using usage, not successful HTTP status.

## Contradictions, leads and completion update

1. Classic documentation says hits refresh TTL; Qwen4 clarifies that earlier boundary reads do not renew unless that boundary remains a current marker. Resolve by model-specific precedence; do not generalize classic wording to Qwen4.
2. General Qwen4 page says series support; API reference restricts new Responses fields to `qwen4-max`. Resolve conservatively with endpoint/model-scoped support.
3. Open: `prompt_cache_options`/new block markers/Responses session header passthrough on installed LiteLLM; run serializer-level experiment before implementation. High priority, queued for lead.
4. Open: verify exact regional model list and prices before encoding capability rows. Leave unknown entries unset rather than infer.
5. No credentials were inspected and no live request occurred. Provider savings remain unmeasured.

Task-board update for lead: R05-Qwen -> in review; output knowledge/notes/R05-qwen.md; dependencies R05/Qwen source lead. Log: 2026-11-29 /root/other_providers/qwen researched five primary sources and found new Qwen4/session-cache distinctions; no product code written.
