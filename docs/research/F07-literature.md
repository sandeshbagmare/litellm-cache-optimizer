# F07 ? ContextPilot source lead closed; final bounded literature disposition

Owner: `/root/final_literature`. Claimed/completed: **2026-11-29**. All links below opened through the web tool on that date. Read AGENTS, STATUS, TASKS, R10, R10b and S07 before work. Research only: no product code, dependency installation, live-provider calls, GPU experiment, or reproduction of upstream results. Lead serializes shared coordination updates.

## Verdict

The EfficientContext/ContextPilot lead is **investigated**, not an abstract-only citation anymore. Actual source confirms context reordering, prompt annotations and reference-based deduplication. This closes S07's queued implementation lead. It does **not** supply a generally semantics-preserving automatic prompt rewrite. No new safe optimization family beyond S07's already review-required evidence ordering/deduplication was found in this bounded follow-up. Source-specific implementation hazards below refine the existing quality/history/privacy gates; they are not accepted as new cache guarantees.

This note alone does not certify whole-program research saturation. Unrelated engine, source-pinning and live-measurement leads remain with their owners.

## Primary evidence and exact inspected implementation

Every source has retrieval date **2026-11-29**. Current `main` URLs are mutable; immutable commit was not established. Confidence is high for the inspected code and paper statements, not for any target application's quality or hosted-cache residence.

### F07-01 ? Correct project and separate name collision

- Conference record: https://proceedings.mlsys.org/paper_files/paper/2026/hash/b0131b6ee02a00b03fc3320176fec8f5-Abstract-Conference.html . Authors Jiang, Huang, Cheng, Deng, Sun and Mai; title *ContextPilot: Fast Long-Context Inference via Context Reuse*; links the EfficientContext repository. This is the MLSys context-reuse system.
- Separate primary record: https://arxiv.org/abs/2608.28476 . Pan, Pei et al., *ContextPilot: Teaching Agents for Proactive Context Management via Fine-grained RL*, submitted 2026-08-28; planning/memory/offloading and training, linking Tencent's different repository.

Disposition: use author/repository/paper identity in the bibliography, not the short project name alone. Do not import trained-agent results into prefix-cache claims. **Confidence: high** for disambiguation from both primary records.

### F07-02 ? Actual online ordering and state tracking

Source: https://raw.githubusercontent.com/EfficientContext/ContextPilot/main/contextpilot/server/live_index.py . Inspected `ContextPilot.reorder`, `optimize`, `deduplicate`, `build_incremental`, `_reorder_with_prefix` (approximately lines 209?625).

Paraphrase: online alignment searches the context index, moves shared documents into a matched prefix, inserts state and schedules requests. `reorder` records seen documents under an explicit conversation key or a shared default; it warns about mixing default and explicit keys. Deduplication requires known conversation history and substitutes reference hints. `_reorder_with_prefix` uses a set to avoid repeating matched prefix elements: duplicate multiplicity cannot be presumed preserved by that helper.

Implications: preserve multiplicity when it matters; validate an explicit conversation namespace; prove earlier referenced content is still actually present in the model input after truncation/compaction. An index entry is not proof of hosted KV residency. These are design deductions, not provider facts. **Confidence: high** for source; unmeasured target behavior.

### F07-03 ? Prompt annotation is an actual wording change

Source: https://raw.githubusercontent.com/EfficientContext/ContextPilot/main/contextpilot/api.py . Inspected `_build_system_prompt`, `optimize`, `optimize_batch` (approximately lines 28?148).

Paraphrase: the builder numbers reordered documents, reconstructs an importance ranking using a dictionary keyed by document text, and adds instructions telling the model to prioritize that ranking. It constructs system/user messages. The batch convenience function uses a fresh instance to avoid sharing singleton conversation state. Duplicate equal document strings map to their last numbered position in the dictionary.

Disposition: never apply this builder to an existing system prompt automatically. Annotation, reordering and role changes need explicit review plus application-specific quality tests. Original document identities, multiplicity, trust level and priorities must be modeled separately. **Confidence: high** for inspected implementation; no claim these choices fail every workload.

### F07-04 ? Actual tool-content deduplication is lossy transformation, not ordinary prefix caching

Source: https://raw.githubusercontent.com/EfficientContext/ContextPilot/main/contextpilot/dedup/block_dedup.py . Inspected `_content_defined_chunking`, `_hash_block`, `_dedup_text`, `_prescan_system_blocks`, `_rebuild_json_content`, `_register_blocks_only` (approximately lines 51?242).

Paraphrase: content-defined line chunks are compared after normalization that strips line-number prefixes. Later repeated blocks can be replaced with short references to earlier results; JSON-wrapped text can be parsed and serialized again. A first canonical copy can be registered without editing it. Character savings are tracked, not authoritative provider token savings.

Disposition: do not adopt the normalizer as semantic equivalence: line numbers, repeated text, JSON presentation and exact output may matter to users/tools. Keep this as review-required history compression with exact retained-source checks and answer-quality evaluation. Core optimizer must not silently enable it. **Confidence: high** for inspected code, no tests executed.

### F07-05 ? Paper qualifies broad quality headline

Author paper: https://proceedings.mlsys.org/paper_files/paper/2026/file/b0131b6ee02a00b03fc3320176fec8f5-Paper-Conference.pdf . Inspected sections 3.2, 5.3 and 6 (PDF pages 5, 7?9).

Paraphrase: the detailed study acknowledges quality perturbation from alignment and deduplication; annotations convey original relevance and locations in retained history to compensate. Its results support bounded empirical behavior, not formal equivalence. Reference-based removal depends on the earlier content remaining available. No speedup or accuracy figure is adopted as this project's measurement.

Disposition: retain S07's advisory classification. Benchmark exact paired application outcomes, include order-sensitive tasks, use original-versus-optimized prompt construction, and record changed system instructions explicitly. **Confidence: high** for described limitation; no independent reproduction.

### F07-06 ? Index state and installation are intrusive enough to require separate opt-in

Source: https://raw.githubusercontent.com/EfficientContext/ContextPilot/main/pyproject.toml , `[tool.setuptools.data-files]`; source https://raw.githubusercontent.com/EfficientContext/ContextPilot/main/contextpilot/__init__.py , lazy export map; official API docs https://efficientcontext.github.io/contextpilot-docs/reference/api .

Paraphrase: packaging includes a Python startup hook file; exports resolve to live index/ordering/dedup modules. Official API documents explicit index eviction notifications and reset. The source findings were obtained by reading code, without installing or executing it.

Disposition: no transitive dependency or automatic hook adopted. Optional future integration must be isolated, version-pinned, explicitly reviewed and wire-tested. Stale index handling is already a known S07 concern. **Confidence: high** for inspected source and documentation, medium for unspecified installed versions.

## Tests and failure cases for the existing build plan

These are proposed checks, not performed experiments:

1. An evidence-ordering proposal preserves the exact selected document identities, content revisions, trust boundaries and duplicate multiplicity unless separately approved.
2. Original retrieval priority is retained as explicit data; adding an annotation is a visible semantic-risk change, not free stability repair.
3. A deduplication reference is rejected when the original block has been compacted, truncated, moved out of request history, or belongs to another conversation.
4. Tool results with line numbers, duplicate facts and JSON whitespace-sensitive consumers remain unchanged by default.
5. Offline scheduling is limited to independent ready work; never reorder tool side effects or dependent turns.
6. Character counts and modelled document overlap never become reported cached-token or latency measurements.

Actual upstream test code was not located within the bounded read after repository tree/API retrieval failed and guessed test paths returned 404. No claim of upstream tests passing is made. This does not block the source-level review-only disposition because it adopts no implementation and promises no efficacy.

## Lead closure and coordination update

- Close S07 lead 3 (EfficientContext actual implementation inspection): **investigated; advisory-only; no automatic adoption**.
- Record the distinct Tencent name as a disambiguated bibliographic lead; no training integration in core.
- No newly discovered generally safe prompt-only optimization from this bounded task. Source guards elaborate existing ordering/history/quality concerns.
- Do not reopen architecture merely to copy this system's hooks, compression or prompt builder. Maintain the current accepted-only, source-backed, quality-tested design boundary.
- Mark F07 in review; output this file; lead appends LOG and updates index/board. No shared edits or commit by this agent.
