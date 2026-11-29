# F04 ? Final independent safety review

Owner: `/root/final_security`. Claimed and completed for lead review: **2026-11-29**. Research only. Read `AGENTS.md`, `coordination/STATUS.md`, `TASKS.md`, the knowledge index, R22, S04 and S12 before the source check. Lead serializes shared coordination files. No product code, target edits, provider calls or ACL experiments.

## Outcome

**No material new correction, safety technique or contradiction was found in this bounded final pass after the existing confidentiality, Windows junction, source-encoding and atomicity guards.** The conservative design can proceed subject to its recorded implementation tests and open limitations. This is not an assertion that an unbuilt implementation is secure or that project-wide exploration is saturated.

The existing boundaries remain coherent: default telemetry stores vetted counters rather than arbitrary objects; unknown usage remains unknown; optional sensitive persistence requires actual access protection; keyed fingerprints are scoped pseudonyms rather than anonymity; local authentication and a fixed upstream policy are distinct from loopback binding; edits are limited by exact proposal identity, source digests, encoding-safe node spans and verified restoration outcomes. These are project policies already recorded in R22/S04/S12, not new provider facts.

## Primary sources independently reopened

All retrieved **2026-11-29**. Confidence is high for the scoped documentation statements below; source-origin freshness is not independently known beyond the retrieval tool's page representation. API documentation was Python 3.14 documentation; this does not claim a test of every supported interpreter or OS.

| ID | Exact primary URL and locator | Result / check target |
|---|---|---|
| F04-1 | https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#event-collection ; Event collection and Verification | Confirms validation and output sanitization, bounded safe handling of malformed fields, failure isolation, and tests for disk/permission/runtime failures. Existing per-field unknown states and visible observation failures are compatible; telemetry failure must not become model-call failure. |
| F04-2 | https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#protection ; Protection and Disposal | Confirms restricted access and attention to logs held in backups/extractions. Existing source-backup and optional-quarantine confidentiality obligations remain necessary; gitignore is not access protection. |
| F04-3 | https://docs.python.org/3.14/library/shutil.html ; opening Warning | Confirms high-level copy functions do not preserve all metadata, including owner/ACL data and Windows alternate streams. Retain S04's prohibition on claiming confidentiality preservation from `copy2` alone. |
| F04-4 | https://docs.python.org/3.14/library/os.html#os.chmod ; Windows note | Confirms Windows mode changes only control the read-only flag, with other mode bits ignored. `chmod(0o600)` cannot establish owner-only Windows access. Existing platform access-control lead stays open. |
| F04-5 | https://docs.python.org/3.14/library/pathlib.html#pathlib.Path.is_junction ; `is_junction`, `is_symlink` | Confirms junctions have a separate Windows predicate and are not exhausted by symlink detection. Retain parent-path containment checks and explicitly bounded race guarantees. |
| F04-6 | https://docs.python.org/3.14/library/tokenize.html ; TokenInfo positions and `detect_encoding` | Confirms Unicode-code-point token columns and BOM/coding-cookie encoding detection. Retain S12's separation from AST UTF-8-byte positions; refuse unsupported source encodings rather than silently corrupting them. |
| F04-7 | https://docs.python.org/3.14/library/os.html#os.replace ; `replace` | Confirms cross-filesystem failure is possible and describes atomic successful rename. This does not provide multi-file transactions, ACL preservation or successful rollback evidence. |

These short paraphrases were checked at the relevant sections. No additional source quotation or unsupported security guarantee is needed. No factual dispute was introduced by these rechecks.

## Existing acceptance obligations to preserve

No new implementation feature is proposed. Keep the already-queued checks together rather than treating this sweep as additional scope:

1. Secret/prompt canaries must stay out of default reports, normal logs, exception strings and exported artifacts, including on partial apply failure. Separate sensitive backups from report manifests.
2. Actual filesystem access checks must substantiate any confidentiality promise. Missing Windows ACL verification remains an explicit limitation or blocks the feature that requires it; a successful chmod call is insufficient.
3. Reject out-of-root and reparse/junction/symlink paths according to the supported policy. Do not claim protection against hostile concurrent filesystem mutation from one preflight resolve.
4. Respect original encoding, newline and byte boundaries or fail clearly; reject unresolved keyword unpacking, unknown/overlapping decisions and stale source preconditions.
5. Test telemetry parser/sink/disk/queue failures independently from upstream model failures. Reports expose coverage loss; no manufactured zero usage or swallowed provider error.
6. Verify rollback per file and by resulting bytes. A backup or atomic per-file rename alone is not a successful multi-file restoration.

These are unexecuted product tests, already described in R22/S04/S12. This task has **0 live provider calls, 0 product security tests, and 0 filesystem-ACL experiments**. It adds source corroboration only.

## Lead coordination entry

`F04 | Final independent security sweep | /root/final_security | in review | R22/S04/S12 | knowledge/notes/F04-security.md`

Suggested log: `2026-11-29 F04 reopened seven primary documentation sections; no material delta after existing confidentiality/junction/encoding guards. Implementation tests and ACL/race limitations remain explicit.`
