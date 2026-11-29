# R24: independent high-stakes Anthropic/OpenAI fact check

Owner: /root/cloud. State: complete, ready for lead review. Claimed/retrieved/completed: **2026-11-29**. Read AGENTS, STATUS, TASKS, R01, R02 and R11 before research. No product code, provider calls, or shared coordination edits. Confidence refers to documentary support only.

## Sources, findings and confidence

### F1: Anthropic official guide

https://platform.claude.com/docs/en/build-with-claude/prompt-caching

High documentary confidence. Independently confirms R01's selected direct-platform minima, TTL start at request start, automatic slot consumption and last-block TTL conflict errors. Material scope distinction reinforced: direct-platform Claude Opus 4.7 minimum is **2,048**; AWS's Bedrock model matrix reports **4,096**. This is a deployment-specific difference, not a provider contradiction. Do not inherit one threshold across deployments. The guide's active-model support does not guarantee model availability on every platform. R01's table is explicitly selected, not exhaustive; no table correction required.

The maximum-four automatic/explicit edge cases and moving endpoint behavior agree with R01/R11. No newly disproved Anthropic claim.

### F2: OpenAI official guide

https://developers.openai.com/api/docs/guides/prompt-caching

High documentary confidence except disputed lookup count. Independently confirms new versus earlier model distinctions, new key accounting scope, non-guaranteed latency despite lifetime coverage, and write-only costs. Reproduced guide's first-two/latest-fifty explicit lookup rule, inconsistent with SDK eighty.

Important test distinction: initial developer endings can be **lookup candidates**, but this does not mean the first request **wrote** a separate entry there. The same guide's gotchas explicitly shows static developer plus changing user suffix missing unless the reusable endpoint was written. R11's warning therefore stands; do not infer that a candidate implies a cache entry.

Newly emphasized negative controls, all described in gotchas: implicit-to-explicit mode switches can hide prior implicit writes; extending a user message moves its endpoint inside a message; later developer messages are not automatic implicit candidates. These refine regression cases rather than introduce a new architecture.

### F3: OpenAI official Python request source

https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/responses/response_create_params.py

High schema confidence; moving branch, not deployment evidence. Independently read `PromptCacheOptions`: four writes, latest eighty matching boundaries, mode/TTL controls and diagnostic request. It says diagnostics require feature enablement. Reproduces unresolved guide/source discrepancy; no new resolution. Never assume schema presence proves installed LiteLLM forwarding or backend availability.

### F4: Anthropic diagnostics guide

https://platform.claude.com/docs/en/build-with-claude/cache-diagnostics

High documentary confidence. Independently confirms opt-in per compared request, hash/token-estimate fingerprint rather than raw prompt storage, organization/workspace scope, and availability restricted to Claude API and Anthropic-managed Google Cloud. It is qualified-ZDR eligible but **not HIPAA eligible**. R11 correctly separates diagnostics eligibility from ordinary caching; automatic diagnostic activation would be unsafe without explicit configuration.

### F5: OpenAI diagnostics guide

https://developers.openai.com/api/docs/guides/prompt-caching/diagnostics

High documentary confidence. Independently confirms Responses API, supported GPT-5.6+ models, completed same-organization baseline, comparison separate from caching behavior, and actual cached-token counters as reuse evidence. Records expire independently of response retrieval. No numerical diagnostic retention duration is established; do not invent one.

### F6: Bedrock deployment threshold corroboration

https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html

Retrieved earlier in R04 and reopened for this cross-check. High documentary confidence. Table distinguishes Opus 4.7 at 4,096 from Sonnet 4.6 at 1,024 and newer named Claude models at 512. These must remain exact deployment records. Direct Claude support wording cannot override the AWS table.

## Safe code decisions inferred from findings

- Match **exact verified model + deployment + API**; unknown combinations produce unknown capability with sourced manual guidance. Do not compare model-version strings to predict future support.
- Keep write endpoints and lookup candidates as distinct concepts. A simulation should never grant a hit merely because unchanged text ends at a candidate.
- Leave disputed OpenAI numerical lookup limits unset in automation and show both sources in the report. Keep the agreed four-write constraint where the selected API/model supports it.
- Preserve implicit/explicit mode and marker semantics in proposed changes; regression tests must cover a prior implicit endpoint, a later explicit-only request, and an extended message.
- Optional diagnostics are capability- and consent-gated. Never treat absent diagnostics, a null reason, or available fingerprints as a measured hit.

## Saturation verdict and handoff

**No material new technique or correction to R01/R02/R11.** Independent primary-source pass reproduced their key conclusions and existing unresolved conflict. Deployment minima distinction and endpoint-vs-candidate semantics deserve explicit capability and test checks; the existing notes already support both. No new research lead beyond live deployment verification, immutable source pinning, and resolving numerical lookup documentation. A live experiment remains blocked by unavailable authenticated provider connectivity; no savings measured.

Task-board update: R24 | Fresh Anthropic/OpenAI fact check | /root/cloud | done | R01/R02/R11 | knowledge/notes/R24-factcheck.md
Log update: 2026-11-29 /root/cloud independently reverified six primary-source groups; found no material new technique, preserved disputed lookup count, reinforced deployment thresholds and endpoint regression tests.
