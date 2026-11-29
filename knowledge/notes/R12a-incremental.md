# R12a — Incremental builds and query-plan caching: transferable principles

Task: R12a. Owner: /root/architecture/incremental_cache. Claimed: 2026-11-29. State: completed for parent review. Exploration only; no product design committed.

All sources below were retrieved 2026-11-29. These are adjacent-system facts, not claims about a hosted LLM provider. Confidence is high for the directly observed source behavior; transfer recommendations are explicitly inferences requiring target-provider verification.

## Source-backed findings

### I01 — Parameterization is not the same as response reuse

PostgreSQL 19 PREPARE separates statement parsing/analysis/rewrite from later execution with supplied parameter values. Statements can use generic or parameter-specific custom plans, are scoped to the database session, and are discarded at session end. DDL/statistics changes and search_path changes can trigger re-analysis/re-planning. A documented corner case is creation of a same-named table earlier in an unchanged search_path: it does not itself force reparse. Confidence: high, official current documentation, also independently corroborated by source below.

Evidence: [PostgreSQL current PREPARE](https://www.postgresql.org/docs/current/sql-prepare.html), sections Description and Notes; retrieved version identifies itself as PostgreSQL 19. Short paraphrase: reuse avoids repeated preparation, while execution still depends on current parameters.

### I02 — Dependency and authorization context participate in validity

The PostgreSQL source file `src/backend/utils/cache/plancache.c`, header comments and `RevalidateCachedQuery`, tracks schema dependencies, checks search-path validity, and invalidates an RLS-dependent query when role or row_security changes. It acquires planner locks then rechecks validity to cover an invalidation race. Rebuilding parse analysis copies the raw parse tree because the parser may mutate it. Confidence: high, inspected implementation; no local database experiment was run.

Evidence: [PostgreSQL plan-cache implementation](https://raw.githubusercontent.com/postgres/postgres/master/src/backend/utils/cache/plancache.c), header and `RevalidateCachedQuery` (retrieved lines 5–41 and 670–773). Short quote: "if either the role or the row_security setting has changed" (12 words).

### I03 — Action identity and stored bytes are separate layers

Bazel describes two remote-cache parts: action hashes map to result metadata; the CAS stores output files by content. An action declares inputs, output names, command line, and environment. Its documentation warns that files changed during a build can yield invalid cached results; differing included environment variables can prevent sharing; untracked external compiler differences can wrongly share outputs. Confidence: high, official documentation; details are the documented behavior as retrieved and must not be generalized across all Bazel versions.

Evidence: [Bazel Remote Caching](https://bazel.build/remote/caching), Overview and Known issues. Paraphrase: correct reuse depends both on deterministic declared inputs and on excluding hidden dependencies. No quotation beyond titles.

### I04 — Canonicalization is a protocol contract, not a universal optimization

The Remote Execution API protocol requires canonical fields to ensure equivalent actions have matching digests. `Command.environment_variables` must be name-sorted. `Action.timeout` deliberately changes action identity so a cached long-timeout success cannot conceal an inadequate timeout. `Action.salt` creates a separate namespace and permits disowning poisoned results. `do_not_cache` also prevents merging identical in-flight actions. Confidence: high, inspected protocol specification/source.

Evidence: [Remote Execution API protobuf](https://raw.githubusercontent.com/bazelbuild/remote-apis/main/build/bazel/remote/execution/v2/remote_execution.proto), `Execution.Execute`, `Action`, and `Command.environment_variables` (retrieved lines 51–58, 686–707, 754–758). Paraphrase: protocol-defined identity must preserve behaviorally relevant distinctions.

### I05 — Diagnose misses using actual inputs, not superficial output

Bazel's official debugging workflow compares repeated execution logs and action identifiers, then distinguishes changed inputs from disabled lookup/cacheability configuration. Its example statistics distinguish remotely executed actions from remote cache hits and exclude some internal work. Confidence: high, official debugging procedure.

Evidence: [Debugging remote cache hits](https://bazel.build/remote/cache-remote), Troubleshooting cache hits and Comparing execution logs. Paraphrase: match the actual execution inputs before treating a miss as an eviction or backend failure.

## Proposed transfers — inferences, not provider facts

1. **Track a dependency manifest per prompt prefix.** Record template content/version, tool-schema identity, model/deployment identity, and explicit tenant/security policy scope. Treat a matching textual fragment as insufficient proof of safe cross-context reuse. I02–I04 motivate this; the exact provider cache key remains provider-defined. Confidence: medium until implemented and measured.
2. **Use deterministic representation only for unordered application-owned structures.** An explicit protocol says which collections are unordered and how to canonicalize them. Prompt message, example and tool ordering can influence model behavior; never import Bazel's sorting rule to arbitrary prompts as a semantics-preserving fact. I04 motivates reporting unstable serialization and requiring review. Confidence: high as a conservative safety rule, not a measured optimization.
3. **Keep diagnostic identities distinct from provider routing keys.** A local content digest can explain which prefix changed. It does not prove that a provider routes or keys by that digest, and it should not be sent as a provider key without verifying the provider contract. I03/I05 motivate this separation. Confidence: high as a design constraint.
4. **Bind accepted changes to a source-content precondition.** Concurrent file mutation between audit/review/apply is analogous to hidden input mutation. Check the current file digest before applying, preserve exact originals for rollback, and stop on drift instead of silently re-auditing accepted IDs. I02/I03 motivate this; it requires explicit tests. Confidence: high as a correctness recommendation.
5. **Measure prefill reuse separately from generated-output reuse.** A prepared query reuses preparation while still executing parameters; this is a useful conceptual comparison for explaining prefix reuse. It does not establish latency/cost equivalence between database planning and LLM prefill. I01 motivates terminology only. Confidence: medium as explanatory analogy.
6. **Do not rotate keys merely because invalidation exists elsewhere.** Bazel's namespace salt disowns bad outputs, not a recommendation for time-based key churn. Provider-specific routing/TTL experiments must justify any rotation. I04 supports the distinction. Confidence: high as a limitation.

## Fixture test leads for the parent

- Same prompt text under different tenant/security scopes: never silently merge local response entries; record distinct diagnostics/policy decisions.
- Same call after tool schema changes: manifest must show what changed, with no invented cache-hit guarantee.
- Accepted change after source edits: refusal with a clear remediation step and no partial writes.
- Input file modified mid-apply: digest preconditions and atomic replacement behavior tested.
- Same metadata dictionary inserted in different orders versus same message list reversed: only the former can be a candidate for canonicalization; neither is automatically authorized.

## Rejected false analogies / open leads

- Rejected: "session-scoped PostgreSQL plans imply session-scoped provider prompt caches." Different systems and contracts.
- Rejected: "CAS content hashes prove semantic equality of arbitrary prompts." A digest proves byte identity only, with separate scoping and environment assumptions.
- Rejected: "fewer remote cache misses always means lower total latency." The adjacent sources supply no hosted-LLM performance guarantee.
- Open lead: explicit runtime prefix-digest event schema with privacy-safe keyed digests; parent R12 owns this inquiry.

## Completion update for lead serialization

R12a adjacent-cache research completed; output is this note. Five primary sources inspected including actual PostgreSQL cache implementation and Bazel remote execution protocol. No product code, funded requests, benchmark numbers, or architecture commitments. No source disagreement requiring adjudication found; important limitations and six transfer inferences are recorded above.
