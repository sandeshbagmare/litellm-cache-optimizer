# S04: Fresh privacy and transformation sweep

Owner: `/root/sweep_privacy`. Claimed/completed for lead review: **2026-11-29**. Exploration only; no product code, provider calls, application imports or filesystem-ACL experiments. Read AGENTS.md, STATUS.md, TASKS.md and R12/R19/R22/R13 before review. Lead serializes shared coordination edits.

## Scope and outcome

Independently revisited the primary evidence for fingerprinting, usage quarantine, decision artifacts and safe edits. **No new caching technique or reversal of the existing privacy model was found within this bounded sweep.** Two implementation refinements make existing R12 path protection and R22 filesystem-access leads concrete: extend confidentiality checks to original-source backups and replacement files, and include Windows junctions in path validation. These do not resolve the existing ACL/access-control lead and should not be presented as tested safeguards.

The accepted core remains: content-free default telemetry; unknown usage is unknown, not zero; raw usage capture is distinct, opt-in, bounded and excluded from exports; purpose/tenant-scoped keyed fingerprints are pseudonyms rather than anonymity; untrusted decisions must refer to validated proposals and content preconditions; byte hashes do not authenticate a human decision; changed provider claims invalidate affected proposals. The last two points are project design judgments already made in R19/R13, not new external protocol facts.

## Primary evidence re-opened

All links retrieved **2026-11-29**. Confidence high for each documented API/source statement, not for an unimplemented product.

| ID | Exact source and locator | Fresh verification / consequence |
|---|---|---|
| S04-01 | https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude ; Event collection and Protection | OWASP lists application source, access tokens, session identifiers and secrets among data normally omitted or protected, requires output sanitization and says logging failure must not prevent ordinary operation. This supports R22 restricted envelopes and fail-open telemetry. Exports and backup reports cannot casually include source fragments. |
| S04-02 | https://docs.python.org/3.14/library/hmac.html ; new/digest/compare_digest | Official API uses a secret byte key. Constant-time-style comparison has documented type/length caveats. This supports existing HMAC primitive choice; it supplies no assertion of anonymity, tenant authorization, key storage protection or human approval. |
| S04-03 | https://opentelemetry.io/docs/specs/otel/error-handling/ ; Runtime principles and Self-diagnostics | Instrumentation runtime errors should not escape as unhandled exceptions; self-diagnostics is expected. Existing R22 visible drop/error counters remain necessary. This does not allow swallowing actual model-call failures. |
| S04-04 | https://docs.python.org/3.14/library/shutil.html ; opening Warning, copy2/copystat | Python warns high-level copies cannot copy all metadata. Owners and ACLs are not copied on Windows, alongside alternate data streams; POSIX ownership/group and ACL limitations are also documented. A copy2 backup is not proof of preserved confidentiality. |
| S04-05 | https://docs.python.org/3.14/library/os.html#os.chmod ; Windows note | Windows chmod changes only the read-only flag; other mode bits are ignored. A successful chmod(0o600) is not evidence a Windows backup, key or quarantine record is owner-only. |
| S04-06 | https://docs.python.org/3.14/library/pathlib.html#pathlib.Path.is_junction ; is_symlink/is_junction | is_junction is separate from is_symlink and is supported on Windows; the API was added in Python 3.12. Root containment and parent-path handling must account for junctions rather than equate them to symlinks. |
| S04-07 | https://docs.python.org/3.14/library/os.html#os.replace | replace can fail across filesystems; successful rename atomicity does not promise metadata/ACL preservation or a multi-file transaction. R12 must implement rollback and file-level access safeguards separately. |

## Refinements to existing implementation acceptance tests

These are proposed product tests and policy choices, **not performed experiments**:

1. Treat backup, staging/replacement and rollback files as copies of potentially sensitive source. Keep them outside reports/exports, never embed contents in decision JSON, and protect access at least as carefully as the source. Extend R22-L3 to these files. Do not claim full metadata preservation merely because bytes and POSIX mode bits match.
2. Windows access-control assertions must inspect actual effective ACL/security-descriptor behavior through a tested supported mechanism. If that is unavailable, document the limitation or refuse sensitive persistence that depends on owner-only protection. A chmod success must not satisfy the test. Reuse one access policy for HMAC secrets, optional raw-usage quarantine and sensitive source backups; avoid separate inconsistent protections.
3. Add a Windows junction-parent case to R12 path-containment tests, alongside symlinks, relative traversal, rooted paths and stale digests. An untrusted path through a junction outside the reviewed root must fail. A preflight resolve check alone must not be advertised as protection against a concurrently hostile filesystem; revalidate or clearly scope concurrency guarantees.
4. Check an apply failure leaves no plaintext source in HTML/JSON summaries or log exception text. Any rollback manifest contains identifiers and hashes, not source text. Backups are separate local artifacts with an explicit lifecycle and access policy.
5. A malicious decision entry cannot introduce a new path, arbitrary replacement bytes, callable, source URL or shell command: resolve only known proposal IDs and verify their reviewed preconditions. This concretizes existing R12/R13 decision-artifact boundaries, rather than adding an execution feature.
6. Keep public fingerprint scheme/key_id/boundary metadata separate from the secret key; compare only within the declared scope. Do not claim byte equality means provider-cache equality or preserve confidentiality merely by replacing text with an unkeyed hash. These are already R19 contracts.

## Saturation statement and limits

No material missing cache mechanism appeared in this privacy-focused source review. Existing open work remains **existing work**: platform ACL enforcement, path race handling, raw-usage retention policy, privacy-canary tests and exact apply preconditions. The refinements above should be folded into those implementation tasks, not used to restart provider research. This sweep cannot establish project-wide saturation, successful ACL handling, provider behavior or privacy compliance.

No new independent lead is proposed. Update the existing filesystem-access and transformation tests with S04-04 through S04-07. Keep the unresolved ACL lead explicit until implementation evidence exists.

## Coordination update for lead

S04 | Fresh privacy and transformation sweep | /root/sweep_privacy | in review | R12/R19/R22/R13 | knowledge/notes/S04-privacy-sweep.md.

Suggested LOG entry: 2026-11-29 S04 independently re-opened seven primary API/security references; no new caching technique/reversal, refined existing backup ACL and Windows junction test obligations. No product or live-provider test claims.
