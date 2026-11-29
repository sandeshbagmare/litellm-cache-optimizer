# mini-SWE-agent independent benchmark review

Reviewer: `/root/public_repo_benchmarks/deepagents_case`  
Reviewed: 2026-11-29  
Verdict: **PASS for the scoped offline change and measurements.** Provider cache
improvement and model answer quality remain unverified.

## Independent execution

The reviewer created a separate local clone at upstream revision
`04d809ceab9df28f9adaed044884180159172930`. It did not reuse the case owner's
modified working tree. Baseline and candidate were executed in separate
interpreter processes through the actual `hello_world.main` → `DefaultAgent` →
`LitellmModel.query` → installed LiteLLM Anthropic serializer path. The final
`HTTPHandler.post` call was replaced by a scripted response. No provider was
contacted. Both arms executed the same three harmless echo/submission actions.

The case owner's `run.py` was independently rerun against this separate clone.
The reviewer also wrote an independent recursive comparison rather than relying
only on the owner's `verify.py`.

```powershell
python benchmarks/public-repos/cases/mini-swe-agent/run.py --repo artifacts/public-repo-benchmarks/deepagents/review-mini-swe/repo --python artifacts/public-repo-benchmarks/mini-swe-agent/venv/Scripts/python.exe --variant baseline --output-dir artifacts/public-repo-benchmarks/deepagents/review-mini-swe/recheck
& artifacts/public-repo-benchmarks/mini-swe-agent/venv/Scripts/python.exe benchmarks/public-repos/cases/mini-swe-agent/apply_candidate.py artifacts/public-repo-benchmarks/deepagents/review-mini-swe/repo
python benchmarks/public-repos/cases/mini-swe-agent/run.py --repo artifacts/public-repo-benchmarks/deepagents/review-mini-swe/repo --python artifacts/public-repo-benchmarks/mini-swe-agent/venv/Scripts/python.exe --variant candidate --output-dir artifacts/public-repo-benchmarks/deepagents/review-mini-swe/recheck
python benchmarks/public-repos/cases/mini-swe-agent/verify.py --baseline artifacts/public-repo-benchmarks/deepagents/review-mini-swe/recheck/baseline.json --candidate artifacts/public-repo-benchmarks/deepagents/review-mini-swe/recheck/candidate.json --output artifacts/public-repo-benchmarks/deepagents/review-mini-swe/recheck/comparison.json
```

## Source and change reviewed

The upstream hello-world entry point constructs `LitellmModel` directly. The
existing `get_model` factory selects the same default model class and adds its
existing `default_end` cache policy for names matching its Anthropic-family
selection rule. The candidate uses that factory; it does not add a second cache
policy. This is an **agent-assisted source change**, not an automatic
`cacheopt apply` transformation.

The final candidate also preserves the representation of tool-result content
when marking it: `_set_cache_control` attaches a message-level marker to a tool
message before wrapping its content. This small fix was necessary to satisfy
exact final-wire preservation, as documented below. The existing upstream test
mock target changes with the entry-point import. A second application of the CST
script produced identical hashes for all three changed tracked source/test files.

Primary source links, opened/read 2026-11-29:

- [Pinned hello-world entry point](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/run/hello_world.py)
- [Pinned model factory](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/models/__init__.py)
- [Pinned cache-control helper](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/models/utils/cache_control.py)
- [Pinned LiteLLM call path](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/models/litellm_model.py)

These are observations of this source revision, not claims that a remote model
currently accepts a particular request or that a marker is a cache hit.

## Material issue found and resolved

The first factory-only candidate changed tool-result content from a string to a
single text-block list in requests two and three. Removing `cache_control` alone
therefore did **not** produce identical wire JSON. The reviewer rejected an
"only metadata changed" claim for that candidate and left the publication
blocker open. The comparator was not loosened.

After the small tool-message early-return fix, all three captured full wire
objects are exactly equal after recursively removing **only** `cache_control`.
Comparison uses compact UTF-8 JSON with insertion order retained and no key
sorting. Prompts, tools, tool order, history, action arguments, model, output
limit, and every other captured field remain included. No string/list wrapper
normalization is applied.

| Pair | Baseline wire markers | Candidate wire markers | All other wire fields exact |
|---|---:|---:|---|
| 1 | 0 | 1 | Yes |
| 2 | 0 | 1 | Yes |
| 3 | 0 | 1 | Yes |

The marker paths are `messages[0].content[0]`, `messages[2].content[0]`, and
`messages[4].content[0]` respectively in the final Anthropic wire bodies.

An initial independent reproduction also found that tokenizer assets were fetched
inside the no-network measurement guard. The final runner provisions only public
tokenizer assets before enabling the model-request network lock. The independent
final rerun confirms this precondition works; it is not a model API call.

## Verified numbers and limits

- Baseline boundary guards: **1 expected failure, 1 pass**. The failing case is
  the missing Anthropic marker; the OpenAI control passes.
- Final candidate boundary guards: **3 passed**, zero failed/skipped/errors.
- Final selected upstream/helper/guard suite: **20 passed**, zero failed or
  skipped. This suite includes the three guards; do not add them again as 23
  unique tests.
- Full provider-wire comparisons: **3 of 3 pairs passed** the strict
  metadata-only comparison after the fix.
- Message-text UTF-8 bytes through explicit markers, summed over the three
  requests: **0 → 8,822** (`2,878 + 2,941 + 3,003`). This counts repeated message
  text on each call. It is not unique reusable bytes, provider tokens,
  eligibility, cache reads, or measured cache improvement. Assistant tool-call
  argument JSON and tool schemas are outside this text-only metric.
- Scoped line coverage: **47 of 55 statements, 85.45%**, across
  `minisweagent.run.hello_world` and
  `minisweagent.models.utils.cache_control`. This is neither whole-repository
  coverage nor a claim that every changed line has branch coverage.
- Real provider calls: **0**. Cached tokens, hit rate, cost savings, model latency,
  and answer-quality change: **unavailable**.

The original upstream `test_run_hello_world_end_to_end` also ran independently on
both untouched baseline and the final candidate. It **failed identically in both
arms on this Windows host**: its replacement `os.environ` omits `ComSpec` and
`SystemRoot`, preventing the shell from starting, after which its deterministic
response fixture is exhausted. This is an unresolved platform/test-environment
limitation, not a green test or a candidate regression. The final selected suite
above deliberately excludes that failing original example. A broader earlier
review run produced 24 passes plus this one failure; those passes are not added
to the final suite as distinct tests.

## Evidence retained

Ignored reviewer-owned artifacts:
`artifacts/public-repo-benchmarks/deepagents/review-mini-swe/`.

That directory contains the separate clone, baseline/final candidate traces,
JUnit XML, coverage JSON, strict comparison, independent comparison summary, and
the baseline/final-candidate original-example failure logs. Public reports carry
hashes and measurements rather than full prompt captures. The case owner's
publication report must retain the provider/quality nulls and the failure limit.

No representative model-output evaluation was performed. Exact request
preservation apart from cache metadata is useful correctness evidence; it does
not establish answer quality or actual service-side cache reuse.
