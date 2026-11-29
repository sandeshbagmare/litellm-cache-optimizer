# R12: Analysis, transformations, telemetry and adjacent caches

Task R12. Owner /root/architecture. Claimed 2026-11-29; completed for lead review 2026-11-29. Exploration only: architecture options below are recommendations, not a committed product design. Lead serializes shared coordination updates. All URLs below retrieved 2026-11-29. Confidence high for cited API/source behavior and local experiment results; recommendation effectiveness remains unmeasured.

## Evidence register

ID | Primary source | Verified fact / short paraphrase | Confidence
---|---|---|---
A01 | https://docs.python.org/3.14/library/ast.html | AST nodes expose source spans with UTF-8 byte columns; end positions may be absent. `ast.parse` does not perform all compilation/scoping checks. `ast.unparse` promises equivalent AST, not original formatting. `literal_eval` only handles literals/containers and can exhaust resources; it is not a safe general repository evaluator. | High
A02 | https://github.com/python/cpython/blob/3.14/Lib/ast.py | Inspected `get_source_segment`: it slices encoded source lines using byte positions, then decodes. `walk` order is unspecified. | High
A03 | https://libcst.readthedocs.io/en/latest/why_libcst.html | LibCST represents a lossless CST; ordinary ASTs omit formatting/comments. | High
A04 | https://libcst.readthedocs.io/en/latest/metadata.html | Scope/position/qualified-name providers exist; conditional imports or shadowing can yield multiple possible qualified names. Repository-aware FullyQualifiedNameProvider resolves relative imports. | High
A05 | https://libcst.readthedocs.io/en/latest/_modules/libcst/metadata/name_provider.html | Inspected `QualifiedNameProvider`: visitor obtains scope metadata, asks that scope for possible names, and does not execute the program. | High
A06 | https://libcst.readthedocs.io/en/latest/codemods.html | Codemods support context-aware transforms, metadata dependencies, warnings and unified diffs. | High
A07 | https://docs.python.org/3.14/library/tokenize.html | Tokenization retains comments; encoding detection handles BOM/coding cookies. `untokenize` preserves token type/string pairs, but spacing can change. | High
A08 | https://docs.python.org/3.14/library/inspect.html | `signature` normally follows `__wrapped__`; follow_wrapped=False changes this. Some callables cannot be inspected. Annotation evaluation can execute evaluation when requested. | High
A09 | https://docs.python.org/3.14/library/json.html | Dictionary serialization sorts only when requested; input/output order is preserved otherwise. Non-string keys can change through JSON round trips. | High
A10 | https://www.rfc-editor.org/rfc/rfc8785.html | JCS sorts object properties using UTF-16 ordering, preserves array order and string content, and constrains numbers. Ordinary Python sort_keys is not a claim of full JCS compliance. | High
A11 | https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-spans.md | Development specification: input/output/instructions/tool content capture is explicit opt-in. Default capture mode is NO_CONTENT. Logical-operation spans include retries and finish at complete reception/error/cancellation. | High, development spec may change
A12 | https://docs.python.org/3.14/library/hmac.html | HMAC computes a digest with a secret key; standard implementation is available. | High
A13 | https://www.rfc-editor.org/rfc/rfc9111.html | HTTP distinguishes private/shared caches; Vary changes matching inputs; authenticated responses require explicit permission for shared reuse. | High; HTTP-specific, not provider semantics
A14 | local experiment research/R12-ast-experiment.py and research/R12-ast-experiment.json | Five controlled language checks passed on Python 3.14.8; no provider calls. See method below. | High for controlled examples only
A15 | knowledge/notes/R12a-incremental.md | Dedicated adjacent-cache scout inspected PostgreSQL PREPARE/plancache.c and Bazel docs/remote execution protobuf. Full dated sources and limitations in that note. | High for adjacent systems

## Findings and safety rules

### Static audit must distinguish proof from unresolved runtime behavior

AST/source analysis can identify known imported call aliases, call keywords, literal message lists, declarations and source locations (A01/A04/A05). Qualified-name resolution can return multiple possibilities, so string matching `completion` alone is inadequate. Reassigning a name, conditional imports, custom wrappers, dynamic imports, argument unpacking, closures, request data and filesystem-loaded templates create evidence gaps. The local controlled wrapper experiment uses one call site with two different runtime prompt values (A14). Therefore the source location alone cannot establish one exact model input.

Recommended finding states are `resolved_literal`, `symbolic`, `runtime_observed`, and `unresolved`; these are proposed product vocabulary, not external API facts. An audit should report evidence boundaries and a remediation procedure rather than claim universal reconstruction. A symbolic segment should retain source location and expression category, not execute it or print literal prompt text by default. File-loaded prompts can be catalogued by path/hash and reference locations. Unknown template expansion, retrieval and history must remain unknown until runtime evidence is supplied.

### Safe transformations need syntax context and source-content preconditions

LibCST is the cleanest candidate for broad comment-preserving codemods (A03/A06). A smaller alternative for restricted changes is AST-discovered source spans with token-aware insertions/replacements; A01/A02/A07 establish available mechanisms, not correctness of a particular transformer. Never rewrite whole files with ast.unparse or untokenize while claiming byte-level preservation. UTF-8 byte columns must not be used as Python character indexes.

Proposed acceptance conditions: only a unique, known node/pattern; no side-effectful expression reordering; source digest unchanged since review; patch preview; exact original-byte backup; compile changed code; preserve encoding/newlines/comments; apply atomically per file; rollback transaction on failure; reject symlinks/out-of-root paths; record before/after hashes; run twice and prove no second diff. These are conservative engineering recommendations based on A01-A07 and adjacent-cache invalidation lessons A15, not experimentally proven product behavior yet.

Reject automatic reordering of messages, few-shot examples, retrieved passages, tool lists, schema enums, or arbitrary dictionary expressions. Evaluating Python arguments in a different order can alter side effects; exposing a model to a different token sequence also creates a semantics risk. Present any required reordering as an explicit high-risk proposal with exact rationale and semantic tests, never a universal safe improvement.

### Wrapper detection must inspect forwarding, not just signatures

Source inspection can compare a wrapper's declared parameters, accepted **kwargs, and actual call construction. A fixed allowlist can visibly discard cache settings. A wrapper accepting **kwargs can still drop them; no signature alone proves successful forwarding. Optional controlled instrumentation should observe the outgoing parameter NAMES/metadata at the lowest application-owned boundary, and compare them to the caller's intent. Never import a target application during read-only audit: importing is executing application code. These are proposed conservative rules supported by A01/A05/A08 and local counterexample A14.

For opt-in live introspection in a running app, inspect the immediate wrapper with follow_wrapped=False and avoid annotation evaluation; do not treat decorated metadata as final evidence. A08 notes introspection limits. Recommended remediation order follows the user's specification: existing configuration, supported LiteLLM configuration/hooks/subclass, documented adapter, last-resort wrapper change. Exact LiteLLM support is delegated to R06 rather than guessed here.

### Flow tracing needs two levels

Static findings can catalog callers, await/loop/retry/exception branches, stream=True arguments, mutable list operations and fallback configuration. They cannot establish branch frequency, runtime fallback selection, distributed routing or stream completion. Proposed trace metadata: stable opaque flow_id/callsite_id, sanitized provider/model identity, retry attempt, opaque session/tenant scope, timestamps/duration, terminal state, usage counters and per-segment fingerprints. Unknown/missing final stream usage is missing data, never zero. Distinguish provider-attempt and logical-operation observations; A11 specifies logical spans include automatic retries. These recommendations need implementation tests and provider usage schemas from R08.

### Deterministic serialization is narrower than canonical prompts

A09 plus A14 prove JSON output can differ only because dictionary insertion order changed. Use a deterministic serializer only at an application-owned serialization boundary with string-keyed data and an explicit approved contract. Preserve content strings exactly. A10 explicitly forbids changing array order and requires more than Python sort_keys for JCS; do not advertise JCS without implementing/verifying its full numeric/Unicode rules. A stable local fingerprint representation is not evidence that a provider sees that representation or uses that hash as its cache key.

Worked diagnostic example: two metadata dictionaries with equal key/value mappings inserted b,a versus a,b serialize differently by default; sorting keys produces equal output in our fixture. Two message arrays reversed are different sequences and must remain different. This experiment measures representation stability, not model semantic equivalence or provider cache-hit improvement.

### Privacy-safe telemetry is an allowlist, not generic serialization

A11 supports no content capture by default. Proposed persisted observations contain only numeric usage/durations, approved non-secret identifiers, role/type/order metadata and local keyed fingerprints. Never serialize request kwargs, headers, provider config objects, exception representations or auth fields wholesale. A development issue provides a useful lead about credential leakage via object serialization: https://github.com/open-telemetry/semantic-conventions-genai/issues/603 ; it is a reported issue, not independent proof of all instrumentation behavior.

For local equality diagnostics, per-workspace keyed HMAC fingerprints are a candidate (A12), with the key stored separately from reports. This is an inference to reduce easy offline guessing of low-entropy raw hashes, not a claim that fingerprints are anonymous or unlinkable. Fingerprints still expose equality and require scoped retention/access decisions. Cross-tenant linkage should not be enabled by default. Do not send internal tenant identifiers or diagnostic hashes as provider routing keys without a sourced provider contract. Raw prompt capture, if ever needed, requires separate explicit opt-in and should stay local; the default report should not embed prompt contents.

### Adjacent caches provide principles, not interchangeable contracts

HTTP Vary (A13) motivates recording all request distinctions that affect correctness. Its shared/private authorization rule does not establish provider prefix-cache security. PostgreSQL tracks schema/search-path/RLS dependencies and invalidates plans when context changes; Bazel separates action identity from content-addressed storage and makes canonicalization a protocol rule (A15). Transfers: explicit hidden dependencies, scoped diagnostics, content-digest apply preconditions, and actual-input diffing. Rejected analogies: database session lifetime is not provider TTL; Bazel environment sorting is not permission to sort tools; a digest does not prove semantic equivalence; invalidation salts do not justify time-based provider-key rotation.

## Local experiments and environment

Method: run `python research/R12-ast-experiment.py`; it executes only a hard-coded synthetic wrapper and standard-library parsing/serialization. No target repo import, secrets or network calls. Checks: a non-ASCII character before a call makes direct character slicing disagree with byte positions; get_source_segment is correct; unparse drops the comment; one wrapper callsite produces distinct runtime messages; default JSON differs by insertion order; sort_keys equalizes the two string-key dictionaries. Output stores five named boolean checks (the JSON checks pair into two entries) in research/R12-ast-experiment.json.

Observed environment metadata: Python 3.14.8; pytest 9.1.1, Ruff 0.17.0, mypy 2.4.0, build 1.6.1, pip 26.2.1 installed; libcst, litellm and pyright absent from this interpreter. pip wheel cache listed no LibCST/LiteLLM wheel. Credential variable names exist for a custom Anthropic base URL and generic/gateway auth, but values were never inspected, used or written. Presence does not prove official provider access, paid call authorization for a particular gateway, or usable cache counters. Root received names privately; do not publish credential discovery as a product capability.

## Smallest defensible options for lead decision

Option 1: standard-library AST analysis + restricted AST/token span edits, JSON capability/claim data, offline reports and opt-in event ingestion. Benefits: can validate here without unavailable packages; minimal dependencies. Limits: more complex broad codemods should be deferred to agent-reviewed changes; arbitrary flow resolution impossible. Option 2: same data/report core + LibCST transformer dependency for broader supported edits. Benefits: richer metadata/lossless tree. Limits: package download/install must work; version-specific grammar coverage needs verification. Option 3: dynamic execution-only inspection. Rejected as audit default because it executes target code, requires credentials/services and misses unexercised paths; useful only as explicit optional instrumentation. These are options, not a design commitment.

Proposed numeric acceptance targets, set by engineering judgment rather than provider facts: 100% detection of explicitly declared callsites in controlled direct/Router/proxy/wrapper fixtures; zero changes during audit; zero rejected/question-only edits; zero secret canaries/raw prompt canaries in default reports; zero drift on second apply; 100% byte restoration on rollback; refusal after source-digest drift. For a deterministic mock prefix cache with ten identical long stable-prefix calls, target at least 90% warm-request reuse (first request cold), while calling the result simulation and never provider measurement. Live latency/cost targets must be derived from actual available providers and separately reported.

## Open leads and completion update

- Verify LibCST installation/grammar compatibility if choosing it. No dependency installed here.
- R06 owns real LiteLLM hooks/forwarding and supported subclass points; do not infer from wrapper signatures.
- R08 owns authoritative usage normalization, retry/stream costs and benchmark sampling.
- Test source handling of UTF-8 BOM, coding cookies, CRLF, non-ASCII before edited node, parse failure, symlink paths, partial write failures and malicious exported decisions.
- Test telemetry against secret canaries nested in headers, kwargs, exception objects and tool schema fields.
- Full arbitrary-prompt static reconstruction is deliberately unclaimed; controlled source/language experiments demonstrate the boundary.

R12 complete for review. Outputs: this note, R12a-incremental.md, research/R12-ast-experiment.py and JSON. Primary docs plus real CPython/LibCST/OTel/PostgreSQL/Bazel source inspected. No product code or architecture committed. Parent may serialize TASKS/LOG/LEADS and commit after review.
