# R22 — Observability privacy and gateway threat model

Owner: /root/adversarial. Claimed/completed: 2026-11-29. Research-only fresh-gap sweep. Read AGENTS.md, STATUS.md, TASKS.md and existing R11 evidence first. This note is a proposed design, not a claim that safeguards have been implemented. No product code or live-provider tests. Lead serializes coordination updates.

## Decision to carry into architecture

Treat instrumentation, local transport, persisted telemetry and exported reports as separate trust boundaries. **Preserving raw provider usage must not mean persisting arbitrary response objects.** Unknown usage data is untrusted, not automatically harmless. Default to vetted usage counters and redacted metadata; unresolved accounting is unknown, never a zero-cache observation. If exact unknown usage must be retained for debugging, make that a separate, explicit, bounded, local-only quarantine feature with a candid disclosure that generic redaction cannot guarantee removal of all secrets. These are project recommendations derived from the evidence below; “quarantine” is not a guarantee of encryption or isolation.

## Sources and accepted external facts

All retrieved/as of **2026-11-29**. High confidence means the source was read directly; proposed product safeguards remain untested.

S22-1: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html — official OWASP Logging Cheat Sheet, Data to exclude / Event collection / Verification. Paraphrase: remove or mask tokens, session IDs, PII, keys and higher-classification material; sanitize event data and output encoding. Logging failures must not break ordinary application behavior or leak data. Log access should be restricted. Confidence: high. This supports a restricted data model rather than blanket logging.

S22-2: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html — official OWASP SSRF prevention, application layer. Paraphrase: known destinations permit allowlisting; disable automatic redirects; domain allowlisting alone does not prevent DNS rebinding. Validate destination IPs and ensure the actual connection uses validated addresses while preserving hostname/TLS verification. Apply destination policy to retries/fallbacks. Confidence: high.

S22-3: https://www.rfc-editor.org/rfc/rfc9110.html#section-11.7.2 and #section-7.6.1 — IETF HTTP Semantics. Paraphrase: proxy credentials are intended for the next authenticating proxy, normally consumed there. An intermediary removes Connection-nominated fields and Connection itself before forwarding. Confidence: high. This is HTTP protocol evidence; it does not prescribe the project's custom gateway-token header.

S22-4: https://docs.python.org/3.14/library/hmac.html and https://raw.githubusercontent.com/python/cpython/3.14/Lib/hmac.py — official Python API and implementation. Paraphrase: HMAC uses a secret key; `hmac.digest(key, msg, "sha256")` computes a keyed digest; `compare_digest` avoids content-based early exit during comparison, with type/length caveats. The inspected source maps comparison to supported underlying implementations. Confidence: high. HMAC pseudonym design below is our inference; HMAC does not itself establish anonymity or access control.

S22-5: https://opentelemetry.io/docs/specs/otel/error-handling/ — official specification, Runtime principles / Self-diagnostics. Paraphrase: telemetry runtime failures must not escape as unhandled exceptions; initialization may fail fast. Suppressed errors should be logged using language conventions, and self-troubleshooting telemetry is encouraged. Confidence: high. This is a reference design rule, not a statement that our package is OTel compliant.

S22-6: https://opentelemetry.io/docs/specs/otel/self-observability/ — official specification, status Development. Paraphrase: SDK internal telemetry should expose processor/exporter/reader health; startup/shutdown reporting is best effort. Confidence: high about the source; development status means names should not be claimed stable.

S22-7: https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html — official OWASP REST Security, API keys / CORS / HTTPS. Paraphrase: protect endpoints with per-request access control; transport credentials securely; disable unneeded CORS and restrict allowed origins when necessary. Confidence: high. A local loopback-only exception to public HTTPS deployment is an explicit project deployment choice, not an OWASP claim.

## Threat boundaries and proposed contract

### 1. Response and callback objects -> telemetry

Do not call arbitrary `str()`, `repr()`, `model_dump()` or recursive serialization on unknown callback objects. Inspect only known plain mappings and known numeric counters, rejecting bool-as-int, negatives, non-finite values, oversized integers and impossible totals. Limit tree depth, entries, bytes and string lengths before serialization. These constraints are design choices motivated by S22-1/S22-5, not provider usage guarantees.

Persist an envelope with schema version, normalization status/reason, known model/provider identifiers after conservative validation, duration, vetted raw numeric usage fields, and counters for dropped/unknown fields. Never store authorization/cookie headers, input/output messages, tool arguments/results, base URL query strings or exception text. Unknown field names can themselves contain sensitive text: default to an unknown count/type and keyed field-path fingerprint, not the literal name. Retain unknown status so an importer cannot silently turn incomplete measurements into apparently excellent metrics. Provider usage normalization must keep source-specific inclusion rules from the measurement notes.

Optional quarantine: exact `usage` subtree only, never full response; explicit opt-in with byte/depth/record/disk limits and expiry. Exclude from HTML, docs, version control and default exports. Store separately with owner-only permissions where actually supported; fail initialization or disable quarantine if that protection cannot be established. Do not silently fall back to world-readable files. Warn that arbitrary provider extensions may contain secrets even after known-key redaction. Redacted exports should say which fields were omitted and why. If this option is not required for the first release, omit it rather than implying nonexistent protection.

### 2. Tenant/session/prefix identities -> fingerprints

Use per-installation secret-key HMAC-SHA256 with distinct purpose tags and unambiguous length-prefixed or canonical structured inputs. Bind prefix fingerprints to tenant scope, route/model/API and tokenizer/serialization version where comparison requires it. Never send this local fingerprint secret upstream or include it in reports. Persist a non-secret key ID so rotation makes incompatible snapshots visibly incomparable rather than “changed prompt.” Generate no global fingerprints by default. No plaintext tenant IDs or prompt snippets in charts; no fingerprints in unbounded metric labels. A fingerprint is a pseudonym, not proof of anonymization or tenant authorization. Missing HMAC secret should disable persistent correlation or use explicitly ephemeral per-run correlation, never silently switch to public unkeyed hashes.

### 3. Client -> local gateway -> upstream

Bind only to a loopback address by default; require an independent local access token for gateway and metrics endpoints. Reject unsupported public binding instead of accidentally exposing a paid upstream relay. Validate Host and reject unexpected browser Origin; do not grant wildcard CORS. A malicious local process is still inside the threat model; loopback is not authentication.

Configure a single upstream route/base origin at startup from trusted operator configuration; do not accept arbitrary URL, host, port, scheme or model-directed alternate `api_base` from request bodies or headers. Allow only required path/method combinations; reject CONNECT/absolute-form targets/traversal/query-based destination overrides. Build the outbound URL from the approved base and selected route. Disable redirects. Internal LiteLLM proxy destinations may be needed, so distinguish explicit loopback/private allowlisting from a blanket private-network ban. Do not claim SSRF protection against DNS rebinding unless actual connection-time pinning/network policy is implemented; prefer a callback-only transport over a gateway that cannot meet this boundary.

Use separate local gateway and upstream provider credentials. Consume the local token; never copy it into upstream Authorization. Construct upstream auth from configured credentials. Strip Proxy-Authorization, Cookie, Connection and nominated fields, and unrelated forwarded identity headers. Forward only an explicit supported header allowlist; never use “copy all except a few.” Do not auto-retry paid requests after uncertain upstream completion. Preserve response/stream semantics; instrumentation must not turn partial streams into successful, zero-usage requests.

### 4. Telemetry failure -> application and report

At initialization, invalid bind/upstream/auth configuration fails clearly. At runtime, telemetry parser/sink failure must not change the provider response or raise into the caller. Keep telemetry exception handling scoped to telemetry; do not swallow actual provider/transport failures. Maintain in-memory `observed`, `recorded`, `dropped`, `parse_errors`, `write_errors`, `unknown_usage` and bounded queue occupancy; expose a sanitized health summary and a rate-limited warning. A broken sink cannot be the sole sink for its own errors. Reports display coverage and drops before aggregate hit rates and exclude unknown rows from denominators with counts disclosed. A successful request and successful observation are different facts.

## Required tests before claiming these safeguards

Proposed acceptance tests, not tests run in this research task:

1. Inject a secret in every header, response key/value, nested unknown usage field, model string and raised exception; none reaches normal JSONL/HTML/stdout/stderr.
2. Known counters survive exactly; unknown counters produce unknown state, not zero; malformed/negative/non-finite/bool counts are rejected visibly.
3. Recursive/hostile objects, deep mappings, huge arrays and overlong strings cannot invoke uncontrolled serialization or exhaust configured bounds.
4. Same tenant/prefix/key produces same fingerprint; changing tenant/purpose/key changes it; rotation is marked incomparable. No secret or raw input is persisted.
5. Missing/incorrect local token gives no upstream request; local token never appears in captured upstream headers.
6. Reject public bind, hostile Host/Origin, absolute URL, CONNECT, traversal, userinfo and body/header destination override; fixed trusted upstream still works.
7. Redirect to another host or metadata IP is never followed; IPv4/IPv6/private/DNS-rebinding policy is exercised without network-dependent tests.
8. Strip Connection-nominated and proxy-auth headers; construct provider Authorization independently.
9. Full disk, permission error, queue overflow and serialization failure leave caller response unchanged, increment drop/error health counters and make report coverage incomplete.
10. Provider failure/partial stream is preserved; no synthetic success, no silent paid retry, no fabricated zero-token usage.
11. Default exports exclude quarantined data; opt-in bounds/expiry/access checks actually hold on Windows and POSIX or the feature refuses startup.
12. HTML escapes arbitrary field metadata, has no external assets and does not embed authentication tokens in script, URLs or localStorage.

## Fresh gaps / decisions for lead

L-R22-1 high: decide whether a gateway adds enough value over supported LiteLLM callbacks to justify auth/SSRF/streaming complexity. Smallest safe default is callback plus JSONL, with gateway explicitly bounded.
L-R22-2 high: reconcile exact unknown raw-usage retention with no-secrets reports. Safe normalization and opt-in separate quarantine are different artifacts; never call a redacted artifact a byte-exact raw record.
L-R22-3 high: actual filesystem ACL enforcement on Windows/POSIX needs verification before promising “owner-only”; repository gitignore is not confidentiality.
L-R22-4 medium: report coverage needs first-class schema fields so fail-open observation cannot bias hit rates silently.

Task update: R22 | Observability privacy threat model | /root/adversarial | done | wave1 | knowledge/notes/R22-security.md.
