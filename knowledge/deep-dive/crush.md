# Charmbracelet Crush prompt-caching source review

Retrieved 2026-11-30 (Asia/Kolkata). The source was read from the canonical [charmbracelet/crush repository](https://github.com/charmbracelet/crush) at pinned `main` commit [`1885fe612321930f3220061e6e4d2d09274cfe88`](https://github.com/charmbracelet/crush/commit/1885fe612321930f3220061e6e4d2d09274cfe88), observed 2026-11-29. The repository's root [LICENSE.md](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/LICENSE.md) identifies FSL-1.1-MIT (Functional Source License, with MIT future license). Confidence is high for the pinned source and tests inspected; this review did not run Crush's upstream test suite or make provider calls.

## Request construction

Crush has provider-level prompt caching in `internal/agent/agent.go`. During agent construction it applies provider options to the final tool definition ([lines 944-945](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/internal/agent/agent.go#L944-L945)). In `PrepareStep`, prior provider options are cleared, then the last system message and the final two messages receive cache options ([lines 1065-1085](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/internal/agent/agent.go#L1065-L1085)). The code therefore tries to keep the stable system/tool prefix and the recent conversation tail cacheable, while reapplying options after each prepared step.

`getCacheControlOptions` emits Anthropic-style `cache_control: {type: "ephemeral"}` options for the Anthropic, Bedrock, and Vercel provider keys ([lines 1722-1737](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/internal/agent/agent.go#L1722-L1737)). Setting `CRUSH_DISABLE_ANTHROPIC_CACHE` to a truthy value makes this helper return empty options. The helper is a request-construction switch; these source lines do not establish provider retention, a cache hit, or savings.

Every regular run, summary, and title request also carries `x-session-id` and `x-session-affinity`, both derived from an opaque session hash ([`sessionHeaders`](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/internal/agent/agent.go#L1739-L1750)). This is an affinity hint for the service or gateway, not evidence that providers share KV state across replicas. The behavior was introduced by [the July 2026 cache-affinity commit](https://github.com/charmbracelet/crush/commit/ebd845c003579484171922fda8a671367eee7684).

## Usage accounting and tests

Crush counts prompt context as `InputTokens + CacheReadTokens + CacheCreationTokens` ([`contextTokens`](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/internal/agent/agent.go#L2276-L2284)). The comment explains that Anthropic, Bedrock, and Vercel report disjoint cached-read, cache-write, and uncached buckets, and that all three occupy the context window. The cost path separately prices cache creation and cache reads through the model pricing fields ([`usageCost`](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/internal/agent/agent.go#L2238-L2247)).

[`TestUpdateSessionUsageCountsCacheTokensAsContext`](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/internal/agent/usage_fallback_test.go#L218-L244) exercises both a cache-read plus cache-write case and a cache-expired/cache-write-only case. The related [September 2026 fix](https://github.com/charmbracelet/crush/commit/a98394ff35cd97379f4a68bdf9169879eb4d7b2b) changed token counters to include cache-creation tokens and added that regression test. The test checks arithmetic and session counters; it does not send an API request.

I found no pinned `*_test.go` coverage that directly asserts cache-control placement on the serialized Anthropic/Bedrock/Vercel request, or that toggling `CRUSH_DISABLE_ANTHROPIC_CACHE` removes the markers. The implementation and token-accounting test should therefore be treated as separate evidence: one establishes source behavior, the other checks usage accounting.

## History and documentation caveat

The cache-marker implementation is present in the [initial setup commit](https://github.com/charmbracelet/crush/commit/477f8462728bf2129880bbae473e5eb959afb8b4) (2025-10-01). [Commit `0cb3de6e`](https://github.com/charmbracelet/crush/commit/0cb3de6e3c2f11135d0bc2aee16b85c028722dd3) (2025-10-20) added the `CRUSH_DISABLE_ANTHROPIC_CACHE` escape hatch and Bedrock cache options. The [session-affinity commit](https://github.com/charmbracelet/crush/commit/ebd845c003579484171922fda8a671367eee7684) followed in July 2026, and the [cache-creation accounting fix](https://github.com/charmbracelet/crush/commit/a98394ff35cd97379f4a68bdf9169879eb4d7b2b) followed in September 2026.

There is a stale-looking README statement: [README.md line 822](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/README.md#L822) says that Anthropic models through Bedrock run "with caching disabled," while the pinned runtime helper explicitly includes Bedrock cache-control options. The source and README should not be treated as consistent evidence on Bedrock's default until that prose is reconciled. The `CRUSH_DISABLE_ANTHROPIC_CACHE` environment switch remains an explicit runtime opt-out.

## Evidence boundary

- These findings describe request construction, session-affinity headers, and local usage accounting in the pinned tree.
- Cache-control markers and affinity headers do not prove provider-side cache retention, hit rate, billable savings, latency improvement, or answer-quality change.
- No provider request, live cache measurement, or upstream test run was performed for this review.
- Crush also contains unrelated UI, provider-catalog, and workspace caches; those are not evidence of LLM prompt caching and are outside this note.

## Primary source links

- [`internal/agent/agent.go`](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/internal/agent/agent.go)
- [`internal/agent/usage_fallback_test.go`](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/internal/agent/usage_fallback_test.go)
- [`README.md`](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/README.md)
- [`LICENSE.md`](https://github.com/charmbracelet/crush/blob/1885fe612321930f3220061e6e4d2d09274cfe88/LICENSE.md)
