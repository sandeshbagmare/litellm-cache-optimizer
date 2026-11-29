# R21 — Provider routing catalogue and protocol-safe integration

Task R21; owner `/root/other_providers`; claimed and completed research **2026-11-29**, in review. Read current STATUS/TASKS and R06 internals before working. No product code. No shared coordination changes. No live network/proxy test performed.

## Findings and confidence

**RC01 — A complete provider inventory needs more than a hand-maintained list.** Current LiteLLM source defines `LlmProviders` in `litellm/types/utils.py`, with `LlmProvidersSet` derived from enum values. The list includes non-chat entries such as vector stores, audio and image providers, so enum membership is not evidence of chat or caching support [C01]. High source observation; mutable main.

**RC02 — A structured OpenAI-like subset already exists.** `litellm/llms/openai_like/providers.json` supplies per-provider records. Its loader describes `base_url`, API-key environment names, optional base URL environment, parameter maps/constraints, unsupported parameters, endpoint lists and model-specific endpoint/base overrides [C02,C03]. This subset does not replace native adapters. High source observation; version-specific.

**RC03 — Resolution is contextual, and enum-only generation misses providers.** Current `get_llm_provider_logic.py` checks the JSON registry before enum routing, handles provider prefixes and endpoint-based detection, and consults provider-specific configuration classes [C04]. It matches endpoints using parsed host/path semantics, not substring matching. High source observation.

**RC04 — The giant model-cost map is not a transport catalogue.** Its retrieval through the web tool failed because the response exceeded the tool size limit. Do not claim this task parsed it or infer provider base URLs from model identifiers. Exact model endpoint overrides should be sourced from the installed version and reviewed metadata, not guessed. Observed tool limitation; no completeness claim for the map.

**RC05 — Native APIs are structurally different.** Claude Messages uses `POST /v1/messages` [C05]. Gemini native generation uses `/v1beta/models/{model}:generateContent` [C06]. Bedrock Converse uses `/model/{modelId}/converse` and fields such as `inferenceConfig`/`toolConfig` [C07]. LiteLLM's Bedrock guide configures AWS region/credentials and notes route/model-specific native Responses support [C08]. High documentation. Therefore a generic OpenAI-shaped forwarding server cannot become provider-agnostic merely by replacing its upstream host. This is a design inference from those request contracts.

**RC06 — Local LiteLLM proxy is the supported translation boundary.** Official client setup points an OpenAI SDK at the gateway's `/v1` URL with a gateway key and configured model alias [C09]. Provider credentials and provider-prefixed model configuration belong to the upstream LiteLLM deployment [C10]. High documented setup; not executed here.

**RC07 — Endpoint compatibility must be checked separately.** LiteLLM documents that `/v1/messages` requests for an `openai/` model normally bridge through Responses; a backend implementing only Chat can fail. A whole-proxy `use_chat_completions_url_for_anthropic_messages` switch is available, with global consequences [C11]. Do not enable it globally as an unreviewed repair. High docs, version-test needed.

**RC08 — Callback mode avoids changing transport.** `CustomLogger` success/failure callbacks work for SDK sync/async; current docs distinguish logical requests from deployment-attempt hooks [C12]. Use callbacks to observe an existing LiteLLM/Router/proxy deployment without putting another generic forwarder between it and a native API. High interface documentation; generated callback needs installed-version tests.

## Recommended catalogue contract (design inference)

Generate an entry for every discovered **route identifier**, including unknown/non-chat routes. Do not falsely label every entry a supported prompt-cache integration. Suggested fields:

- `provider_id`, display label, source URL/file/version/hash and retrieval date.
- `inventory_sources`: enum, JSON registry, configured custom provider, documented index.
- `modalities`, `supported_endpoints`, `model_endpoint_overrides`: explicit values or unknown.
- `native_protocol`: reviewed known value or unknown; never inferred from marketing/model name.
- `native_auth`: reviewed known scheme or unknown; only environment-variable names, no values.
- `integration_status`: locally tested, documented only, source observed, unknown, or non-chat.
- `recommended_mode`: callback in existing LiteLLM runtime; otherwise local LiteLLM proxy; native gateway passthrough only with a protocol-specific tested adapter.
- `cache_capability_ref`: curated provider/model/endpoint capability record or null.
- `instructions`: keep existing working upstream settings; link to official provider guide; report unresolved rather than invent URL/auth.

A source-default `base_url` should be presented as source-observed for that version, **not** silently installed over target configuration. Endpoint overrides, sovereign regions, deployment paths and wrappers can change the correct route. Do not propagate credentials between hosts.

### Generation procedure

1. Read the installed LiteLLM distribution metadata without importing target application code. Record version; if missing, report unavailable and use a deliberately versioned vendored source snapshot for documentation only.
2. Parse `LlmProviders` string assignments syntax-aware from installed source, and read `openai_like/providers.json` as JSON. Union both sets. Preserve distinct enum values; do not guess aliases by punctuation normalization.
3. Union provider IDs explicitly present in target LiteLLM config/custom-provider declarations as unresolved custom entries. Do not execute target modules or evaluate environment values to do this.
4. Join reviewed official documentation index links where available. Do not manufacture `/docs/providers/{slug}` URLs: documentation slugs can differ from provider route identifiers.
5. Overlay curated cache capability records only at their provider/model/endpoint scope. Unknown fields remain null; source support is not live-tested status.
6. Generate one guide/table entry per inventory member, including unverified and non-chat entries. Build check: every discovered member has an entry; every entry retains provenance/status; unknown entry contains no guessed endpoint/credential instructions.
7. Compare catalogue input versions/hashes during refresh. Added/deleted IDs become review tasks. Source changes alone never promote unknown to tested.

This is an implementation proposal, not product code or a claim that the procedure has run. The current active Python has **no installed LiteLLM distribution**, verified with `importlib.metadata.distribution('litellm')`, which returned `PackageNotFoundError` on 2026-11-29. Upstream source was inspected through the web tool.

## Source-backed example: local proxy boundary

**Status: documentation-backed, not executed.** Adapted from [C09,C10]. The model ID below is deliberately a placeholder to be replaced with an already verified configured model, not an assertion of model availability. Use existing provider auth settings unchanged.

```yaml
# Existing LiteLLM config.yaml: retain real provider/model/auth settings.
model_list:
  - model_name: audited-route
    litellm_params:
      model: PROVIDER/VERIFIED_MODEL_ID
      # Add only provider-specific credentials/config from its official guide.
general_settings:
  master_key: os.environ/LITELLM_MASTER_KEY
```

```bash
litellm --config config.yaml --host 127.0.0.1 --port 4000
```

The YAML section names, environment reference and client URL convention are sourced. CLI host/port syntax has **not been separately verified in this task**; before publishing an exact startup command check the installed `litellm --help`. A safer generated guide can simply retain the target's existing startup command and address.

```python
# Client of existing local LiteLLM proxy; not a native-provider client.
import os
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:4000/v1",
    api_key=os.environ["LITELLM_API_KEY"],
)
response = client.chat.completions.create(
    model="audited-route",
    messages=[{"role": "user", "content": "Reply with one word."}],
)
```

The incoming client uses the **proxy's credential**, never a provider key forwarded indiscriminately. The proxy's environment/config owns the native provider credentials. Only generated deployment-specific guides should supply a real model/example, after source verification and transport tests.

## Callback mode example

**Status: documented signatures, not run.** Adapt [C12], preserving application callbacks. This is a sketch for integration instructions, not a completed package component.

```python
import litellm
from litellm.integrations.custom_logger import CustomLogger

class CacheObserver(CustomLogger):
    def log_success_event(self, kwargs, response_obj, start_time, end_time):
        # Read allowlisted numeric usage only through a tested normalizer.
        pass

    async def async_log_success_event(self, kwargs, response_obj, start_time, end_time):
        self.log_success_event(kwargs, response_obj, start_time, end_time)

litellm.callbacks.append(CacheObserver())
```

Do not publish the sketch as a working exporter; actual package must handle stream-final usage, missing fields, request/attempt distinction and privacy. Never serialize `kwargs`, whole response objects, headers or exceptions. Per-attempt methods documented by [C12]: `async_pre_call_deployment_hook(kwargs, call_type)`, `async_post_call_success_deployment_hook(request_data, response, call_type)`, `async_post_call_failure_deployment_hook(request_data, exception, call_type, fallback_depth=None)`. Verify callback ordering and once-per-attempt behavior in the installed version; preserve all existing callbacks.

## Detection and verification method

Static audit identifies imports/aliases, `completion`/`acompletion`/Router calls, provider-prefixed model strings, config aliases, `custom_llm_provider`, `api_base`, native SDK imports, and wrapper parameter allowlists. These are evidence with unresolved values, not proof of exact runtime route. Do not treat arbitrary text containing a provider name as a route.

Runtime opt-in probe records allowlisted protocol family, endpoint path category, final resolved provider/model/deployment ID, numeric usage and parameter-presence booleans. Never record arbitrary full URLs, query strings, auth headers, prompt bodies or endpoint userinfo. Validate final destination using parsed hostname and port/path; reject userinfo and unexpected redirects. Root privacy track owns precise policy.

Required tests before claiming transport compatibility:

- Mock outbound native Anthropic, Gemini and Bedrock envelopes independently; one OpenAI forwarding mock is insufficient.
- Existing local LiteLLM proxy path: client key terminates at proxy; correct native provider credentials remain upstream.
- Model alias and fallback resolution: final provider differs from requested alias; measure attempts without collapsing model identity.
- Chat versus Responses versus Messages: preserve markers/keys and numeric usage through the actual bridge.
- Unknown provider/custom wrapper: guide generated with unknown status and no fabricated native URL/auth.
- Registry drift: JSON-only provider not in enum still gets an entry; non-chat enum entry gets a non-chat/unverified guide, not a chat call.

No such test ran in this task. Findings are documentation/source research, plus the local distribution-presence check.

## Bibliography and lead handoff

All retrieved **2026-11-29**; source-main URLs mutable, pin before release. Confidence high for explicitly described interface/source observations; environment and model availability unverified unless stated.

- **C01** https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/types/utils.py — `LlmProviders`, derived set, heterogeneous provider IDs, lines4479–4678.
- **C02** https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/openai_like/providers.json — structured OpenAI-like provider subset.
- **C03** https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/openai_like/json_loader.py — JSON field/override schema, registry loading/listing; lines45–107,141–209.
- **C04** https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/litellm_core_utils/get_llm_provider_logic.py — JSON-first provider resolution and parsed endpoint matching.
- **C05** https://platform.claude.com/docs/en/api/messages — native Messages endpoint, source redirect from Anthropic official docs.
- **C06** https://aistudio.google.com/api-reference/generate-content — Gemini native endpoint; official ai.google.dev redirect.
- **C07** https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_Converse.html — native Converse path/request envelope.
- **C08** https://docs.litellm.ai/docs/providers/bedrock — region/auth configuration and route-specific native Responses differences.
- **C09** https://docs.litellm.ai/docs/proxy/user_keys — client-to-proxy setup/key and /v1 base.
- **C10** https://docs.litellm.ai/docs/proxy/configs — deployment sections/environment secrets.
- **C11** https://docs.litellm.ai/docs/providers/openai_compatible — endpoint-specific bridging and global Chat fallback switch.
- **C12** https://docs.litellm.ai/docs/observability/custom_callback — sync/async callbacks versus per-deployment attempt hooks.
- **C13** https://docs.litellm.ai/docs/providers/ — official index links, avoid guessed documentation paths.

Open leads: immutable source pins; full catalogue generation/coverage tests; per-provider cache guides for currently unknown entries; transport tests; CLI host/port verification. Root must not mark a generated unknown entry as finished provider integration. R21 → in review, no product code, no commit.
