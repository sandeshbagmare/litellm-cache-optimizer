# Independent mini-swe-agent benchmark review

What this change does: The candidate routes the small `hello_world` example through mini-swe-agent's existing model factory, then preserves tool-result content representation when applying that factory's cache policy. The ordinary `mini` CLI already uses that factory; this case does not establish a repository-wide missing-cache defect.

**Verdict: PASS for the stated offline request-construction scope.** Provider caching benefit and model answer quality remain unverified.

Reviewed on **2026-11-29** by the native independent agent `/root/public_repo_benchmarks/mini_swe_scout/mini_independent_review`. Pinned upstream: `SWE-agent/mini-swe-agent` commit `04d809ceab9df28f9adaed044884180159172930`.

## Independent verification

- Four initial static assertions passed: the original candidate changed exactly the intended example import/call, its CST operation was idempotent, its positional factory argument matched the real signature, and the main CLI already used the factory.
- After the final helper correction, **30 fresh artifact/source assertions passed**. These checked the pinned commit, exact capture counts, complete parsed request equality after recursively removing only `cache_control`, marker values and final-block placement, retained message-text byte counts, matching semantic hashes, fresh capture time, null provider/quality results, unchanged helper functions outside the intended edit, and idempotence.
- Independently reran `python -m pytest tests/run/test_hello_world_cache_boundary.py -q -p no:cacheprovider` in the case's isolated interpreter with a sanitized environment: **3 passed, 3 Pydantic warnings, exit 0**. The interpreter was Python 3.14.8. No provider account or inherited API credentials were used.
- Read the owner's final focused upstream log: **20 passed, 4 warnings**. This review did not independently repeat that entire upstream set.
- Read the original-example status artifact: its existing fixture test exited **1 for both baseline and candidate**. This inherited Windows/environment limitation must remain disclosed; it must not be represented as a passing full repository suite.

## Independently recomputed results

| Check | Baseline | Candidate |
|---|---:|---:|
| Captured final provider request bodies | 3 | 3 |
| Requests containing an explicit cache marker | 0 | 3 |
| Markers per request | 0, 0, 0 | 1, 1, 1 |
| Message-text UTF-8 bytes per request | 2,878 / 2,941 / 3,003 | 2,878 / 2,941 / 3,003 |
| Message-text bytes through explicit markers, summed across these requests | 0 | 8,822 |
| Full parsed request pairs equal after removing only `cache_control` | — | 3 / 3 |

Candidate marker paths are `messages/0/content/0`, `messages/2/content/0`, and `messages/4/content/0`. Each is the final provider content block for its request and has exactly `{"type":"ephemeral"}`. The marker-free wire hashes are respectively:

- `17693600d76cf433c37251faebf520a0a87b1df54d0daeb35c8200a45960a854`
- `2684f452475d1b7e05a968da657fa52229f05086adde0011956fc4b6b4097844`
- `4fc6f679063ef99f6def1a0284dc84d237d668ca862696b236e7b2caa65987ce`

The 8,822-byte total is a repeated-traffic **message-text accounting metric**. It excludes tool schemas, tool-input JSON and provider tokenization. It is not unique cache capacity, eligible tokens, a hit rate, a cache read/write measurement, or proof that this small workload reaches any provider minimum.

## Material issues found and resolved during review

1. LiteLLM's installed encoding module overrode `TIKTOKEN_CACHE_DIR`, so the first adapter-level attempt tried to fetch a public tokenizer asset after the network lock. The runner now sets `CUSTOM_TIKTOKEN_CACHE_DIR` to the preloaded public-asset cache. Failed earlier attempts are not the approved measurements.
2. Failed reruns left older result JSON at the canonical paths. The runner now removes its target result before a new capture and requires successful execution. The baseline RED test is checked through JUnit for its specific expected Anthropic failure, rather than accepting any failure.
3. The initial factory-only candidate changed the final tool-result content from a string to a singleton text-block array. The strict full-wire comparison caught this in requests 2 and 3. The helper now uses its existing top-level marker path immediately for tool messages, preserving the original representation; the comparator was not weakened.
4. The first CST helper edit also matched `_get_content_text`. The transformer is now scoped to `_set_cache_control`; fresh assertions verified `_get_content_text` and `_clear_cache_control` against upstream ASTs.

## Sources and scope

Primary source observations, retrieved/inspected **2026-11-29**, high confidence for the pinned code and local experiment only:

- [Original Python-bindings example](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/run/hello_world.py): direct constructor call.
- [Existing model factory](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/models/__init__.py): existing Anthropic-name cache configuration and factory signature.
- [Main CLI](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/run/mini.py): existing factory use.
- [Original cache helper](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/models/utils/cache_control.py): original string-to-block wrapping followed by tool-message metadata placement.
- [MIT license](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/LICENSE.md).
- Installed LiteLLM **1.111.1** source: `litellm_core_utils/default_encoding.py`, `llms/anthropic/chat/handler.py`, and `llms/anthropic/chat/transformation.py`; exact local version recorded in the captures. No universal provider service behavior is inferred from these sources.

The actual path under test was `hello_world.main → DefaultAgent → LitellmModel.query → LiteLLM's Anthropic adapter → mocked HTTPHandler.post`. Real local echo commands and the termination path ran. Provider responses and the cost bookkeeping callback were synthetic; socket connections were blocked during the agent run. Full prompt/request traces remain in ignored artifacts, while this review contains only hashes, counts, locations and limitations.

Reviewed artifact SHA-256 values:

| Artifact | SHA-256 |
|---|---|
| `baseline.json` | `b552d7e1c6554e75b8d50e2b934aade1d886a697038dbec3c26eabb5ee9d6b1f` |
| `candidate.json` | `5338861a974ac48b457a93b8541027186384f1f8b3821aee6f7a35467b528f35` |
| `comparison.json` | `e0c412e16dddb170a739092e96e4b789e639a35a7764dd5fa2910f22297f5c20` |

Not checked: real provider cache eligibility, cache reads/writes, billed tokens, cost savings, inference latency, generated-answer quality, other mini-swe-agent entry points, or the complete upstream suite. All corresponding measurement fields remain null, not zero.
