# MEAS05 independent real-local inference review

Reviewer: `/root/local_inference_recon`
Reviewed: 2026-11-30 UTC
Task: independent protocol and result-interpretation review; no harness authorship

## Protocol verdict

**No blocking protocol or code finding in the reviewed eight-pair experiment.**
This verdict covers the frozen design and code inspected before execution. It is
not evidence of a completed model run, a passing answer-quality result, or a
measured speedup. Actual results still require the focused interpretation pass
below.

The harness measures one local backend's conditional request-level KV-prefix
reuse benefit on a public synthetic lookup task. It does not measure paid
provider caching, provider bills, application-wide savings, or general output
quality. Keep those boundaries beside every public result.

## Scope and evidence

Read `AGENTS.md`, current coordination status and task entries,
`benchmarks/local-inference/run.py`, its README,
`tests/test_local_inference.py`, and the called
`src/cacheopt/regression.py:evaluate_quality` implementation. Applied the local
LLM evaluation and Ponytail code-review skills. Read the already-downloaded
official b12774 server README and runtime metadata. No network requests, tests,
inference, model downloads, or unrelated edits were performed for this review.

Primary backend contract, retrieved by the execution owner on 2026-11-30:
[official b12774 server README](https://github.com/ggml-org/llama.cpp/blob/b12774/tools/server/README.md).
The retained copy's lines 510, 604-606 describe prefix reuse and slot selection;
lines 1555-1571 identify `cache_n` as reused prompt tokens, `prompt_n` as newly
processed prompt tokens, and context usage as their sum plus predicted tokens.
The execution receipt must bind this tagged contract to the exact source commit,
downloaded binary hash, model revision/hash, backend options, and hardware.

## Reviewed safeguards

| Question | Finding and code evidence |
| --- | --- |
| Are conditions meaningfully paired? | `run.py:302-312` renders each lookup once, uses its identical prompt in both arms, independently sends an uncached common primer immediately before each arm, and alternates cold/warm versus warm/cold order. No previous evaluated answer is supplied as the next lookup's primer. |
| Are startup and priming hidden? | `run.py:305-316,345-350` records all inference work. For eight cases the design is 37 requests: 1 warmup, 18 primers, 16 primary requests, and 2 controls. `summarize` at lines 242-268 includes only successful primary measured rows. This is a disclosed conditional-request comparison, not an end-to-end benchmark including warmup expense. |
| Is the denominator valid? | `run.py:216-225,245-259` uses the native `cache_n + prompt_n` input denominator, then sums native counters before calculating reuse. It neither averages per-request percentages nor substitutes predicted/output tokens. Missing counters preserve nulls and explicit coverage. The downloaded official contract supports these field meanings. |
| Is first-content timing actually content? | `run.py:153-198,201-213` starts the monotonic timer before opening the HTTP request and records the first nonempty native `content` string. Role-only, progress, comment, and empty events do not start the content clock. Completion wall time ends at the final `stop=true` event. This includes client/transport parsing overhead and is not an internal model-emission timestamp. |
| Do controls detect the intended state change? | `run.py:313-333` independently primes an exact-repeat positive control and an early-system-edit negative control. Validity requires positive reuse, strictly less reuse after the early edit, and zero measured cold-arm reuse. The measured warm arm is not required to improve; a genuine zero or negative benefit can be reported. |
| Is correctness independent of successful HTTP? | `run.py:49-61,279-282,310-312,351` defines expected answers without model outputs, retains all planned pairs, and calls the existing exact-reference grader. `regression.py:349-434` fails an incorrect optimized answer even when the baseline is also wrong, and does not silently drop missing pairs. Normalization strips only surrounding whitespace. |
| Is a quality failure hidden as a successful experiment? | It is separately reported: completion status, `experiment_valid`, and `quality.status` have different meanings. The CLI at `run.py:380` exits nonzero for invalid or nonpassing quality. Public prose must retain all three distinctions. |
| Are secrets and real prompts protected? | `run.py:76-131` allows only credential-free literal HTTP loopback, disables environment proxies and redirects, and bounds template bodies. `run.py:216-225,285-300` exports selected counters, hashes, and correctness flags, not generated answer text, unknown server fields, or server/model filesystem paths. The only exported fixture is the source-defined public synthetic catalogue. |
| Are provider or money claims fabricated? | `run.py:336,352-360` labels origin `real_local_inference`, keeps provider-billed and electricity costs null, and states the local/model/task scope. No remote-provider token counters or simulated prices are introduced. |

The test file contains focused fake-transport checks for SSE timing, malformed
events, missing/invalid counters, partial pairs, quality failure, retained request
counts, proxy/redirect boundaries, and response-field redaction. Those tests are
code-contract evidence only. This reviewer did not repeat the execution owner's
reported test run or count fake responses as real inference.

## Publication and interpretation requirements

1. Name latency effects as **conditional warm-request** benefits. Primers,
   warmup and controls are excluded from the 16-request primary denominator;
   their existence and full 37-request count must remain visible. Do not claim
   an overall task-cost reduction from the primary table.
2. State that the reduction is `1 - median(warm) / median(cold)`. Eight lookup
   pairs with alternating order are a bounded local observation, not a
   randomized population result or a confidence interval.
3. Report both arms' exact-reference accuracy and the complete paired quality
   result. Output agreement alone is insufficient: matching wrong answers are
   still wrong. A pass covers only the disclosed synthetic lookups.
4. Verify every successful record's truncation flag and warnings, every cold
   count, all primer cache counts, prompt-hash equality within each pair, native
   token totals, both controls, and the declared request counts in the actual
   receipt before freezing the result. The harness gates most of these; the
   receipt review additionally checks paired hashes and primer counters.
5. Preserve pilot/failure receipts and freeze fixture choices before the full
   run. Do not select cases, change the metric, or drop bad answers after seeing
   the final run. Further diagnostics must be separately labelled.
6. Publish a sanitized environment/identity receipt. Keep private machine paths,
   raw machine logs, downloaded model/binary assets, and endpoint process details
   out of the public report. Retain enough versions, hashes, options and hardware
   facts to reproduce the run.
7. Do not infer remote provider billing, TTL/minimum-prefix behavior, LiteLLM
   integration performance, or production task quality from this native local
   server experiment. They remain unmeasured by this protocol.

## Observed protocol correction: retained RAM snapshots

The first full run, retained as
`artifacts/real-inference/attempt-1-final.json`, completed all 37 requests but
correctly reported `experiment_valid=false`. Its exact-repeat and early-edit
controls both reused 1,025 tokens. The early-edit control therefore failed:
prior work in the same server process could supply that changed prompt from a
retained RAM snapshot. Zero reuse in uncached primers alone did not establish
that the next cached request could see only the immediately preceding primer.
The initial code review did not establish the external server's retained-state
configuration; the experiment's negative control exposed that limit.

The official pinned server README lines 169-171 and the retained native
`--help` output lines 457-467 document that `--cache-ram 0` disables the RAM
cache and that idle-slot prompt snapshots require this cache. This supports the
execution owner's correction: a fresh process with `cache_ram_mib` changed from
64 to 0. Comparison of the two frozen receipts found no other change in the
listed server options, harness digest, or model identity. The fixture and
protocol objects in the two result receipts are equal. This review establishes
consistency of the retained records; it did not independently launch or observe
the fresh process.

The separate four-request state check,
`artifacts/real-inference/state-isolation-check.json`, records uncached A then
cached early-edit B twice. A reused zero tokens both times, and B reused four
tokens both times, including after the process had already seen B. All four
requests succeeded without warnings or truncation. The corrected full run also
records four reused tokens for the early-edit control, versus 1,025 for exact
repeat. Thus the retained check closes the observed snapshot confound for this
experiment without changing its questions or tuning away the poor answers.

The immutable corrected freeze retains an inherited protocol sentence saying
there were no server-setting changes after the pilot. Read alone that sentence
is stale: the same receipt's explicit `setup_correction` records the one changed
flag and retained failed attempt. Public narrative must state this correction
directly; do not silently rewrite the original frozen receipt or claim that no
configuration change occurred.

## Actual-results interpretation: corrected attempt 2

**The corrected receipt supports the conditional local cache/latency result.
The exact-reference quality gate failed. This is not an adoption endorsement.**

Inspected `artifacts/real-inference/attempt-2-final.json` without repeating
inference, network requests, or tests. Independently recomputed the primary
denominators, medians, correctness counts, and pair identities from its records
rather than accepting only its precomputed summary.

| Primary metric | Cold, eight requests | Warm, eight requests |
| --- | ---: | ---: |
| Native reused prompt tokens | 0 | 8,129 |
| Native newly processed prompt tokens | 8,208 | 79 |
| Native input denominator | 8,208 | 8,208 |
| Token-weighted native reuse | 0% | 99.0375243665% |
| Median client wall time | 891.15815 ms | 122.4563 ms |
| Median first-nonempty-content time | 837.33695 ms | 63.61125 ms |
| Median native prompt-processing time | 807.8245 ms | 41.6785 ms |
| Exact-reference answers correct | **4/8** | **4/8** |

The ratio-derived median wall-time reduction is 86.2587465536%; the corresponding
first-content reduction is 92.4031478606%. These describe primary lookup requests
conditioned on the recorded priming state, excluding the cost of primers,
warmup, and controls. They do not establish end-to-end task savings, provider
cache behavior, monetary savings, or general quality preservation.

Additional independent receipt checks:

- All 37 requests have success status, `truncated=false`, and no warnings.
  There are exactly 1 warmup, 18 primers, 16 primary requests, and 2 controls.
- Every primary request has 1,026 native input tokens. All 18 primers and all
  eight cold primary requests have `cache_n=0`. Both primary arms have complete
  native counter coverage.
- Each of the eight cases has exactly one cold and one warm request. Each
  pair has the same prompt SHA-256 and the same raw output SHA-256. The primary
  order alternates cold/warm and warm/cold as frozen.
- Exact repeat records `cache_n=1025, prompt_n=1`; the early-prefix edit records
  `cache_n=4, prompt_n=1022`. All three declared method controls pass, consistent
  with `experiment_valid=true`.
- The independent exact-reference result is four correct answers in each arm,
  eight paired ties, zero quality delta, and **quality status `fail`**. Matching
  output hashes do not make the four wrong answers correct. The small model
  does not pass the task's answer-quality requirement.
- With this receipt, `run.py:380` returns exit 1 by design because quality is
  failing. This is the expected quality-gate exit, not an HTTP failure or a
  reason to discard the otherwise method-valid observation. No fixture,
  grader, case, threshold, or answer was changed to obtain a passing result.
- All 37 prompt/output hash pairs are also identical between the failed first
  attempt and corrected second attempt. The task inputs and answers were
  preserved while the external-state confound was corrected.
- Provider billed charges and electricity cost remain null. Only local native
  server counters and client timings were measured.

The corrected freeze timestamp is `2026-11-30T03:07:10.874842+00:00`; the result
creation timestamp is `2026-11-30T03:07:56.898610+00:00`. The current harness
matches its frozen SHA-256:
`4c674b9ee73bf80fa558a02f9f57bdcda7e997a2cdead03930904d6f5d9ea35e`.
At inspection, the README, test, and pre-result protocol-review hashes also
matched the corrected freeze. This appended results review naturally changes
the review file's current digest; the frozen digest continues to bind its
pre-result version.

Inspected raw receipt SHA-256 values:

- First full attempt, retained invalid:
  `2ae4e6c91e3162fba6f219b9b1df01823db09d8d03731c2596a67241c717d1c1`.
- Four-request state-isolation check:
  `d786eacdfd1a9d91d4dac14fa52d04c3ba88b9a92ff01d87083507e08b2559ef`.
- Corrected pre-run freeze:
  `3e6b3785002000350f4bf7431ee518c66ec46c9547a743e96e90dbd359470547`.
- Corrected full result:
  `5025d25c51a38fa0d325d6a7157c4d987ddacc98c8f7ff337ad2dc5e797b2cb4`.

Verdict: publish the corrected observation together with the failed quality
gate, the retained first-attempt failure, the state-isolation correction, and
the stated denominators. Do not describe this as a quality-qualified production
optimization, a remote-provider benchmark, or an end-to-end LiteLLM result.
