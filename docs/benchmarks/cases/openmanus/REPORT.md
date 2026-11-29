# OpenManus: stable presentation of MCP tools

**Scope: offline request-boundary experiment. Provider effect and answer quality remain unverified.**

The experiment uses the public [FoundationAgents/OpenManus](https://github.com/FoundationAgents/OpenManus) source at commit `3309bf4e416fb1c74b008f3e86494439a31bad53`, retrieved November 29, 2026. Its MIT copyright and license are retained in [upstream-LICENSE.txt](upstream-LICENSE.txt). [result.json](result.json) carries the source URLs, environment, exact metric definitions, confidence, limitations, and artifact digests.

## What changed

The original [`ToolCollection.to_params`](https://github.com/FoundationAgents/OpenManus/blob/3309bf4e416fb1c74b008f3e86494439a31bad53/app/tool/tool_collection.py) presents tools in insertion order. [`MCPClients._initialize_and_list_tools`](https://github.com/FoundationAgents/OpenManus/blob/3309bf4e416fb1c74b008f3e86494439a31bad53/app/tool/mcp.py) builds that order from the server's discovery response, and [`Manus.connect_mcp_server`](https://github.com/FoundationAgents/OpenManus/blob/3309bf4e416fb1c74b008f3e86494439a31bad53/app/agent/manus.py) adds those tools to its available collection. These are source observations, not a claim that every production MCP server changes its order.

The [one-line candidate patch](candidate.patch) sorts only the serialized tool presentation by function name. The execution tuple and name-based dispatch map keep their original order and object identity. The AST-targeted application script applies the change once and reports no change on a second run. No prompt wording is rewritten, no content is removed, and no padding is added.

**Risk:** the tool list is visible to the model. A different order may affect tool preferences or answers. Schema equality, preserved dispatch, and these local tests do not establish answer-quality equivalence. The candidate needs a paired task-quality evaluation before deployment.

## Measured results

| Local measurement | Baseline | Candidate |
| --- | ---: | ---: |
| Captured requests in the measured workload | 12 | 12 |
| Distinct static request-field projections | 2 | 1 |
| Identical adjacent projections | 0 / 11 | 11 / 11 |
| Static projection size, UTF-8 bytes | 4,239 | 4,239 |
| Tool-array serialization size, UTF-8 bytes | 3,787 | 3,787 |
| Mean adjacent common tool-array prefix, UTF-8 bytes | 3,566 | 3,787 |
| Per-request schema/message invariant checks | 12 / 12 | 12 / 12 |
| Focused regression tests | 5 passed, 1 failed | 6 passed, 0 failed |

The local common tool-schema prefix increased by **221 bytes (6.20%)**. The stability regression fails on the original source and passes on the candidate. The twelve-request workload alternates the two discovery orders; its adjacent-equality percentage is a deliberately adversarial fixture measurement, **not a production cache-hit rate**.

The 4,239-byte static projection is compact UTF-8 JSON containing the captured tools and first system message. This framing is defined by the benchmark. It is **not** the provider's undocumented internal cache/token serialization or a contiguous prefix claimed to exist in the HTTP body. The latest task varies per request. The full captured SDK request bodies are retained only in ignored local artifacts.

Provider cache-hit rate, cached tokens, uncached tokens, effective cost change, provider latency change, and answer-quality change are all **null / not measured**. There were **zero real provider calls**. The fixture may be below the selected provider/model's cache minimum; this experiment makes no eligibility or savings claim.

## What actually executes

The experiment executes the pinned upstream `MCPClients` discovery conversion, `MCPClientTool`, `BaseTool.to_param`, `ToolCollection.to_params`, and [`LLM.ask_tool`](https://github.com/FoundationAgents/OpenManus/blob/3309bf4e416fb1c74b008f3e86494439a31bad53/app/llm.py). The pinned OpenAI SDK `1.66.3` serializes each outgoing request into an HTTPX `MockTransport` handler. That handler captures the actual body locally; no model endpoint is contacted.

The four standard OpenManus tool schemas and its system template are read from exact public source literals. The two MCP browser schemas match the upstream [`FakeSession` test fixture](https://github.com/FoundationAgents/OpenManus/blob/3309bf4e416fb1c74b008f3e86494439a31bad53/tests/tools/test_browser_use_mcp.py). Tool executors are not imported or run. Configuration, logging, and unused Bedrock initialization are isolated with explicit support-module stubs. The LLM instance bypasses configuration/credential constructors. Token-count validation uses dummy bookkeeping and produces **no measured token counts**.

Paired-request checks prove that non-tool JSON fields remain equal, every named tool schema remains equal, and system/task text remains exact. Separate tests check dispatch identity, execution collection order, repeated serialization, caller-local mutation, and an empty tool collection.

## Test and coverage boundaries

- The new focused suite has six tests. Only `test_tool_prefix_stable_across_mcp_discovery_order` fails against the original code; all six pass after the patch.
- Two **original upstream MCP test bodies** also pass when executed as an explicit AST slice with isolated support imports. Their function bodies are unchanged; pytest decorators are omitted for direct async execution.
- The complete upstream `tests/tools/test_browser_use_mcp.py` was attempted and stopped during collection because `boto3` is absent from the deliberately lean environment. The complete upstream suite is **not claimed to pass**.
- The changed `to_params` function has **1 / 1 executable statements covered (100%)**. The whole touched module has **20 / 45 statements covered (44.44%)** in the focused run. This is not full-application coverage.
- Ruff and strict mypy validate the benchmark harness separately. They do not certify the entire upstream repository.

The first attempt to install the historical upstream dependency pins under Python 3.14 failed because native dependencies lacked usable wheels/build prerequisites. An isolated Python **3.12.16** environment successfully installs the pinned dependencies. No shared application environment was changed.

## What the optimizer found

The actual `cacheopt audit` command scanned **97 files and produced 0 findings** for this checkout. This is a direct OpenAI SDK code path rather than a LiteLLM call. The current automatic static scanner did not find this opportunity. An agent identified, reviewed, and applied the source candidate manually. This benchmark does not imply the CLI automatically transforms OpenManus.

## Reproduce

Create an isolated Python 3.12 environment and install [requirements.txt](requirements.txt), then run the baseline/candidate workflow with one command:

```text
python benchmarks/public-repos/cases/openmanus/reproduce.py --work-dir artifacts/public-repo-benchmarks/openmanus/user-reproduction
```

The output directory must not already exist. The command creates a dedicated public checkout, pins the exact revision, confirms the expected original failure, applies the candidate, confirms idempotency and passing tests, captures both measured workloads, checks paired request invariants, and writes coverage, original-test-slice results, the patch, raw captures, and metric JSON. It never resets an existing checkout. Network use is limited to retrieving the public Git repository; the request workload is local.

To run only the candidate tests against an existing prepared clone, set `OPENMANUS_BENCHMARK_REPO` to its absolute path and invoke `python -m pytest benchmarks/public-repos/cases/openmanus/test_case.py -q -p no:cacheprovider` using the isolated interpreter.

## Remaining work

A production claim needs an explicitly selected provider/model, a valid account, authorized spending, adequate natural prompt length, paired cold/warm usage records, and an answer-quality dataset. This case does not test streaming, full agent loops, actual browser/tool execution, AWS routing, or multimodal behavior. Sorting cannot preserve a cache prefix when the tool set or schema really changes.
