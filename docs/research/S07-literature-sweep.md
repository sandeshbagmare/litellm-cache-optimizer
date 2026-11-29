# S07 ? Fresh literature sweep: prompt-layer candidates and experimental isolation

Owner: `/root/sweep_literature`. Claimed/completed and all sources retrieved: **2026-11-29**. State: completed, pending lead review. Read AGENTS, STATUS, TASKS, R10, R10b, R12a and R20 before work. No product code, manifests, live calls, GPU experiments or performance reproduction. Lead serializes shared board/log updates.

## Verdict

**This sweep found material additions, so it is not a no-findings saturation pass.** None establishes a generally safe automatic prompt rewrite. The additions refine the catalogue and benchmark protocol: a concrete prompt-layer RAG-ordering candidate, cross-condition cache contamination, an explicit context-edit break-even analysis, and a newer causal-state warning for non-prefix reuse.

## LIT-S07-01 ? CacheWeaver is a prompt-layer candidate, not semantic invariance

Primary source: Tan, Gu and Li, [CacheWeaver: Cache-Aware Evidence Ordering for Efficient Grounded RAG Inference](https://arxiv.org/html/2606.19667v1), version 1, June 18, 2026. Inspect sections 3.2?3.4, Answer-Quality Invariance Checks, and Limitations. **High confidence in the method and limitations as reported; unverified for this project's workloads.**

Paraphrase: the method retains recently served document sequences in a trie, greedily extends a predicted cached path using remaining retrieved documents, then appends leftovers in retrieval rank. It changes ordering rather than the evidence set or engine. Its recency-based cache state is approximate. Quality checks are bounded; the authors explicitly caution about positional reasoning, reranker order, synthetic/bursty headline traces and limited public slices. Low adjacent reuse leaves little opportunity.

Implementation disposition: add a **review-required/advisory** technique for cache-aware RAG ordering. Compare actual document identities, content revisions and trust scope; preserve the selected set; measure paired application quality and latency on representative traces. Never label a permutation semantics-preserving or promise that a recency trie reflects hosted-provider residency. No project speedup adopted. The article exposed no author-code URL in the inspected text; implementation-source inspection remains a lead rather than a false code-review claim.

## LIT-S07-02 ? Parallel benchmark arms can warm one another

Primary source: Yang et al., [Context Has a Price: Adding and Removing Context for LLM Coding Agents under Prefix Caching](https://arxiv.org/html/2611.22238v1), submitted November 17, 2026. Inspect section 2, Own-cache accounting / Concurrent conditions share caches / When does changing the prompt pay. **High confidence in the paper's reported methodology and warning; no independent reproduction.**

Paraphrase: concurrently executed experimental conditions can share otherwise identical prefixes, causing cache hits to depend on other arms. The paper separates uncached input, cached input and output, and discusses own-run reuse accounting. It also derives, for fixed future actions, that removing B cached tokens before suffix S pays only when R*c*B > (1-c)*S, where R is remaining requests and c is cached/ordinary input price. The condition excludes changed agent behavior and provider-specific write/TTL charges.

Implementation disposition: live before/after harness must declare isolation and cache state; do not run arms sharing prefixes side by side without measuring contamination. Separate namespaces only when the serving contract actually enforces them; a routing hint is not proof. Otherwise use isolated cold/warm periods and disclose residual interference. Label own-prefix overlap a modelled counterfactual, never returned provider usage. Extend context-compaction economics with actual write, expiry, output and subsequent-action costs.

## LIT-S07-03 ? New non-prefix evidence reinforces the engine boundary

Primary source: Zhang, [SAFE-KV: Causal Suffix Repair for Behavior-Preserving Non-Prefix KV Cache Reuse in RAG](https://aclanthology.org/2026.findings-aacl.155/), Findings of IJCNLP-AACL, November 2026, DOI 10.18653/2026.findings-aacl.155. Inspect abstract and authoritative linked PDF, particularly the causal-state contract and operating rule. **High confidence for the conference record/abstract; detailed PDF mechanisms not independently inspected in this bounded sweep.**

Paraphrase: cached document KV depends on earlier context and position. The work compares composed reuse against full prefill on the exact prompt and repairs a causal suffix; its single-request device study chose full prefill under its operating rule. This is not evidence that every repair is faster or that unchanged retrieved text guarantees preserved behavior.

Disposition: catalogue as engine-level background, not a LiteLLM request option. Require exact-prompt behavioral reference plus latency measurements if such a backend is integrated. Existing R10 prohibition on generic chunk-KV stitching remains appropriate. No source code examined and no study numbers copied into project targets.

## LIT-S07-04 ? Hybrid-model reuse cannot inherit Transformer-only assumptions

Primary source: Pan et al., [Marconi: Prefix Caching for the Era of Hybrid LLMs](https://arxiv.org/abs/2411.19379), version 3, April 10, 2025 (MLSys 2025 camera-ready). **High confidence for abstracted mechanism; no implementation or deployment validation.**

Paraphrase: recurrent-layer in-place state updates complicate partial-overlap reuse; the system uses admission/eviction policies informed by reuse scenarios and compute savings per memory footprint. This supports model/engine-specific capability boundaries, not an application-level algorithm we can activate through a generic hosted parameter. Add to bibliography and self-hosted advanced reading. Existing R10 engine-specific caveats already cover the implementation consequence.

## Citation following and disambiguation

The CacheWeaver bibliography led to two additional primary records:

- [ContextPilot: Fast Long-Context Inference via Context Reuse](https://proceedings.mlsys.org/paper_files/paper/2026/hash/b0131b6ee02a00b03fc3320176fec8f5-Abstract-Conference.html), Jiang et al., MLSys 2026: context index, alignment/de-duplication and quality annotations, author repository https://github.com/EfficientContext/ContextPilot. **High confidence for conference abstract only.** This is distinct from Tencent's later RL-based ContextPilot (different authors, topic and repository), which search also surfaced. Do not merge them by name.
- [Cache-Craft](https://arxiv.org/abs/2502.15734), Agarwal et al., 2025: chunk KV reuse with recomputation, placement/eviction management. **High confidence for primary abstract only.** It remains an engine/cache-manager technique rather than a safe prompt-only annotation. Source implementation not inspected.

These sources warrant catalogue entries or explicit disposition. Their abstract performance figures are not project results. Exact implementation and annotation behavior remains unverified until actual code/tests are inspected; do not encode the README claims as API contracts.

## Keepalive and bounded safe scope

Opened the current [Anthropic prompt-cache guide](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) as an official follow-up, but did not extract fresh TTL/pricing rules in this sweep. Provider keepalive economics therefore remain owned by R01/R08/R09 and their scoped dated facts; no new universal interval or free-warmup claim is accepted here. A warmup recommendation still needs measured expected reuse, actual write/read/response charges, limits and provider-specific retention behavior.

No newly found technique can be enabled automatically while claiming that prompt semantics are unchanged. Stable construction, accepted-only changes, independent quality checks, and explicit limits remain the conservative core. This bounded finding does **not** claim that all literature or public implementations are exhausted.

## Leads and exact handoff

1. **High, new:** add concurrent-arm cache contamination check and isolation method to benchmark design; owner measurement/build lead. Source LIT-S07-02.
2. **Medium, new:** catalogue cache-aware evidence trie ordering with mandatory quality review and residency uncertainty; owner planner/docs. Source LIT-S07-01.
3. **Medium, queued:** inspect actual EfficientContext/ContextPilot ordering/de-duplication/annotation code and tests before adoption; paper and author repository above. It is useful prior art, not a verified API contract yet.
4. **Low, investigated/disposition:** Marconi and Cache-Craft are engine-specific background; no prompt-only automatic implementation follows from abstracts.
5. **Low, investigated/disposition:** SAFE-KV adds behavioral caution; detailed engine integration out of core scope, retain bibliography/limitations.

Coordination update: S07 completed ? in review; output `knowledge/notes/S07-literature-sweep.md`; add the first three leads. Source facts are attributed, project choices marked as dispositions. No shared-file edits or commits.
