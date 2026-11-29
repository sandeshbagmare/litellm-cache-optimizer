# Run-owned source assessment examples

Start with the actual audit dependencies; the template lists every applicable claim, including not-attempted ones.

```sh
cacheopt verify template ./run/audit.json --output ./run/verification.json
cacheopt verify check ./run/audit.json ./run/verification.json --output ./run/source-check.json
cacheopt review ./run/audit.json --verification ./run/verification.json --output ./run/review.html
```

The untouched template is unverified; `verify check` returns nonzero while any applicable assessment is incomplete. Edit only the run-owned records after reading sources. Do not copy a sample as a claim of a performed check.

## No-tool/unreachable example

This copyable record is deliberately unverified. Keep it inside the generated envelope's records array; do not discard other claims.

```json
{
  "claim_id": "OPENAI_PREFIX",
  "provider": "openai",
  "stored_assertion": "Reuse requires the rendered prefix to match at an eligible lookup boundary.",
  "stored_verified_at": "2026-11-29",
  "scope": "rendered prefix; eligible model/API",
  "source_urls": [
    "https://developers.openai.com/api/docs/guides/prompt-caching"
  ],
  "resolved_urls": [],
  "locators": [
    "What is the prompt cache? / How prefix matching works"
  ],
  "check_question": "Does the current source still support this exact scoped assertion?",
  "checked_at": null,
  "retrieved_at": null,
  "retrieval_method": null,
  "source_status": "tool-unavailable",
  "source_freshness": "unknown",
  "outcome": "unverified",
  "reason": "No source-reading tool available in this example",
  "live_assertion": null,
  "evidence_summary": null,
  "assessed_by": null,
  "method": null,
  "discrepancy": null,
  "run_override": null,
  "affected_finding_ids": []
}
```

## Confirmed and changed updates

For a genuine semantic assessment, set checked_at to the actual timezone-aware assessment time, retrieved_at to actual retrieval time, retrieval_method to page_fetch, source_status to fetched or changed-content, resolved_urls to all inspected registered source URLs, method to agent-assessed or human-assessed, and assessed_by to the actual assessor. Record a concise live_assertion and evidence_summary tied to the exact locator. Use outcome confirmed only when scoped evidence still supports the claim. For outcome changed, also supply a different live_assertion, discrepancy and run_override; record dependent affected_finding_ids and invalidate/re-review their proposals. Never fill times, identity or retrieval fields with invented evidence.

For timeout, 404, login, rate limit or conflicting sources retain outcome unverified and an explicit reason. Fetched, ETag/digest equality or 304 alone never confirms a fact. Leave source_freshness unknown unless there is independent evidence. The validator checks structure and coverage; it cannot certify the assessor read a page.
