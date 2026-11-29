# R10b - Current SGLang source: prefix identity, namespaces and scheduling

Owner: /root/papers/sglang_source. Retrieval date for every source: **2026-11-29**. Scope: read-only inspection of public primary source and official documentation; no runtime experiment, deployment measurement, or product implementation. Shared coordination remains owned by the lead.

## Evidence limits

The links below target mutable `main` and rolling documentation, not an installed release. Confidence is high for the inspected text and code paths, medium for any unspecified deployment. Attempts to retrieve a commit SHA through GitHub's commits API and history page were unavailable in the browser tool. Pin the actual deployed version and repeat these checks before encoding assumptions. Raw source was retrieved through the web browser; shell network access was not used.

## SG01 - Prefix matching is token based and explicitly namespaced

Confidence: **high** for inspected `RadixKey` / `RadixCache`; deployment applicability version dependent.

Primary source: [radix_cache.py](https://raw.githubusercontent.com/sgl-project/sglang/main/python/sglang/srt/mem_cache/radix_cache.py), inspected `RadixKey.__init__`, `__getitem__`, `_check_compatible`, `match_at`, `child_key_at`, `page_aligned`, and `RadixCache.match_prefix` (approximately lines 55-228, 339-387).

- Identity includes token IDs, `extra_key`, and `cache_salt`; empty salt normalizes to `None`.
- `child_key_at` returns `((extra_key, cache_salt), token/page)` when salted; otherwise the token/page alone or `(extra_key, token/page)`.
- Direct key comparison rejects unequal namespaces and unequal bigram modes. Key slicing preserves both namespaces.
- Matching follows a common token prefix, floors length to `page_size`, and returns zero for disabled/empty cache keys. EAGLE uses a bigram view.
- The source comments distinguish `extra_key` (tree/storage namespace; events expose its LoRA name) from `cache_salt` (tree/storage/events namespace).

Pitfall: identical visible text is insufficient evidence of reusable KV. Namespace and tokenization differences matter. These observations concern prefix KV reuse, not semantic equivalence or stored completion responses.

## SG02 - Request construction adds adapter and media identity

Confidence: **high** for inspected request code; API exposure requires endpoint verification.

Primary source: [schedule_batch.py](https://raw.githubusercontent.com/sgl-project/sglang/main/python/sglang/srt/managers/schedule_batch.py), `Req.__init__` and `Req.bind_multimodal_cache_namespace` (approximately lines 551-561 and 969-983).

`Req.__init__` concatenates non-null `lora_id` onto caller `extra_key`, stores salt normalized with `or None`, and saves the original user salt. For multimodal requests, `bind_multimodal_cache_namespace` derives a salt prefixed `sglang-mm-v1:` from a structured digest of the user salt and ordered media cache identities. Its documented intent is to forgo text-prefix sharing across different media while retaining same-media reuse.

Pitfalls: preserve these fields unchanged through wrappers. Do not implement a different adapter concatenation scheme or reproduce SGLang's internal media digest in a generic client optimizer. Media identity can prevent reuse even before a textually identical prefix reaches its media span.

## SG03 - Normal matching and queue matching carry the same namespace

Confidence: **high**.

Primary source: [mem_cache/common.py](https://raw.githubusercontent.com/sgl-project/sglang/main/python/sglang/srt/mem_cache/common.py), `_req_radix_key` and `match_kv_cache` (approximately lines 121-140, 178-204).

`_req_radix_key` constructs a `RadixKey` with `req.extra_key` and `req.cache_salt`. It can cap the prefix for a sliding-window tail that must be recomputed, and for a supplied maximum length. `match_kv_cache` defaults to input IDs plus output IDs, matches through that helper, and adopts the result into request prefix state. Therefore a theoretical common-prefix length can exceed the usable match returned by this path.

## SG04 - Native input supports explicit classification and salt

Confidence: **high** for inspected input/IPC structures; **medium** for arbitrary OpenAI-compatible gateway forwarding.

Primary source: [io_struct.py](https://raw.githubusercontent.com/sgl-project/sglang/main/python/sglang/srt/managers/io_struct.py), `GenerateReqInput`, `_normalize_extra_key`, `_normalize_cache_salt`, and tokenized request fields (approximately lines 356-357, 913-954, 1197-1224).

The native generation input defines caller `extra_key`; salt normalization accepts a string or per-item string list and rejects a list with the wrong batch length or non-string elements. Empty entries become `None`. Tokenized IPC carries both fields; the salt field is described as isolating otherwise identical prefixes.

Pitfall: presence in a native struct does not establish that LiteLLM or every compatibility endpoint preserves it. This research did not trace a specific gateway's serialized request.

## SG05 - Cache-aware scheduling is configurable and conditional

Confidence: **high** for inspected branches; not a claim about throughput improvement.

Primary source: [schedule_policy.py](https://raw.githubusercontent.com/sgl-project/sglang/main/python/sglang/srt/managers/schedule_policy.py), `SchedulePolicy.calc_priority`, `_should_start_bounded_batch`, `_determine_active_policy`, `_validate_and_adjust_policy`, `_compute_prefix_matches`, `_sort_by_longest_prefix`, `_sort_by_dfs_weight`.

- LPM sorts descending `num_matched_prefix_tokens`, putting temporarily deprioritized request IDs last; DFS delegates ordering to the cache.
- `_compute_prefix_matches` matches input-plus-output tokens. With default thresholds, candidates having at most 32 cached tokens are checked against a temporary waiting-queue radix tree using their first 32 tokens, `extra_key`, and salt. A shared match of at least 32 deprioritizes later candidates so a leader can compute shared KV first.
- Disabled caching adjusts LPM to FCFS. The normal path uses FCFS for LPM/HRRN queues over 128, but `calc_priority` first offers gated bounded LPM windows of 64. That gate excludes hierarchical, SWA, Mamba and session-aware modes, among other conditions.
- Current enums also include HRRN, shortest-prefill-first and UniBoost. Enum presence alone does not establish complete public CLI support.

Pitfall: do not treat LPM as unconditional global sorting, stable completion order, or permission for a client proxy to reorder side-effecting work.

## SG06 - Official defaults do not promise a cache-aware scheduler

Confidence: **high** for the retrieved official table; deployment flags can override defaults.

Primary source: [Server Arguments](https://docs.sglang.io/docs/advanced_features/server_arguments), rows `--schedule-policy`, `--disable-radix-cache`, and `--page-size`.

The documentation lists `fcfs` as scheduling default, `--disable-radix-cache` default `False`, and page size default `1`. Thus prefix caching being enabled does not imply LPM scheduling. The table's schedule-policy choices and the source enum are not perfectly aligned; validate accepted values against the deployed version rather than generating flags from the enum.

## SG07 - Session references affect retention, not prefix-key identity

Confidence: **high** for documented feature and inspected tracking source.

Primary sources: [Session-Aware Radix Cache](https://docs.sglang.io/docs/advanced_features/session_radix_cache) and [unified_cache/session_ref_tracker.py](https://raw.githubusercontent.com/sgl-project/sglang/main/python/sglang/srt/mem_cache/unified_cache/session_ref_tracker.py), `UnifiedSessionRefTracker.session_id_for_req`, `register_session_ref`, `ensure_session_generation`, `release_radix_session`.

The documented `--enable-session-radix-cache` feature is implemented only by `UnifiedRadixCache`. A top-level `session_id` labels references: every request still supplies its intended full prompt. Finished requests register reusable leaves; `/close_session` removes references without immediately freeing KV. Unreferenced KV is preferred for eviction, but referenced KV can still be reclaimed. Full attention, SWA and Mamba track different reusable components.

The tracker takes the top-level session ID or falls back to a request session object's ID. It skips streaming sessions, disabled tracking, closed sessions, stale generations and the root. Closing invalidates the generation and releases references per component; closed-ID tombstones are bounded to 8192. This differs from SGLang's separately composed streaming-session mechanism.

Pitfall: `session_id` is not a substitute for `cache_salt`, tenant authentication, or an isolation policy. Do not merge or invent session IDs to increase apparent reuse.

## SG08 - Cache residence has no fixed lifetime guarantee here

Confidence: **high** for official eviction documentation.

Primary source: [Radix Cache Eviction Policies](https://docs.sglang.io/docs/advanced_features/radix_eviction_policy).

The default eviction policy is LRU. Reclamation considers unlocked leaves with resident KV, and can move up a branch as children disappear. A policy ranks candidates; it neither pins them nor determines how much must be freed. Session preference also remains soft. No fixed TTL or guaranteed retention interval is established by these sources.

## Implications for the exploration gate

The following are design inferences, not measured SGLang outcomes:

- Preserve prompt bytes/order, adapter identity, user salt, media identity, session ID, and endpoint semantics in any future analysis or transformation.
- Treat repeated stable prefixes as opportunities, not guaranteed hits. Record tokenization, effective namespaces, worker routing, capacity/eviction, cache backend, scheduler policy, page size, and release when measuring.
- Measure server-reported usable cached tokens and latency separately from locally estimated shared-prefix length. A client-side radix simulation is not provider measurement.
- No generic Anthropic-style marker injection recommendation follows from these SGLang paths. Native namespace forwarding needs an endpoint-specific test before it becomes an integration claim.

Independent cross-check by /root/papers/sglang_source/sglang_check confirmed the session-reference distinction, FCFS default, and the bounded-LPM exception to a simplistic queue-size fallback claim. No product files were changed.
