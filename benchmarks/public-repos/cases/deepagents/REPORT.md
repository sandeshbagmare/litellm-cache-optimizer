# Deep Agents: already-optimized control

As of 2026-11-29. This case is an audited control, **not one of the five claimed
improvements**. No source change was made. A scoped audit did not identify a safe
new default optimization worth applying. That does not establish that every
Deep Agents workflow is optimal.

Repository: https://github.com/langchain-ai/deepagents

Pinned revision: `d4841f3eac26eeff83b33068653601f292196ab1`.

License: MIT, LangChain, Inc.; retained in `LICENSE.upstream`.

## What was observed

The pinned SDK appends provider-specific Anthropic, optional Bedrock, and optional
Fireworks prompt-caching middleware. Forked sub-agent assembly deliberately keeps
the parent's system prompt and tools. The upstream payload tests exercise the
real graph and provider adapters through scripted HTTP transports.

Sources, retrieved 2026-11-29:

- [Cache middleware assembly](https://github.com/langchain-ai/deepagents/blob/d4841f3eac26eeff83b33068653601f292196ab1/libs/deepagents/deepagents/middleware/_prompt_caching.py)
- [Graph and fork assembly](https://github.com/langchain-ai/deepagents/blob/d4841f3eac26eeff83b33068653601f292196ab1/libs/deepagents/deepagents/graph.py)
- [Upstream wire-payload tests](https://github.com/langchain-ai/deepagents/blob/d4841f3eac26eeff83b33068653601f292196ab1/libs/deepagents/tests/unit_tests/middleware/test_fork_payload.py)

Sorting skills again was considered and rejected: the inspected built-in
filesystem, state, store, and composite backends already provide deterministic
directory ordering. Changing sub-agent isolation into fork mode was also rejected
as a default optimization: sharing parent context is a behavioral decision.
Neither was represented as an improvement.

## Executed result

**37 upstream tests passed; zero failed, skipped, or errored in the final run.**
The test module covers Anthropic sync/async fork paths, string/block system
content, memory/no-memory, user/tool endings, optional fork instructions, OpenAI
fork paths, and system-addendum marker boundaries. This is the test module's
scope, not a whole-repository result.

An additional capture ran the real graph and adapters against upstream
`httpx.MockTransport` responses: three outgoing requests per adapter, six total.
The following serialized components were exactly equal between parent and fork:

| Adapter | Observed component | UTF-8 bytes | Equality |
|---|---|---:|---|
| Anthropic | Tools | 10,194 | Exact |
| Anthropic | System | 87 | Exact |
| OpenAI | Tools | 10,274 | Exact |
| OpenAI | Parent input retained as fork prefix | 122 | Exact |

The bytes use `json.dumps(..., ensure_ascii=False, separators=(",", ":"))` on
components decoded from the outgoing HTTP body. They are **not provider tokens**,
cache hit rates, or the provider's internal cache-key serialization. The small
synthetic system/task content merely exercises the existing control; it was not
padded to create artificial cache eligibility. Request captures remain under the
ignored `artifacts/` directory.

No model API calls were made. The network guard permitted loopback connections
for Windows event-loop setup and rejected other socket connections; no rejected
connection occurred. The model stubs supplied explicit dummy test credentials.

| Result | Value |
|---|---|
| Source changes | 0 |
| Provider cache improvement | Not measured |
| Provider cached tokens/hit rate | Not measured |
| Provider cost/latency change | Not measured |
| Model answer-quality change | Not measured |
| Coverage | Not collected for unchanged third-party source |

## Dependency correction and limits

An initial environment inherited Anthropic SDK 1.13.0, while this pinned
repository's lock file selects 0.120.0. Its HTTP client type differed from the
upstream fixture. A blanket socket block also prevented Windows asyncio's local
socket setup. Those initial test failures were environmental and are retained in
the ignored logs; they are not reported as upstream prompt-cache failures.

The final isolated environment installed the lock-selected Anthropic 0.120.0,
and `control.py` blocks external connections while permitting local setup. The
unchanged upstream test module then passed. The source `uv.lock` provides the
primary evidence for that SDK choice:
[pinned lock file](https://github.com/langchain-ai/deepagents/blob/d4841f3eac26eeff83b33068653601f292196ab1/libs/deepagents/uv.lock).

The existing cacheopt read-only audit was also run. Its scanner is focused on
LiteLLM applications; Deep Agents uses LangChain adapters. The audit output is
retained as an inventory and is not presented as a complete framework-aware
reconstruction. No provider behavior or answer-quality conclusions follow from
the scripted responses.

## Reproduce

From the optimizer repository root, using PowerShell:

```powershell
git clone https://github.com/langchain-ai/deepagents artifacts/public-repo-benchmarks/deepagents/repo
git -C artifacts/public-repo-benchmarks/deepagents/repo checkout d4841f3eac26eeff83b33068653601f292196ab1
python -m venv artifacts/public-repo-benchmarks/deepagents/venv
$python = "artifacts/public-repo-benchmarks/deepagents/venv/Scripts/python.exe"
& $python -m pip install -e ./artifacts/public-repo-benchmarks/deepagents/repo/libs/deepagents langchain-openai==1.8.5 langchain-aws==1.10.0 anthropic==0.120.0 pytest==9.1.1 pytest-asyncio==1.4.0 pytest-benchmark==5.3.1
& $python benchmarks/public-repos/cases/deepagents/control.py --repo artifacts/public-repo-benchmarks/deepagents/repo --output artifacts/public-repo-benchmarks/deepagents/control
```

The reproducer refuses a different revision or changed tracked upstream source.
It emits JUnit XML, a machine-readable result, and ignored full request captures.
`result.json` contains the observed environment and public component hashes from
the recorded run. A future dependency resolution can differ; retain that output
when comparing runs.
