# R14a HTTP evidence for source staleness checks

Owner: /root/maintainer/http_evidence. Claimed: 2026-11-29. Completed: 2026-11-29.
Scope: research only; no product code or architecture commitment.

## Findings (all retrieved 2026-11-29)

1. **High confidence:** ETag is an opaque representation validator, not necessarily a digest. Preserve its syntax, including `W/`, rather than interpreting it as a content hash. [RFC 9110 section 8.8.3](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.8.3).
2. **High confidence:** Conditional GET with `If-None-Match` reduces transfers; comparison is weak, so 304 does not establish identical bytes. [RFC 9110 section 13.1.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.2).
3. **High confidence:** `Last-Modified` is normally a weak validator; `If-None-Match` takes precedence over `If-Modified-Since`. [RFC 9110 sections 8.8.2.2 and 13.1.3](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.3).
4. **High confidence:** 304 means a conditional GET/HEAD condition prevented a 200 response. It establishes transport validation, not correctness of a provider claim. [RFC 9110 section 15.4.5](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.4.5). The claim-correctness boundary is a project inference from these HTTP semantics.
5. **High confidence:** OWASP recommends disabling automatic redirects to prevent input-validation bypass. Use an allowlist of primary-source hosts, accept HTTPS only, and explicitly review redirect destinations. [OWASP SSRF Prevention, application layer](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html#application-layer). HTTPS-only and explicit manual redirect review are project design recommendations.
6. **High confidence:** Host allowlisting alone does not prevent DNS rebinding. Connection-time validated destinations and enforcement on retries/fallbacks matter. [OWASP SSRF Prevention, domain name](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html#domain-name).

## Recommended evidence contract (project design, not provider facts)

Store requested URL, final URL, retrieval timestamp, HTTP status, ETag, Last-Modified, SHA-256 digest of fetched decoded body, extraction version, selected claim text, and source revision when available. Label byte digest changes as **source-changed**, never **claim-changed** without semantic review. Distinguish unavailable, changed, same-representation, and manually reverified. A source that was never fetched must remain **baseline-missing**, not unchanged. Exclude incidental navigation changes from a secondary extracted-text digest, but retain the raw digest and extractor version for auditing. Never advance last-successful-refresh solely from a digest check.

## Pitfalls and leads

Dynamic navigation, localization, compression and extraction-version changes can generate differences unrelated to a claim. A source can silently contradict another source despite unchanged bytes. The lightweight scheduled check should open a triage issue; fresh research agents decide semantic impact. Consider a periodic unconditional GET after conditional checks so broken validator implementations do not indefinitely hide changes. Network restrictions in this environment prevent a direct HTTP experiment; these findings are primary-source research, not observed HTTP behavior.

## Task update

R14a complete. Output is this note. Parent owns shared TASKS/LOG updates. No contradictions found between the cited HTTP semantics and security guidance. No unverified provider claims introduced.
