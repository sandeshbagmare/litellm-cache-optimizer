# All 28 techniques: coverage, verification and remaining work

Reviewed November 29, 2026. Product scope: v0.1.0 and its 28 registered techniques. Extra candidate recipes remain future work. This report distinguishes a documented technique from a shipped helper and from live-provider acceptance.

## Public links

- [Live documentation](https://sandeshbagmare.github.io/litellm-cache-optimizer/)
- [Repository](https://github.com/sandeshbagmare/litellm-cache-optimizer)
- [Dated source assessments](https://github.com/sandeshbagmare/litellm-cache-optimizer/tree/main/maintainer/runs/2026-11-29/reports)

## All techniques and implementation status

Implemented means the named bounded helper exists and has offline tests. Partial means a subset exists. Guidance means a sourced review procedure, not an automatic optimizer. None of these labels establishes live savings or unchanged model quality.

| Technique ID | Technique | Status | Shipped scope and limitation |
| --- | --- | --- | --- |
| T_STATIC_PREFIX | Preserve a stable prefix | Partial | Python static hypotheses and declared-prefix checks; no automatic prompt relocation. |
| T_EXPLICIT_BOUNDARIES | Place supported cache endpoints | Guidance | Provider/API-specific placement advice; no automatic marker insertion. |
| T_TTL_ECONOMICS | Cost retention and warming | Guidance | Retention/write/storage economics and separately approved warming; no automatic provider spending. |
| T_KEYS | Use provider-specific stable keys | Guidance | Stable affinity/accounting/isolation advice; no automatic tenant-key replacement. |
| T_OBJECT_CACHES | Manage scoped explicit objects | Guidance | Scoped object lifecycle recipe; no bundled create/delete lifecycle manager. |
| T_USAGE_NORMALIZATION | Normalize by native usage schema | Implemented | Tested native/normalized mappings; unknown inputs remain unknown; no live-provider guarantee. |
| T_CALLBACK_OBSERVER | Observe calls and attempts safely | Partial | Bundled request-level callbacks; no deployment-attempt or batch-line accounting. |
| T_STREAM_OBSERVATION | Preserve streams and count once | Partial | Bounded SSE side observation and cumulative counting; live native protocol matrix unverified. |
| T_RESPONSE_SEPARATION | Separate response and prefix caches | Implemented | Explicit response-cache labels excluded from provider reuse metrics; depends on trustworthy event provenance. |
| T_PREFIX_REGRESSION | Check exact declared prefix | Implemented | Exact bytes at a declared boundary using scoped HMAC; not automatic HTTP-wire capture. |
| T_BASELINES | Separate checking from approval | Implemented | Separate candidate/check/approval paths; approval flags do not establish reviewer identity. |
| T_QUALITY | Evaluate application quality separately | Partial | Deterministic paired/reference/callable checks; real model-judge calibration and quality remain unverified. |
| T_MEASUREMENT | Measure reproducibly and label evidence | Partial | Reproducible synthetic benchmark and opt-in live runner; no paid results supplied. |
| T_WRAPPERS | Verify wrapper passthrough | Partial | Conservative static detection, guides and route attestation; arbitrary-wrapper passthrough unverified. |
| T_APPEND_ONLY | Preserve append-only history | Guidance | Review history mutations; no bundled history-rewriting implementation. |
| T_VOLATILITY_LAYERS | Order volatility layers with review | Guidance | Review stable-to-dynamic layering while preserving priority and tenant scope. |
| T_STABLE_TOOLS | Keep stable tools while controlling callable subsets | Guidance | Preserve definitions and review supported callable-subset controls; no automatic tool-policy changes. |
| T_SERIALIZATION | Stabilize construction without masking drift | Partial | One guarded Python json.dumps sort_keys edit supported; arbitrary tool/example/RAG sorting is advisory. |
| T_COMPACTION | Evaluate compaction as a cache and quality tradeoff | Guidance | Compare total future cost and paired quality; no automatic summarizer. |
| T_RETRIES_FALLBACKS | Keep retries and fallbacks observable | Partial | Logical request observations and review guidance; no attempt-level billing collector. |
| T_TENANT_PRIVACY | Respect reuse and observation trust domains | Partial | Content-free capture, scoped HMAC and local safeguards; application/provider authorization remains external. |
| T_ALERTS | Alert on actionable regressions and observer health | Implemented | Bounded diagnostic findings and observer-health metrics; no external alert-delivery service. |
| T_RUNTIME_REFRESH | Reverify all applicable facts at runtime | Partial | Evidence schemas, completeness checks and maintainer procedures; semantic research is not an HTTP/hash check. |
| T_NATIVE_PRESENCE | Preserve native and normalized evidence boundaries | Implemented | Absence/null/zero/provenance handling for tested mappings and SDK objects. |
| T_BATCH_COVERAGE | Collect batch lines without overriding opt-outs | Partial | Native envelope normalization supported; automatic per-line callback collection unsupported. |
| T_BENCHMARK_ISOLATION | Prevent cross-arm cache contamination | Guidance | Isolation policy and synthetic controls; no claim of observed provider cache isolation. |
| T_RAG_ORDERING_REVIEW | Review cache-aware retrieved-evidence ordering | Guidance | Cache-aware evidence-ordering proposal and quality review; no automatic reranker. |
| T_SAFE_TRANSFORMATION | Constrain accepted syntax-aware changes | Implemented | Accepted-only narrow Python AST edit with existing-style guard and rollback; not proof of semantic equivalence. |

Inventory: 28/28 techniques; 7 implemented bounded helpers, 11 partial integrations, 10 advisory procedures. These are product-scope classifications, not independent performance measurements.

## Fresh source assessment

Twelve actual primary research workers were observed running concurrently, with additional distinct independent reviewers. All 58 prepared claims were assessed: **56 confirmed, 1 corrected, 1 unverified as external authority**. The corrected assertion is AZURE_OPTIONS. EVIDENCE_DEPENDENCY_COVERAGE is an explicit project policy; the cited external standards do not mandate its exact closure algorithm. It remains flagged rather than being presented as an externally established rule.

Each assessment records real retrievals, focused evidence, exact scope and actual times. HTTP success and a matching digest are representation observations; source-origin freshness remains unknown. Rate-limit interruptions and partial independent checks are preserved. No successful full-refresh date is advanced by this review.

## Corrections and promoted caveats

1. **Azure deployment eligibility:** Standard PAYG breakpoint support starts at GPT-5.6; PTU-M support starts at GPT-6. Chat request TTL is 30m; supported Responses/Decisions deployments also expose 12h. [Microsoft primary guide](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/prompt-caching).
2. **OpenAI instruction placement:** On GPT-6.2+ Responses, repeated top-level instructions are uncached. Reusable developer input belongs at the beginning of input; this is a reviewed, model-specific construction choice. [OpenAI primary guide](https://developers.openai.com/api/docs/guides/prompt-caching).
3. **Gemini incremental reuse:** Gemini 4 Developer multi-turn behavior has a 2,050-added-token caveat; do not pad automatically, generalize it to Cloud, or treat announced January 12, 2027 Cloud changes as already available. [Developer guide](https://aistudio.google.com/docs/caching).
4. **Explicit mode is provider/API-specific:** the native OpenAI no-marker/no-cache warning is now scoped. Qwen4 Chat can fall back to implicit caching without manual markers; its Responses contract differs. [Alibaba primary guide](https://www.alibabacloud.com/help/en/model-studio/explicit-cache-qwen4). This finding does not grant new automatic Qwen runtime support.
5. **Observer versus recipe:** bundled callbacks observe final logical requests, not deployment attempts or batch lines. Native batch-envelope normalization is a separate supported helper. Broader observation recipes require a separately verified integration.
6. **Batch and warming:** native Anthropic batch processing rejects zero-output prewarming, and concurrent processing makes cache reuse uncertain. Do not transplant synchronous warming recipes into batches. [Anthropic batch guide](https://platform.claude.com/docs/en/build-with-claude/batch-processing).

7. **Registry synchronization:** integration tests caught stale CLI metadata after the canonical update. Generation now includes the CLI registry, with exact-byte mutation tests covering LF and CRLF alongside plugin copies.

## Further opportunities and limits

- Cache-miss diagnostics, deferred tool loading, appended configuration updates and supported Claude system/tool updates refine existing techniques. They are advisory opportunities, not newly implemented automatic rewrites. See R01/R02/R05.
- Prefix-aware deployment/pod affinity merits an explicit recipe or a separately reviewed technique entry. Distinguish provider keys, deployment selection and pod selection; retain health, capacity, authorization and model-quality constraints. Affinity is not evidence of provider cache residency. See R07/R11.
- Kimi protocol-specific controls, Cerebras hot-key/admission budgets and Groq post-processing refunds are recorded as leads requiring their remaining independent checks before canonical promotion. See R06.
- LiteLLM 1.111.1 helper observations reproduce a Vertex explicit-cache order change and persistent Bedrock tool-name reverse mapping. These are pinned helper observations, not full-proxy or paid-provider reproductions. A merged fix is not necessarily in the release. See R08.
- Lookup-window descriptions and some content-level TTL declarations still conflict across official sources; unsupported numerical conclusions remain excluded.
- Cache-debt-aware model routing and reusable compression are candidates for dedicated recipes, not validated automatic rewrites. Backend KV-cache papers are not equivalent to controls exposed by hosted APIs; source scope and inspection limits are recorded. See R10.
- Streaming timing: relay first-body-byte timing is distinct from decoded first-output and inter-chunk timing. The latter require a separate tested measurement path. See R11.

## What is still unverified

Paid provider calls: **0**. Production provider/model/API/deployment forwarding, actual cache/cost/latency gains, real answer-quality equivalence and model-judge calibration remain unverified. Codex host execution remains unverified; documented portable packaging is distinct from execution. No such result is inferred from the synthetic benchmark, current docs, mocked SDK tests, HTTP 200, or agent completion.

## Website and validation evidence

The initial anonymous site check returned HTTP 200 and matched generated HTML byte-for-byte; all 28 technique IDs and 58 claim IDs were present. Final post-publication link, fragment, content-parity, CI and package checks are recorded separately in the follow-up verification report. Read their actual denominators and remaining limits rather than inferring that every external link or live provider was exercised.

- [Project checks and their actual logs](https://github.com/sandeshbagmare/litellm-cache-optimizer/actions/workflows/ci.yml).
- [Pages build and deployment logs](https://github.com/sandeshbagmare/litellm-cache-optimizer/actions/workflows/pages.yml).
