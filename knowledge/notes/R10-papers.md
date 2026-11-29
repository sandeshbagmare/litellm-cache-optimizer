# R10 — Academic literature and inference-engine transfer boundaries

Owner: /root/papers. Claimed: 2026-11-29. State: complete, pending lead review.
Retrieval date for every source below: **2026-11-29**. Research only; no product implementation, no live-provider experiment, no claimed speedup for this project.

## Findings and accepted claims

### P01: Exact prefix reuse depends on all earlier tokens — high confidence

Current vLLM `hash_block_tokens` hashes `(parent_block_hash, current_block_token_ids, extra_keys)`. `generate_block_hash_extra_keys` includes tagged LoRA data, multimodal identifiers, the first block's nonempty request `cache_salt`, and hashes for prompt embeddings. The parent chain propagates a changed salt or changed early block through later keys. Multimodal placeholders alone therefore do not fully determine reuse. Source [S1], functions at lines 615–706; independently described in [S2].

Technique: measure common prefixes at the actual provider-facing/tokenized boundary and preserve identical rendering of shared content. Do not assume reordered JSON keys are ignored by a provider. A routing hint is not a replacement for cache identity or authorization. The latter recommendations are deductions from the source, not new claims about hosted providers.

### P02: Full blocks and final-token work limit apparent hits — high confidence, vLLM implementation-specific

vLLM `KVCacheManager.get_computed_blocks` uses the request's maximum cache-hit boundary and `coordinator.find_longest_cache_hit`. Source comments explain that the last token must be recomputed to obtain logits, possibly requiring a whole aligned block. Prefix lookup can be disabled for prompt-logprobs or certain pooling paths. `get_num_cached_tokens` is a probe without references, allocation, or events. Source [S3], lines 244–327.

Technique: never set a universal target of 100% provider-reported cached input. Record engine/model/attention architecture, block alignment and request flags before diagnosing a partial hit. This is an implementation deduction, not a universal provider rule.

### P03: Privacy isolation needs an explicit trust domain — high confidence, vLLM-specific evidence

The current vLLM test `test_prefix_caching.py` constructs identical common-prefix requests with `salt1` and `salt2`. Same-salt reuse returns three blocks; different-salt reuse returns zero. Source [S4], lines 3634–3722. Official design docs say salting limits sharing to requests agreeing on a salt [S2].

Technique: use a non-secret stable domain identifier only when the serving system enforces which domain a caller may use. A client-chosen value alone is not authorization; do not label `prompt_cache_key`, or a copied salt, a privacy boundary without verifying its enforcement. That caution is a security deduction. The source test establishes isolation behavior, not authentication or resistance to every side channel.

### P04: Cache-aware scheduling transfers with a fairness constraint — high confidence

SGLang's paper uses a radix tree for multi-level prefix sharing and longest-shared-prefix-first scheduling. Its offline optimality statement requires cache capacity at least the maximum request length. The authors explicitly acknowledge possible starvation under greedy scheduling. The paper's cache-hit metric is cached prompt tokens divided by prompt tokens. Source [S5], sections 3.2 and A.3.

Technique: applications controlling a queue can group already-ready, semantically independent requests by stable prefix, but must bound waiting/reordering and measure tail latency. Do not reorder sequential tool actions, conversational turns or dependency-constrained tasks. This application-level transfer is an inference, not a guarantee that hosted API routing uses the same scheduler.

### P05: Prefix locality and load balancing compete — high confidence

Preble co-optimizes shared KV-state reuse and load distribution. Its E2 policy chooses reuse when saved prefix work dominates new work, considers recent load and eviction/recomputation cost, and redistributes or replicates hot prefixes when overloaded. The local scheduler adds priority quotas to mitigate starvation. Source [S6], sections 4.2–4.3.

Technique: benchmark stable keys, bounded deterministic sharding, and existing routing controls under measured load. Do not maximize hit rate while ignoring queueing or p95/p99. Provider-specific key limits and routing semantics require separate provider evidence; the paper supplies no universal hosted-API RPS threshold.

### P06: Non-prefix KV reuse is a different engine capability — high confidence

CacheBlend addresses RAG chunks reused outside a prompt's prefix. Independent chunk KV state omits attention to preceding chunks; the method selectively recomputes token KV state and pipelines that work with retrieval. Its evaluation includes output-quality differences as well as latency. Source [S7], sections 3.3, 4 and 7.

Technique: list CacheBlend/LMCache as an advanced self-hosted engine option; do not synthesize a generic LiteLLM parameter that promises arbitrary chunk reuse. Do not claim output equivalence from the abstract's broad accuracy wording: section 7 reports small nonzero quality differences. Reordering RAG chunks to improve prefix hits must be reviewed for ordering effects and task quality.

### P07: Prompt Cache modules do not imply a safe prompt-only rewrite — high confidence

Prompt Cache uses a schema and assigned position IDs for modular attention-state reuse. Its implementation needs architecture support for discontinuous position IDs. Section 3.3 explicitly says attention masking between modules can improve or degrade output quality, depending on semantic independence; scaffolds trade extra memory for consistency. Source [S8].

Technique: retain this as research background and a potential self-hosted integration lead. Do not automatically split a production prompt into independently encoded modules or claim identical model behavior. The paper's module mechanism cannot be enabled merely by moving messages in a hosted API request.

### P08: Prompt compression is separate from prefix stability — high confidence for method, inference for caching interaction

LLMLingua is a learned prompt-compression method with a budget controller, iterative token-level selection, and distribution alignment. It evaluates compressed prompts on particular datasets; it is not a universal preservation proof. Source [S9]. Changing an early compressed prefix necessarily changes the corresponding exact-prefix key in vLLM [S1].

Technique: exclude prompt-wording compression from this optimizer's automatic changes. If a future separate feature adds compression, version/cache its outputs deterministically and measure quality, compression latency, cached-token share and total billed cost together. Shorter prompts alone do not establish a caching improvement. This product recommendation follows the requested scope and exact-key mechanics.

### P09: Response caches and prefix caches have different correctness contracts — high confidence

LiteLLM's current response-cache docs distinguish returning a prior complete response instead of calling the API from provider prompt caching. Exact response caches hash the whole request; semantic caches use embedding similarity above a threshold. Source [S10], lines 119–137.

Technique: record response-cache hits separately from provider cached input tokens. An exact or semantic response hit does not demonstrate provider prefix reuse. Keep semantic caching opt-in and independently scoped by tenant, permissions, tool state and freshness; it must not silently replace agent execution. Scope requirements are a correctness recommendation, not proof that a default backend supplies them.

### P10: Shared cache timing can expose prompt information — high confidence, evidence from specific systems

NDSS 2025's "I Know What You Asked" investigates prompt leakage from KV sharing in multi-tenant inference [S11]. NDSS 2026's "Cache Me, Catch You" studies inference-time prefix and semantic cache security [S12]. These papers establish that cache privacy deserves explicit testing; they do not prove every current hosted provider is vulnerable.

Technique: include timing and trust-domain checks for self-hosted cross-tenant sharing; retain provider-specific privacy statements only when verified separately. Do not promise that prefix equality, hashing, or salting alone prevents every information leak.

## Source catalogue

Every URL is a primary paper, official source file, official implementation test, or official documentation. All retrieved 2026-11-29. `main` source URLs are moving targets and should be pinned to a release/commit before a durable implementation contract is published.

- **S1:** vLLM current source, [`kv_cache_utils.py`](https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/v1/core/kv_cache_utils.py). Inspected `generate_block_hash_extra_keys`, `hash_block_tokens`, `request_block_hasher`, `frontend_block_hashes`. High confidence for observed current source.
- **S2:** vLLM [Automatic Prefix Caching design](https://docs.vllm.ai/en/stable/design/prefix_caching/). Covers chained hashes, extra key components, full-block reuse, salt trust groups, multimodal identity and eviction. High confidence for docs at retrieval; provider generalizations on the page are not adopted.
- **S3:** vLLM current source, [`kv_cache_manager.py`](https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/v1/core/kv_cache_manager.py). Inspected `get_num_cached_tokens`, `get_computed_blocks`, lookup suppression and final-token comments. High confidence for source, not a guarantee across engines.
- **S4:** vLLM current tests, [`test_prefix_caching.py`](https://raw.githubusercontent.com/vllm-project/vllm/main/tests/v1/core/test_prefix_caching.py). Inspected salt-key expectations and same/different-salt assertions, lines 3634–3722. Tests read, **not executed locally**.
- **S5:** Zheng et al., [SGLang: Efficient Execution of Structured Language Model Programs](https://arxiv.org/html/2312.07104v2), revision 2024-06-06. Inspected RadixAttention, cache-aware scheduling and offline optimality conditions. High confidence; reported performance is paper-specific and is not a project benchmark.
- **S6:** Srivatsa et al., [Preble: Efficient Distributed Prompt Scheduling for LLM Serving](https://arxiv.org/html/2407.00023v1). Inspected E2 reuse/load tradeoff, eviction cost, replication and fairness. High confidence for method; no live reproduction.
- **S7:** Yao et al., [CacheBlend: Fast Large Language Model Serving for RAG with Cached Knowledge Fusion](https://arxiv.org/html/2405.16444v3), revision 2025-04-03. Inspected cross-attention limitation, selective recomputation and detailed evaluation. High confidence for described method. Author-linked code repository: [LMCache](https://github.com/LMCache/LMCache).
- **S8:** Gim et al., [Prompt Cache: Modular Attention Reuse for Low-Latency Inference](https://arxiv.org/html/2311.04934v2), revision 2024-04-25. Inspected schema/position handling, module masking quality caveat and architecture adaptations. High confidence.
- **S9:** Jiang et al., [LLMLingua: Compressing Prompts for Accelerated Inference of Large Language Models](https://arxiv.org/abs/2310.05736), revision 2023-12-06. Method and scope from authors' abstract. High confidence for description, no general semantic-equivalence claim.
- **S10:** LiteLLM official [response caching documentation](https://docs.litellm.ai/docs/proxy/caching). High confidence for distinction; implementation compatibility must be verified against installed LiteLLM version.
- **S11:** Wu et al., NDSS 2025, [I Know What You Asked: Prompt Leakage via KV-Cache Sharing in Multi-Tenant LLM Serving](https://www.ndss-symposium.org/ndss-paper/i-know-what-you-asked-prompt-leakage-via-kv-cache-sharing-in-multi-tenant-llm-serving/). Author/conference primary record, high confidence for existence and research scope.
- **S12:** Wu et al., NDSS 2026, [Cache Me, Catch You: Cache Related Security Threats in LLM Serving Frameworks](https://www.ndss-symposium.org/ndss-paper/cache-me-catch-you-cache-related-security-threats-in-llm-serving-frameworks/). Author/conference primary record, high confidence for existence and research scope.

## Contradictions to record

1. **Broad quality summaries versus detailed results:** CacheBlend abstract says no compromise in quality; detailed section 7 reports small nonzero differences. Adopt the measured qualified statement, not universal equivalence. Prompt Cache likewise has an explicit module-masking caveat despite its abstract's accuracy summary. Resolution: no automatic modular/non-prefix inference transformations.
2. **"Cache isolation" versus authentication:** vLLM proves salt equality affects reuse; the inspected function never authorizes a caller's chosen salt. Resolution: require server-enforced trust domains, do not market arbitrary client keys as access control.
3. **Documentation defaults versus observed version:** vLLM stable documentation mentions SHA-256 defaults and current source supports tagged extra keys. Do not extrapolate this to old releases or other engines. Resolution: pin version when generating configuration; no minimum-version rule accepted from this note alone.

## Open leads and disposition

- **R10b**: dedicated child `/root/papers/sglang_source` is independently inspecting current SGLang radix key/salt/session and scheduling code. Output: `knowledge/notes/R10b-sglang-source.md`; parent lead must add board entry. In progress at this note's creation.
- LMCache/CacheBlend current integration has moved: historical `dev/lmcache/v1/compute/blend/blender.py` returned 404. Official current [multiprocess docs](https://docs.lmcache.ai/mp/index.html) describe `--engine-type blend`. **Queued lead**, do not ship unverified old paths/configuration. This track did not inspect current blender implementation.
- [KVGov](https://arxiv.org/abs/2608.09225), 2026 cache-governance paper discovered from a primary arXiv abstract. **Queued lead** for adversarial security survey; not a product dependency or accepted mechanism yet.
- Investigate prompt-logprobs suppression and hybrid/Mamba cache alignment when adding self-hosted provider fixtures; presently documented engine-specific limitation only.

## Experiments and limits

No GPU/server was available within this research track, so no vLLM, SGLang, CacheBlend, or paper benchmark was executed. Source inspection and read test assertions are evidence, not experimental reproduction. No paper speedup is copied into success targets. The implementation should use a labelled deterministic local model of prefix keys for unit tests and optional live-engine/provider measurements for efficacy.

## Handoff

Recommended core: prefix-stability observation, explicit trust-domain boundary, versioned capability data, separate response-cache and prefix-cache metrics, measured latency including queueing, safe append-only history, and advisory-only handling for compression/non-prefix fusion/queue reordering. All are grounded above with implementation deductions marked.

Task update for lead: R10 complete → in review; output this file; investigated literature, vLLM source/tests and security boundaries; new leads R10b, current LMCache source and KVGov. No shared coordination edits or commits made.

## Follow-up source inspection (2026-11-29)

**S13:** Prompt Cache actual [`promptcache/cache_engine.py`](https://raw.githubusercontent.com/yale-sys/prompt-cache/main/promptcache/cache_engine.py), current main. Read `SchemaCache._process`, `PromptCache.update`, and `CacheEngine.process`. The implementation pre-encodes schema scaffolds using supplied position IDs and `use_cache=True`, stores KV slices per token-sequence object, checks argument token length against schema parameter length, and combines selected cached sequences with uncached argument/trailing tokens. `PromptCache.update` orders selected modules by usage counter before copying device KV data. `CacheEngine.process` returns explicit position IDs and KV tensors, confirming that this is a model-inference integration rather than a LiteLLM request annotation. High confidence for observed source; no code executed. Failure cases observed: missing schema/module/parameter and oversized parameter raise ValueError. Source TODO mentions reducing host-device copies by in-place sorting; this is not evidence of an implemented optimization. No recommendation to reuse its debug logging, GPU-specific timing, or untyped legacy structure.

**LMCache follow-up:** current official MP documentation was opened successfully and names `modules/blend.py`, unified prefix/non-prefix lookup, RoPE registration and sparse prefetch. Guessed raw paths on both `main` and `dev` returned 404, so source confirmation remains open. Do not treat historical issue paths or indexed snippets as proof of the current implementation layout.

### R10b review update

R10b completed and its note exists at `knowledge/notes/R10b-sglang-source.md`. Parent /root/papers read it in full and independently reopened current `radix_cache.py` and official session-aware cache docs. Confirmed distinct salt/extra-key identity and reference-only, soft session retention. Additional subagent source examination covers multimodal namespace, native input validation and conditional LPM scheduling. Accept high confidence for inspected versions; mutable-main pinning remains unresolved. No source or provider runtime experiments were executed.
