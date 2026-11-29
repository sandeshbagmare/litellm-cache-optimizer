# R03 — Google Gemini Developer API and Vertex context caching

Owner: `/root/google`. State: completed research; pending lead review. Claimed and retrieved: **2026-11-29**. No product code or plugin manifests written. Documentation and source observations, **not live-provider measurements**.

## Sources and evidence

Each source below is primary. Short paraphrases are deliberately scoped to the named API; current source links point to mutable `main`, so a release-specific integration test is required before relying on a source observation in a deployed app.

| ID | Primary URL | Evidence retrieved 2026-11-29 | Confidence |
|---|---|---|---|
| G01 | https://aistudio.google.com/docs/caching | Current Interactions caching guide; redirects from `https://ai.google.dev/gemini-api/docs/caching`. | High for documented API behavior |
| G02 | https://aistudio.google.com/docs/caching?generate-content=true | Current GenerateContent caching guide; redirects from the old `/gemini-api/docs/generate-content/caching` page. | High for documented API behavior |
| G03 | https://aistudio.google.com/api-reference/caching | Cache resource API specification; redirects from `https://ai.google.dev/api/caching`. | High |
| G04 | https://aistudio.google.com/api-reference/generate-content | GenerateContent response specification; redirects from `https://ai.google.dev/api/generate-content`. | High |
| G05 | https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/context-cache/context-cache-overview | Current Cloud overview; old Vertex context-cache URL redirects here. Page states last update 2026-11-24. | High for documented Cloud behavior |
| G06 | https://developers.googleblog.com/en/gemini-2-5-models-now-support-implicit-caching/ | Official historical launch blog dated 2025-05-08. | High historical; superseded for current limits |
| L01 | https://docs.litellm.ai/docs/providers/gemini#context-caching | LiteLLM's Gemini cache-control/TTL examples and continuous-block notes. | High documentation; deployed behavior version-dependent |
| L02 | https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/vertex_ai/context_caching/transformation.py | Read actual splitting and TTL normalization functions. | High observed source; medium deployed-version applicability |
| L03 | https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/vertex_ai/context_caching/vertex_ai_context_caching.py | Read cache endpoint model/threshold/tool handling. | High observed source; medium deployed-version applicability |
| L04 | https://github.com/BerriAI/litellm/issues/47046 | Bug report reproduces unsafe non-prefix movement on specified older releases; current issue links closing PR #54434. | High existence of report; reported reproduction not independently rerun |
| L05 | https://github.com/BerriAI/litellm/issues/46470 | Open issue reports Gemini 4 Argon explicit-cache HTTP 400 and capability-flag bypass; linked PRs present. | High existence; medium affected release range |

## API-specific claims

### Developer Interactions API (G01)

- **G01-C1:** Implicit caching is enabled by default for Gemini 2.5 and newer; both stateful `previous_interaction_id` and stateless use are supported.
- **G01-C2:** Interactions supports implicit caching only. Gemini 4 does not support explicit cache objects.
- **G01-C3:** Current minimum table: 4,096 input tokens for Gemini 4 Carbon, Argon, Neon, Hydrogen, Gemini 3.8 Flash, Gemini 3.6 Flash and Gemini 3.1 Pro Preview; 2,048 for Gemini 2.5 Flash and Pro. Do not assume omitted models share these values.
- **G01-C4:** Put common material early and submit similar prefixes close in time; these increase likelihood, not guarantee hits.
- **G01-C5:** Read `usage.total_cached_tokens` for cached counts.
- **G01-C6:** For Gemini 4 agent loops, full previous-request reuse requires at least 2,050 added tokens including output, thoughts and function results; smaller additions reprocess the last 2,050 previous-request tokens at normal input rate.

Confidence: high documentation; all require live verification for observed performance.

### Developer GenerateContent (G02)

- **G02-C1:** Implicit caching is automatic; explicit caching is supported for applicable Gemini 3/2.5 models, not Gemini 4. Explicit endpoints/SDK methods are beta `v1beta`.
- **G02-C2:** Explicit TTL defaults to one hour; charge depends on cached token count and storage duration. This guide specifies no minimum/maximum TTL bounds.
- **G02-C3:** Create with `client.caches.create(model=..., config=types.CreateCachedContentConfig(system_instruction=..., contents=..., ttl="300s"))`; reference with `types.GenerateContentConfig(cached_content=cache.name)`. SDK: `google.genai`.
- **G02-C4:** Only expiration can be changed; cache contents are not mutable. Use TTL/expiry updates or a new object.
- **G02-C5:** Cached content is a prompt prefix. Explicit-cache requests do **not** receive implicit caching on extra input; extra input is billed normally. Standard GenerateContent rate limits include cached tokens.
- **G02-C6:** OpenAI-compatible use passes `cached_content` inside `extra_body`.

Confidence: high documentation. This API has a different response shape from Interactions (next section); do not combine their usage fields.

### Resource and measurement schemas (G03, G04)

**G03:** `CachedContent` is model-bound: it is reusable only with its creation model. Its `model`, `systemInstruction`, tools and contents are immutable. The generated name has form `cachedContents/{id}`. Expiration is an input union of `ttl` and `expireTime`; `expireTime` is supplied on output. REST create/list/get/update/delete use `/v1beta/cachedContents`. Keep names scoped to the correct provider account/project, model, location and authorization context, rather than treating a cache ID as universally portable. Confidence: high specification; scope recommendation is a conservative design inference.

**G04:** GenerateContent response `usageMetadata.promptTokenCount` is the total effective prompt, including cached content; `usageMetadata.cachedContentTokenCount` is its cached part. Thus uncached input is `promptTokenCount - cachedContentTokenCount`, **not** total plus cached. `candidatesTokenCount`, `thoughtsTokenCount` and `toolUsePromptTokenCount` are distinct fields. Preserve raw response counts and reported model version for reproducibility. Confidence: high specification; capture recommendation is an inference.

### Cloud / Vertex deployment (G05)

- Default implicit caching: enabled; in-memory/durable tiers; lifetime at most 24 hours, often evicted earlier. Disable controls exist.
- Cache-read discount: Gemini 4+ implicit 95%; Gemini 3/2.5 implicit and explicit 90%; Gemini 2/earlier 75%. These are discounts, **not complete effective-cost savings**.
- Explicit TTL default 60 minutes; minimum one minute; no maximum duration. Blob/text size limit 10 MB.
- Minimum table: Gemini 2 family 2,048; Gemini 3 except listed exceptions / Gemini 4 4,096. Exceptions Gemini 3.0 Flash Preview, 3.1 Pro Preview, 3.7 Flash and 3.8 Flash list 6,144 for implicit caching. Check the precise model guide before explicit recommendations.
- Explicit supported-model list excludes Gemini 4.
- Unlike Developer GenerateContent, this overview says explicit caches can interact with implicit caching beyond specified contents. Model/API-specific measurement is mandatory.
- Cloud isolation is by project number; never mistake it for end-user authorization. Align session cache access with user permissions.
- Mutating referenced Cloud Storage objects can invalidate caches.

Confidence: high documentation; API distinctions and exception ambiguity are deliberately retained.

## LiteLLM concrete behavior and safe integration

**L01:** LiteLLM documents Anthropic-style message/content `cache_control: {"type": "ephemeral"}` for Gemini and Vertex. A content-block TTL may be `"7200s"`; the first selected TTL wins over later values. Its guide describes the first continuous marked message block as the selected cached region. This is a separate explicit `cachedContents` operation, so adding a marker can change both retention and cost behavior. Never inject it merely because implicit caching exists. Confidence high docs; source/release differences below.

**L02:** Actual source includes `get_first_continuous_block_idx`, `extract_ttl_from_cached_messages`, `_normalize_ttl_to_seconds`, `separate_cached_messages`. Current fetched source contains comments explaining that Gemini reads cached content as a prefix, so it includes the preceding conversation and leading system run rather than moving just a later marked slice. It preserves later system-message positions via provider conversion. TTL parser accepts positive finite-duration strings in seconds/minutes/hours, normalizing them to seconds. This is implementation behavior, not a promise every LiteLLM release has it. Confidence high observed source; pin and test actual dependency. Source returned differing cached snapshots on repeated opens (173 vs 273 lines), reinforcing the need for commit-pinned reproducibility.

**L03:** Current endpoint source imports tool-aware validation and has `_clears_the_cache_floor(..., tools, deployment_model, cache_model, ...)`. `_prompt_cache_min_tokens` takes the maximum threshold across supplied models. Cache target includes model/project/location; an overridden publisher-model API URL affects those values. Cache creation token accounting is stored in logging. These details matter when matching model aliases, accounting creation charges and testing wrapped traffic. Confidence high observed source; no runtime reproduction performed.

### Historical failure / version checks

**L04:** The issue report states that marking later Q2 caused cached Q2 to precede uncached Q1/A1 and removed the system prompt, reproducing v1.105.0-rc.3 through specified then-current builds. It is now marked done via #54434; current source includes a full-prefix fix. **Do not describe all versions as broken or assume every installed release contains the fix.** Regression fixture: system, Q1, A1, marked Q2 plus tools must retain semantic order and the system instruction. Compare actual serialized provider request with/without caching. Confidence high bug-report evidence plus current-source corroboration; exact first fixed stable release unresolved.

**L05:** The open report shows Gemini 4 Argon explicit `cachedContents` creation rejected with 400, and claims a deployment `supports_prompt_caching: false` did not stop that path. It also identifies Anthropic message adapter detection based on a Gemini model substring. The provider's official explicit-support restriction corroborates the reported error. Plugin policy: represent **implicit** and **explicit** support separately and remove/reject automatic marker proposals for implicit-only models. Unknown model names require discovery, not family guesses. Confidence high provider restriction; medium LiteLLM version range pending installed-version test.

## Contradictions and decisions for the lead

1. **Historical Flash minimum:** G06 (2025 launch blog) says 1,024 for 2.5 Flash / 2,048 Pro, while G01 current table gives 2,048 for both. Current API-specific docs win for present capability data; retain old blog only as historical evidence. No live threshold test available.
2. **Explicit plus implicit:** Developer G02 excludes implicit cache hits alongside explicit; Cloud G05 allows interaction. Treat these as distinct deployment contracts; never flatten to one global Gemini rule.
3. **TTL lower bound:** Developer G02 says no lower bound; Cloud G05 says one minute. Keep separate provider/API records.
4. **LiteLLM docs vs fixes:** Continuous-block explanation in L01 is insufficient to prove semantic order in a specific release. Current source has a fix absent from reported historical versions. Pin dependency/commit and use serialized-request regression tests.
5. **Capability flag:** `supports_prompt_caching` alone cannot distinguish implicit-only versus explicit; the capability schema needs mode-specific support and verification status.

## Recommended capabilities and techniques (design inferences, sourced above)

- Separate records for Gemini Developer GenerateContent, Developer Interactions and Cloud GenerateContent. Use exact model capabilities; unknown values remain unknown.
- Default to stable-prefix auditing and measured automatic caching; explicit-object recommendations must include storage, creation, cleanup and authorization costs.
- Proposal risk is high when changing object membership, tools, system messages, history or API; require review and request-equivalence tests.
- Respect source/API byte and token limits without padding prompts or rewriting wording solely to cross a floor.
- Keep cache resource identity, TTL lifecycle and request usage fields out of universal key heuristics. Use a metadata-only manifest scoped to tenant permissions; never report private content.
- Record cold creation, warm reads, extra input, output/thought/tool tokens, storage duration and timeouts separately. A cached-token percentage cannot establish net cost or latency savings.
- Do not run paid warming by default; measure expected reuse and include storage/write charges before a recommendation.

## Verification status, open leads and task update

No provider calls were made; credentials were not requested, read or logged by this agent. Findings are source-backed research, not benchmarks. Shell network restrictions were reported by the lead; web browsing worked but one later call returned gateway concurrency-limit 429. No unsupported claims from that failed call were used.

Open leads (queue, do not dismiss):

- R03-L1 high: Identify the first stable LiteLLM version containing PR #54434 and run its serialized-request regression, including system messages and tools.
- R03-L2 high: Test the installed LiteLLM Gemini 4 marker suppression path; follow #46470 / #54503 / #49860 to actual release status.
- R03-L3 high: Run controlled minimum-threshold tests per API/model; docs' Cloud exception row wording is ambiguous for explicit support.
- R03-L4 medium: Verify current per-model read/storage/write prices from official pricing APIs/pages; this task deliberately did not encode dollar prices.
- R03-L5 medium: Pin source hashes; mutable raw links returned snapshots of differing lengths during this research.
- R03-L6 medium: Verify LiteLLM handling of pre-created `cached_content` / `cachedContent` objects and cross-worker resource discovery; issue #20399 is a lead, not an accepted implementation claim.

Task update for lead serialization: R03 completed; output `knowledge/notes/R03-google.md`; 11 primary sources accepted, API-specific claims high documented confidence, deployment/version coverage explicitly limited. Contradictions 1–5 require incorporation into global log. New leads L1–L6 above. No product changes, shared-board edits or commits.
