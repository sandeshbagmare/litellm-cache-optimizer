# Focused independent coverage review

Reviewer: `/root/verify_adversarial_evidence`. New review stage began **2026-11-29T08:22:32.662222+00:00**; completed **2026-11-29T08:26:54.687573+00:00**.

**Result: no blocking overclaim found in the reviewed canonical changes or coverage matrix.** The matrix labels are acceptable under its explicit bounded-helper definition and must retain their inline scope limits. This is source/document review, not a new production acceptance result.

## Exact scope and checks

Reviewed `knowledge/notes/V01-user-verification-2026-11-29.md`, the eleven records in `CANONICAL-CHANGES.json`, current canonical data, relevant current implementation paths and existing R01-R12 assessment records. No broad research, external recrawl, paid requests, product changes or test-suite reruns were performed in this stage. The earlier R12 research and142tests were not repeated.

Fresh read-only self-checks established:

- The matrix has **28 unique IDs**, exactly matching all canonical technique IDs and titles.
- Its actual status counts are **7 Implemented,11 Partial,10 Guidance**.
- The twelve existing assessment JSON files contain **58 unique claim IDs**, exactly matching the canonical claim universe: **56 confirmed,1 changed,1 unverified**. There are no duplicate or missing IDs. The changed claim is`AZURE_OPTIONS`; the unverified claim is`EVIDENCE_DEPENDENCY_COVERAGE`.
- All eleven `CANONICAL-CHANGES.json` new records exactly match their current canonical counterparts. Only`AZURE_OPTIONS` changes an assertion; the other ten changes affect source metadata, limits or procedures.

These are structural and review observations; they do not convert a recorded assessment into proof of source truth or live behavior.

## Implementation classifications

The seven Implemented labels describe the bounded helper named in each row, not the complete provider ecosystem or every step in its broad technique:

| Technique | Reviewed implementation basis | Scope decision |
| --- | --- | --- |
|T_USAGE_NORMALIZATION|`src/cacheopt/usage.py:581-650`; native mappings and safe unsupported-format behavior; existing`tests/test_usage.py`|Accept. Tested formats and unknown-preserving behavior, not universal provider support.|
|T_RESPONSE_SEPARATION|`src/cacheopt/dashboard.py:200-239,358,451`; `tests/test_dashboard.py:97-100,342-348`|Accept. Explicitly labelled response-cache traffic is separated; event provenance must be trustworthy. This does not assert automatic callback cache-layer identification.|
|T_PREFIX_REGRESSION|`src/cacheopt/regression.py:141-170,276-316`; `src/cacheopt/common.py:23-28`|Accept. Scoped exact-byte HMAC at a declared boundary; neither wire interception nor provider residency proof.|
|T_BASELINES|`src/cacheopt/regression.py:221-245,276-285`; existing candidate/replacement tests around`tests/test_regression.py:107-123`|Accept. Candidate and approval/check states are separate; reviewer identity remains unauthenticated.|
|T_ALERTS|`src/cacheopt/dashboard.py:270-332,378-387`; `src/cacheopt/observer.py:166,309-340,371-400`|Accept only as the row's bounded diagnostic findings and exposed health counters. Findings are explicitly hypotheses with minimum samples, not configurable enterprise alerting or causal diagnosis.|
|T_NATIVE_PRESENCE|`src/cacheopt/usage.py:581-650`; `tests/test_usage.py:46-106`; `tests/test_dashboard.py:211-222,374`|Accept for tested mappings and SDK presence metadata. It is not proof that a reconstructed object preserved original wire presence.|
|T_SAFE_TRANSFORMATION|`src/cacheopt/transform.py:104,325-436,465-593`; existing exact rollback/encoding/guard tests|Accept. One supported accepted-only JSON sorting operation with an existing-style guard and guarded rollback, not arbitrary source rewriting or quality equivalence.|

The eleven Partial labels are conservative and accurately disclose missing automatic or live surfaces:

- Static prefix and serialization rows match`scanner.audit`(`scanner.py:1064-1159`) and the single`json_sort_keys` transformation constraint.
- Callback, retries and batch rows now match`src/cacheopt/integrations/litellm.py:4-6,80-133`: final logical request observations, normalized provenance, no deployment-attempt hooks or batch-line collector. Manual batch-envelope normalization is a distinct helper.
- Stream observation matches the bounded local relay in`gateway.make_server`(`gateway.py:219-516`) and native/normalized usage handling; no live provider-protocol matrix is claimed.
- Quality and measurement rows match`regression.evaluate_quality`(`regression.py:349-434`), synthetic`benchmark.run_benchmark`(`benchmark.py:190-295`) and the opt-in live runner(`benchmark.py:298-348`), whose outputs preserve unavailable production evidence.
- Wrapper, tenant/privacy and refresh rows correctly defer arbitrary passthrough, external authorization and semantic source assessment. Relevant bounded helpers are`routing.py:363-556`, scoped HMAC/observer behavior, and`evidence.py:164-173,331-431`.

The ten Guidance labels are appropriately conservative: cache endpoints, TTL/warming, provider keys, explicit object lifecycle, append-only history, volatility layering, stable tools, compaction, benchmark isolation and cache-aware RAG ordering do not acquire automatic implementations merely because their procedures are documented. The automatic transformation allowlist remains narrowly constrained.

## Canonical scope review

- **Azure correction:** the new Standard PAYG GPT-5.6+/PTU-M GPT-6+ distinction and request-level Chat30m versus supported Responses/Decisions12h wording agree with R05's captured guide/REST evidence. The corrected scope no longer implies a uniform deployment floor. `AZURE_USAGE` separately warns that PAYG billing examples do not establish PTU-M monetary pricing. Installed forwarding and live behavior stay unverified.
- **OpenAI prefix note:** GPT-6.2+ Responses instruction placement is explicitly model/API-specific, adds no permission to change roles automatically, and leaves conflicting lookup-window numbers excluded. R02 and the independent OpenAI reviews are the dated provenance; this stage did not recrawl those sources.
- **Gemini note:** the2,050-added-token caveat is confined to the Developer multi-turn context described by R03; padding and cross-API generalization are expressly rejected. The January12,2027 Cloud date is explicitly future relative to November29,2026; no future capability is presented as available.
- **Batch note:** the synchronous-versus-batch prewarming distinction follows R08's recorded guidance. It does not grant generic batch support or a provider-independent billing rule.
- **Snapshot citation:** the canonical Syrupy source matches the current official repository URL recorded in R09, which also records an immutable README capture; this is source metadata correction, not an assertion change.
- **Technique caveats:** OpenAI's no-marker failure is no longer universalized. Callback/batch/request-attempt boundaries are explicit at the relevant canonical procedures, and a merged upstream fix is not treated as proof about the installed release. These resolve R12's earlier presentation concern without expanding runtime capabilities.
- **Evidence policy:** the project-defined dependency-coverage rule remains flagged/unverified as external authority. The report does not falsely claim58/58 externally confirmed or advance a successful full-refresh date.

## Nonblocking clarity suggestion

Add **Python source** to the static-audit row and **Python `json.dumps(...,sort_keys=True)`** to the serialization row. The current entries do not falsely promise other languages, but explicit target-language scope would avoid confusing a Python runtime requirement with multi-language target analysis. This is wording clarity, not a request for new language support.

Retain the existing legend and per-row caveats when summarizing the7/11/10counts. In particular, never shorten that summary to?seven whole techniques fully implemented?or treat all28as automatic optimizations. Keep final CI/package/deployment checks separate and record them after they actually execute.

## Snapshot hashes and limits

- coverage note:`9a1a0cb70dde14abc470c57d2f1f5e59854c82664d650686d7c0c1c7d85f0de3`
- canonical knowledge:`1f3a42c02c03068ee26ff7ae03c5d1aeb804e7ea8c129cab0a760d840b74ee41`
- change register:`d52f48f1df20b06675e162ed167c90b3571396c0653ff3f00aff3a4bd795324a`

The parent owns generated outputs, complete gates and publication. No current live-site, host-execution, paid-provider, quality-equivalence or deployment-success result is asserted by this prepublication review.
