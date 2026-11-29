# Independent OpenManus offline benchmark review

Reviewer: `/root/public_repo_benchmarks/gptme_case`. Date: **2026-11-29**. Pinned upstream: [`FoundationAgents/OpenManus@3309bf4e416fb1c74b008f3e86494439a31bad53`](https://github.com/FoundationAgents/OpenManus/tree/3309bf4e416fb1c74b008f3e86494439a31bad53).

**Conditional pass for the stated controlled offline determinism result. No provider-performance or answer-quality result was verified.** The review did not change upstream source, the case harness or the candidate patch.

## Independent execution

1. Reran the case test suite in its Python 3.12.16 virtual environment: **6 passed**, with existing pytest-asyncio/Pydantic warnings. Command: `artifacts/public-repo-benchmarks/openmanus/venv312/Scripts/python.exe -m pytest benchmarks/public-repos/cases/openmanus/test_case.py -q -p no:cacheprovider`, with `OPENMANUS_BENCHMARK_REPO` set to the isolated clone.
2. Independently loaded the original `ToolCollection.to_params` method from `git show 3309bf4e416fb1c74b008f3e86494439a31bad53:app/tool/tool_collection.py` using its AST. Replaced the candidate method **in memory only**, captured the two controlled MCP discovery orders, restored the candidate method, and repeated both captures. The real request builder and OpenAI SDK serializer in the case harness executed for these **4 additional local SDK/MockTransport captures**.
3. Confirmed that the two baseline static-prefix projections differ and the two candidate projections match. Exact message content, all six tool schemas keyed by name, collection execution order and tool-dispatch identity were preserved in this workload. These checks are request invariants, not model-answer equivalence.

The independent script and JSON evidence are in the ignored `artifacts/public-repo-benchmarks/openmanus/independent_review.py` and `.json`; the test log is `independent-review-tests.log`. No paid or real provider calls occurred.

## Source and patch assessment

The [upstream collection](https://github.com/FoundationAgents/OpenManus/blob/3309bf4e416fb1c74b008f3e86494439a31bad53/app/tool/tool_collection.py) serializes tools in its stored tuple order. The [MCP client](https://github.com/FoundationAgents/OpenManus/blob/3309bf4e416fb1c74b008f3e86494439a31bad53/app/tool/mcp.py) adds tools returned by discovery. The candidate changes only schema serialization to a name-sorted traversal; it leaves the execution tuple and lookup map intact. The AST-targeted patch is small and has an explicit changed-target refusal. Source confidence is high for these pinned paths, which were inspected locally on the retrieval date.

The original case's 12-request controlled alternating-order experiment reports **2 → 1 distinct static-prefix projections**, **0/11 → 11/11 identical adjacent projections**, and **3,566 → 3,787 mean common tool-schema bytes**. I independently reproduced the direction and equality invariant with the 4 captures above; I did not relabel the replay as real cache hits.

## Conditions and risks that must remain visible

- The reversal is a **controlled MCP discovery-order fault**. The production frequency of that fault was not measured. A server already returning stable order may gain nothing.
- The reported 4,239-byte prefix is a local projection of `tools` and the first system message. It is not the provider's internal serialization, a tokenizer result, or a measured cache-eligible token count.
- Alphabetical ordering changes model-visible tool order even for stable built-in tools. Preserving schemas and dispatch does **not** prove unchanged model choices or answer quality. This ordering change requires an explicit accepted review decision and quality evaluation for the user's workloads before production adoption.
- The harness uses actual upstream request code and SDK serialization, with configuration, logging and AWS setup isolated. Core tool schema literals are source-extracted, and MCP discovery returns public fixture schemas. No actual browser, user tool, MCP server connection or model task was executed.
- All provider hit rates, cached tokens, costs, latency effects and model quality remain `null`. The fake usage response is excluded from those metrics.
- I did not verify the entire upstream test suite, all error/streaming paths, or every provider route. Confidence applies to the tested request-shape invariants only.

Publication is accurate if these limitations accompany the numbers and the case remains described as agent-assisted source optimization, not an automatic optimizer-engine transformation or a proven end-to-end cache/quality gain.
