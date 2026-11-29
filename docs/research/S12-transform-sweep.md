# S12: Transformation semantics final sweep

Owner: /root/sweep_semantics. Claimed on assignment and completed for lead review: 2026-11-29. Research only; no product code, manifest, target modification or provider call. Read AGENTS.md, STATUS.md, TASKS.md, DESIGN.md and R12/R19/R22/R26. Lead owns shared coordination changes.

## Scope and outcome

This fresh sweep challenges the proposed restricted AST/token-span transformer. It found **no new cache optimization technique and no contradiction requiring broader automatic transformations**. It sharpened three implementation preconditions already anticipated by R12: coordinate-system conversion, keyword-unpacking rejection and the boundary of atomic replacement. These are concrete tests/guards, not evidence of cache improvement. Broader semantic reordering, arbitrary prompt reconstruction, production file-race resistance and live-provider effectiveness remain unverified; they must not be inferred from a successful parse or this note.

## Primary evidence, independently retrieved 2026-11-29

| ID | Source | Scoped fact / check | Confidence |
|---|---|---|---|
| X01 | https://docs.python.org/3.14/library/ast.html | `col_offset` and `end_col_offset` are UTF-8 byte columns; end positions are optional. `parse` omits scoping checks that compilation performs. `unparse` need not reproduce original formatting. | High for Python 3.14 API. |
| X02 | https://docs.python.org/3.14/library/tokenize.html | Token positions count Unicode code points. Encoding detection handles BOM/coding cookies; disagreeing declarations fail. `untokenize` guarantees token type/string round-trip, while spacing may change. | High for Python 3.14 API. |
| X03 | https://docs.python.org/3.14/reference/expressions.html#calls | Argument expressions are evaluated before a call. `**mapping` contributes keyword arguments; an already-filled keyword raises `TypeError`. Unknown keywords can fail without a matching `**` parameter. | High for Python language contract. |
| X04 | https://docs.python.org/3.14/library/os.html#os.replace | Replacement can fail across filesystems. A successful rename is atomic, with the documentation noting the POSIX requirement. This is one filesystem operation, not a multi-file transaction. | High for documented API; platform guarantees must be tested. |

The primary pages were opened directly, then relevant passages located. These checks establish documentation support, not origin-server freshness, provider-wire behavior or correctness of a transformer that does not yet exist. No source quote is needed to use these short paraphrases; exact links and check targets are provided above.

## Consequences for the exploration gate (project engineering choices)

### An implementable narrow boundary

A first supported transformation can add an explicitly accepted literal cache parameter at a uniquely resolved direct call, provided its provider/API/deployment capability is separately verified. It must reject unknown `*args`/`**kwargs`, duplicate parameter names, shadowed callees, unsupported parameter forwarding and ambiguous node selection. Do not interpret this as proof that every cache parameter is semantic-free: provider validation, billing, retention and privacy preconditions still apply. The review must show the exact parameter and affected call and include a matching request-shape guard in the target's existing test style. This is a proposed policy, not an executed implementation.

For edits, keep original bytes and digest; decode using the detected source encoding; map the selected AST UTF-8 column into the decoded line before relating it to tokenizer positions or original encoding. A simpler supported boundary is to refuse unsupported encodings and issue an actionable report. Do not use AST columns as character indexes, tokenizer columns as byte indexes, or UTF-8 AST offsets directly against non-UTF-8 original bytes. Preserve every untouched byte, BOM/newline convention and comment. No whole-file `unparse`/`untokenize` rewrite qualifies as byte-preserving.

Reparse and compile the proposed file before installation, but report those as syntax/scoping checks only. They do not test runtime imports, application semantics, parameter acceptance, cache reuse or answer quality. Parameter values, prompt contents, list ordering and expression evaluation order remain unchanged except for the precisely accepted edit. Cache-affecting changes require separate cache and quality measurements or remain unverified (R19/R26).

### Acceptance, idempotence and rollback guards

Bind accepted decisions to proposal IDs, original file digests and the exact approved transformation schema. Reject stale source, unknown/rejected/questioned IDs and overlapping edits. All target paths and backup paths must stay within an explicitly chosen root; refuse symlinks and unexpected file types. These are conservative trust-boundary choices consistent with R12/R22, not a claim of race-proof filesystem access.

Stage temporary output beside each target before a per-file replace. Do not describe a sequence of successful replacements as a transactional multi-file commit. Preflight all files, keep original byte backups and a journal, and on failure attempt restoration with explicit per-file outcomes. Never claim rollback succeeded unless byte hashes were rechecked. A partially failed restoration is a visible blocker, not success. Backup existence alone does not prove restorability. This narrows R12's proposed rollback language to what tests can establish.

Second application should recognize the already-applied approved change and produce no second diff. It must not reinterpret a stale plan against a changed file. Source-digest mismatch may be a clear refusal; distinguish that from successful idempotent no-op. Regression helpers must continue enforcing failures under optimized Python, as R19 already notes.

## Required implementation checks

1. One non-ASCII character before the call, UTF-8 BOM, CRLF and a declared non-UTF-8 file: correct minimal edit or explicit unsupported refusal; unchanged bytes match outside the patch.
2. Explicit keyword plus unpacked duplicate, an opaque `**config`, reassigned alias and side-effectful arguments: no automatic edit.
3. Invalid syntax, syntactically valid but invalid scope and provider-rejected parameter: separate failure categories; compile success never becomes provider success.
4. Accepted subset with rejected/questioned siblings; plan tampering; source drift; overlapping edits; out-of-root/symlink backup paths: refuse safely.
5. Inject failure on the second file replacement and on one restoration: retain journal, report exact partial state, verify restored hashes where successful.
6. Run twice; byte-exact rollback; prompt/secret canaries absent from normal report output; target framework/CI/coverage files unchanged.

These are proposed tests, not passing results. No live-provider effectiveness or quality measurement was available to this task.

## Remaining boundaries for lead record

Safe scope is conditional parameter/configuration edits whose transport contract is proven, plus read-only findings for riskier rearrangements. Moving timestamps, tools, messages, examples or retrieval passages changes the model-visible sequence and requires explicit high-risk review and quality evaluation; this sweep supplies no evidence to waive those requirements. Do not sort tools or normalize prompt whitespace merely because two Python objects compare equal.

S12 is complete for review. Suggested board row: `S12 | Transformation semantics final sweep | /root/sweep_semantics | in review | R12/R19/R22/R26 | knowledge/notes/S12-transform-sweep.md`. Lead should fold the three concrete preconditions into the gate report/build tests. No new provider fact or optimization technique was accepted here.
