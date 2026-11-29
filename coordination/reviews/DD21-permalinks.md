# DD21 complete permalink audit

Retrieved **2026-11-30 (Asia/Calcutta)**. UTC run: `2026-11-29T21:02:53.535Z` to `2026-11-29T21:03:28.617Z`. The exact 21-file snapshot and each source SHA-256 are recorded in [the JSON ledger](DD21-permalinks.json).

**Result: completed once, with defects and access limits.** Five GitHub line ranges exceed physical file bounds; two raw files returned 404; eight other destinations returned 429. This closes the bounded citation-checking pass, with those results disclosed. It does not establish an all-green permalink gate. No cited commit, source note, generated page, or existing experiment was changed.

## Coverage

| Check | Result |
|---|---|
| Markdown files / files with HTTPS citations | 21 / 18 |
| Citation occurrences / unique exact URLs | 647 / 583 |
| GitHub blob URLs / deduplicated raw files | 405 / 249 |
| Other citation URLs / deduplicated other fetches | 178 / 177 |
| Distinct GETs | 426, concurrency 10, zero retries |
| Final HTTP status | 416 × 200; 2 × 404; 8 × 429 |
| Anchored GitHub URLs | 335 valid physical ranges; 5 invalid |
| Other blob outcomes | 63 retrieved without anchors; 2 unavailable |
| Blob reference class | 402 immutable commits; 3 mutable main refs |
| Redirects / source files changed during audit | 0 / 0 |

All HTTPS destinations in Markdown inline links, reference definitions and angle autolinks were included conservatively. Cross-checking all HTTPS literals found only two non-citation exclusions: a parameterized GitHub API example and the SGLang git ls-remote command URL. The JSON records their exact locations.

Each GitHub blob file was fetched through raw.githubusercontent.com once at its exact declared owner/repository/ref/path. A line range passes only when 1 <= start <= end <= physical line count; a terminal newline does not create an extra source line. Other exact destinations received anonymous GETs, with HTTP fragments removed because they are not transmitted. Final statuses, timestamps, selected headers, response hashes and complete redirect chains are retained.

## Invalid physical ranges

Every file below returned HTTP 200 at its cited immutable commit. Overlong anchors are defects even if a browser clamps them. The source owner can preserve the pin when correcting the bound, after confirming the resulting span still supports its claim.

| Citation | Occurrence | Requested | File lines |
|---|---|---:|---:|
| [All-Hands-AI/OpenHands/src/types/agent-server/core/base/common.ts](https://github.com/All-Hands-AI/OpenHands/blob/4218622847e58b83e3ba1707ed361b8207d56dc7/src/types/agent-server/core/base/common.ts#L75-L90) | `knowledge/deep-dive/invalidation.md:29` | 75–90 | 88 |
| [anomalyco/opencode/packages/ai/src/cache-policy.ts](https://github.com/anomalyco/opencode/blob/684a894cfa95618a117b90fb92ea8b482f49a9d8/packages/ai/src/cache-policy.ts#L204-L253) | `knowledge/deep-dive/opencode.md:7` | 204–253 | 249 |
| [anomalyco/opencode/packages/ai/src/cache-policy.ts](https://github.com/anomalyco/opencode/blob/684a894cfa95618a117b90fb92ea8b482f49a9d8/packages/ai/src/cache-policy.ts#L232-L253) | `knowledge/deep-dive/opencode.md:11` | 232–253 | 249 |
| [cline/cline/sdk/packages/shared/src/prompt/system/index.ts](https://github.com/cline/cline/blob/d92f9393acec3f7f6d8b2bdf59f2c7e1d23ccb87/sdk/packages/shared/src/prompt/system/index.ts#L1-L10) | `knowledge/deep-dive/cline.md:7` | 1–10 | 9 |
| [RooCodeInc/Roo-Code/src/api/transform/caching/gemini.ts](https://github.com/RooCodeInc/Roo-Code/blob/b867ec9145750d0ae1ff7f02d35406e9bf2a0b16/src/api/transform/caching/gemini.ts#L3-L48) | `knowledge/deep-dive/invalidation.md:25` | 3–48 | 47 |

## Exact files unavailable

The two exact raw destinations returned HTTP 404. This is a public-network observation, not proof that a local Git object or file is absent. No current branch or other commit was substituted; preserve the baseline limitation until a reachable exact evidence route is supplied.

| Citation | Occurrence | Result |
|---|---|---|
| [maintainer/generate.py](https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/fd00a1d0500556b4c7492574ac27f737997f2d76/maintainer/generate.py) | `knowledge/deep-dive/skills-ecosystem.md:13` | Raw GET 404 at `fd00a1d0500556b4c7492574ac27f737997f2d76` |
| [tests/test_generated.py](https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/fd00a1d0500556b4c7492574ac27f737997f2d76/tests/test_generated.py) | `knowledge/deep-dive/skills-ecosystem.md:15` | Raw GET 404 at `fd00a1d0500556b4c7492574ac27f737997f2d76` |

## Anonymous access limits

Each exact destination below returned HTTP 429 on its single GET. They remain inaccessible in this audit. A rate limit does not prove removal or source contradiction. The prior DD21 vLLM 403 and these 429s are separate dated observations. No credentials or provider inference calls were used.

| Destination | Occurrence | Result |
|---|---|---|
| [docs.vllm.ai/en/latest/configuration/engine_args/](https://docs.vllm.ai/en/latest/configuration/engine_args/) | `knowledge/deep-dive/serving.md:70` | HTTP 429 |
| [docs.vllm.ai/en/latest/features/automatic_prefix_caching/](https://docs.vllm.ai/en/latest/features/automatic_prefix_caching/) | `knowledge/deep-dive/invalidation.md:80`, `knowledge/deep-dive/serving.md:56` | HTTP 429 |
| [docs.vllm.ai/en/latest/serving/parallelism_scaling/](https://docs.vllm.ai/en/latest/serving/parallelism_scaling/) | `knowledge/deep-dive/serving.md:61` | HTTP 429 |
| [docs.vllm.ai/en/stable/design/prefix_caching/](https://docs.vllm.ai/en/stable/design/prefix_caching/) | `knowledge/deep-dive/invalidation.md:80`, `knowledge/deep-dive/safety-observability.md:81`, `knowledge/deep-dive/serving.md:57` | HTTP 429 |
| [docs.vllm.ai/projects/production-stack/en/latest/use_cases/kv-cache-aware-routing.html](https://docs.vllm.ai/projects/production-stack/en/latest/use_cases/kv-cache-aware-routing.html) | `knowledge/deep-dive/serving.md:65` | HTTP 429 |
| [docs.vllm.ai/projects/production-stack/en/latest/use_cases/loadaware-routing.html](https://docs.vllm.ai/projects/production-stack/en/latest/use_cases/loadaware-routing.html) | `knowledge/deep-dive/serving.md:66` | HTTP 429 |
| [github.com/Kilo-Org/kilocode/commits/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/provider/transform.ts](https://github.com/Kilo-Org/kilocode/commits/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/provider/transform.ts) | `knowledge/deep-dive/kilo.md:49` | HTTP 429 |
| [github.com/Kilo-Org/kilocode/commits/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/session/prompt.ts](https://github.com/Kilo-Org/kilocode/commits/a070c104494e3fec0ad40bddbfccbfe45e828873/packages/opencode/src/session/prompt.ts) | `knowledge/deep-dive/kilo.md:49` | HTTP 429 |

## Mutability, verification and scope

These three mutable blob citations returned 200 without line anchors; retrieval does not pin them:

- [open-telemetry/semantic-conventions-genai/docs/gen-ai/client-inference.md](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/client-inference.md) — `knowledge/deep-dive/safety-observability.md:73`.
- [open-telemetry/semantic-conventions-genai/docs/gen-ai/gen-ai-token-metrics.md](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-token-metrics.md) — `knowledge/deep-dive/safety-observability.md:73`.
- [vllm-project/vllm/tests/v1/core/test_prefix_caching.py](https://github.com/vllm-project/vllm/blob/main/tests/v1/core/test_prefix_caching.py) — `knowledge/deep-dive/safety-observability.md:81`.

Other landing pages, issues, pull requests, history views, release-tag pages and rolling documentation retain their mutable or version-specific nature. An immutable Git object URL does not establish an installed package, deployed engine, released-wheel contents, current issue status or provider behavior. Zero redirects were observed; no organization name or pin was silently normalized.

Read-back verification passed for all 247 retrieved raw-body SHA-256 values and physical line counts, all 583 citation-to-request mappings, all 426 unique request records, and all 21 final source-file hashes. The one-use checker and public-response cache are ignored under `artifacts/dd21-permalinks/`. The persistent deliverables are this review and its JSON ledger.

Availability and line bounds do not establish semantic entailment, non-GitHub HTML-fragment existence, upstream test correctness, ecosystem saturation, or cache/cost/latency/quality gains. No source experiment or root implementation gate was rerun. Later note edits require a scoped delta check against the recorded hashes.

## Scoped cached anchor closure

Checked `2026-11-29T21:13:53.043Z` against [the correction receipt](DD21-anchor-corrections.json). All five original overlong ranges are closed at unchanged owner/repository/ref/path using retained raw bytes. Four distinct raw files were rehashed; zero downloads, full-inventory scans, source edits or experiments were performed. The original results above remain the dated first-pass record.

| Note | Corrected range | Cached file lines |
|---|---:|---:|
| `knowledge/deep-dive/invalidation.md:29` | [75–88](https://github.com/All-Hands-AI/OpenHands/blob/4218622847e58b83e3ba1707ed361b8207d56dc7/src/types/agent-server/core/base/common.ts#L75-L88) | 88 |
| `knowledge/deep-dive/opencode.md:7` | [204–249](https://github.com/anomalyco/opencode/blob/684a894cfa95618a117b90fb92ea8b482f49a9d8/packages/ai/src/cache-policy.ts#L204-L249) | 249 |
| `knowledge/deep-dive/opencode.md:11` | [232–249](https://github.com/anomalyco/opencode/blob/684a894cfa95618a117b90fb92ea8b482f49a9d8/packages/ai/src/cache-policy.ts#L232-L249) | 249 |
| `knowledge/deep-dive/cline.md:7` | [1–9](https://github.com/cline/cline/blob/d92f9393acec3f7f6d8b2bdf59f2c7e1d23ccb87/sdk/packages/shared/src/prompt/system/index.ts#L1-L9) | 9 |
| `knowledge/deep-dive/invalidation.md:25` | [3–47](https://github.com/RooCodeInc/Roo-Code/blob/b867ec9145750d0ae1ff7f02d35406e9bf2a0b16/src/api/transform/caching/gemini.ts#L3-L47) | 47 |

The three files use CRLF on disk; the supplied receipt new hashes describe their LF-normalized text. Both forms are retained in the JSON. Reversing only the recorded replacements in LF-normalized text reproduces each original audit SHA-256, confirming that the content delta is limited to the receipt edits, alongside newline conversion. The exact current byte hashes are:

| Note | Current byte SHA-256 |
|---|---|
| `knowledge/deep-dive/cline.md` | `c8b6763f74d152a28f56c9ec339f34d1ae2179351b0ec9f643c2161f8e9326ea` |
| `knowledge/deep-dive/opencode.md` | `b8d67d20145da10c60178f018457b9d8229c8208977afd2a659e8aa80b4d791f` |
| `knowledge/deep-dive/invalidation.md` | `4830f87665cf1b18db5db1da9fef7feb04821ea767906c580914372a894118ef` |

The two original own-repository raw 404s remain recorded. The coordinator reports that the cited baseline belongs to local commits not yet pushed; root post-publication public retrieval remains necessary to close that accessibility gate. All eight HTTP 429 limitations and mutable/pinned distinctions remain unchanged. This closure verifies corrected physical ranges, not semantic entailment or later note changes.

## Lead post-publication access closure, 2026-11-29 UTC

Publication commit `87d11f98b71a8d4919a930e9615f4c781ede2e36` made the two previously unpublished base-commit source files available: anonymous raw GETs returned HTTP 200 and exact pinned bytes. One bounded retry of only the eight initial HTTP 429 targets returned HTTP 200 for all eight. Those ten initial access failures are closed; the original first-pass records above and in JSON remain unchanged. See [DD22 publication receipt](DD22-publication.json) for URLs, byte hashes, timing and successful CI/Pages evidence. No completed corpus scan or experiment was repeated. Three mutable main references, rolling documentation, external HTML-fragment checks and bounded semantic sampling retain their original limitations.
