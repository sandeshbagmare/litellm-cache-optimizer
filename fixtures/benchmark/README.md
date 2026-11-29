# Benchmark fixture boundaries

Run `python examples/benchmark_mock_llm.py --benchmark --output artifacts/benchmark.json`
from the repository root. Only the standard library is required. The script also
accepts a mock request as JSON on stdin; `cacheopt.benchmark.mock_request(3)` builds
one. These are task-interpreter fixtures, not language model completions.

The module embeds the declared protocol so installed wheels work without source
checkout fixtures. `protocol.json` independently records its golden arithmetic.
There are twenty scheduled synthetic cases with one cold write and nineteen warm
reads, each paired with an ordinary-only, caching-disabled counterfactual. Forty
local interpreter evaluations check twenty baseline/optimized pairs. The mock
declares 8192 stable and 2048 dynamic units per case; it does not tokenize text.
The zero-write baseline is an explicit simulation assumption.

Quality checks compare the complete ordered instruction/role/tool schemas and
task inputs, then independently check the expected output and tool arguments.
Three controls remove an instruction, remove a required tool, or reorder tools.
Good simulated cache metrics cannot rescue their failed quality gates. These
invariants do not establish production model answer quality.

All rates are illustrative input-only USD rates per million mock units. Output
cost, provider invoices, provider latency and production quality are unavailable.
The measured local loop duration is reported separately and never extrapolated.

`provider_response.schema.json` is only a project capture-envelope schema. No
genuine provider captures are supplied: **real response fixture count is zero**.
The default benchmark never imports LiteLLM or contacts a provider.

The separate live runner requires `CACHEOPT_LIVE_ALLOW_PAID=1`, an explicit
`CACHEOPT_LIVE_MODEL` deployment identifier, and positive
`CACHEOPT_LIVE_BUDGET_USD`. Run through the installed CLI/module with `--live`, or
call `run_live_benchmark`. The budget is an acknowledgement of possible charges,
**not an enforced monetary cap**: no provider prices are guessed. The runner
makes at most two serial calls by default, disables LiteLLM retries, records
metadata/usage without response content, and stops on an error. Infrastructure
may still retry. No real cache-gain or quality comparison is claimed from this
probe. Missing configuration or LiteLLM is reported as unavailable.

The optional `litellm`-marked test sends actual installed LiteLLM completion
requests to a loopback fake upstream. This separately checks package/HTTP usage
wiring and content redaction. Its responses are synthetic and are not added to
the real-response capture count or paid-provider acceptance denominator.
