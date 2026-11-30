# MEAS07 measured-results page review

Reviewer: `/root/local_inference_recon`
Reviewed: 2026-11-30 UTC
Verdict: **PASS for the disclosed local-observation publication scope.**

Reviewed source: `knowledge/deep-dive/real-local-inference.md`
Canonical UTF-8/LF source SHA-256: `e846c7902c8a6229bedf04ac31e06482d46d3b343eea7a4ec163f73aec653240`
Raw source SHA-256: `e846c7902c8a6229bedf04ac31e06482d46d3b343eea7a4ec163f73aec653240`

This digest binds the reviewed page text, not its truth or an authenticated
reviewer identity. Any further source-text change requires a corresponding
review update before adding it to the publication manifest.

## Material reviewed

Read the complete source page, `benchmarks/local-inference/README.md`, the
unchanged executed runner, all four public result exports, and `execution.json`.
Compared those exports with the retained corrected full run, rejected full run,
pilot, state-isolation check, and frozen protocol. Used the earlier independent
record-by-record recomputation in `MEAS01-protocol.md`, plus fresh static checks
of export identity, digests, hardware evidence, pilot values, and retained source
metadata. No model calls, HTTP requests, test executions, or unrelated writes
were performed for this page review.

## Findings closed

1. The initial page called the four reused tokens in the negative control
   ?header tokens.? The records establish four reused prefix tokens, not the
   decoded content of those tokens. The source page and reproduction README now
   say ?prefix tokens.?
2. The initial page called 7.84 GiB installed physical RAM. Reconnaissance used
   Windows `TotalVisibleMemorySize`, so the page now correctly calls it
   **OS-visible RAM**. The value itself has not changed.

No remaining blocking source-page finding was identified in this review.

## Numerical and methodological checks

- The primary table matches the corrected receipt: eight cold and eight warm
  requests, 8,208 input tokens per arm, cold reuse 0, warm reuse 8,129, and warm
  newly processed input 79. The 99.04% display is a correct rounding of the
  token-weighted native reuse fraction.
- First-content medians 837.34/63.61 ms, complete-response medians
  891.16/122.46 ms, and native prompt-processing medians 807.82/41.68 ms are
  correctly rounded. The stated reductions, 92.40% and 86.26%, use ratios of
  condition medians and are explicitly limited to conditional primary requests.
- The page distinguishes 37 requests in the corrected full run from its 16
  primary requests. Its 87 retained requests equal pilot 9 + rejected run 37 +
  isolation check 4 + corrected run 37. Warmup, priming, and controls are not
  silently counted as primary latency samples or hidden as nonexistent work.
- All 37 corrected records succeeded without truncation or warnings; all 18
  primers and eight cold requests have zero reuse. Exact repeat has 1,025
  cached tokens and the early-prefix edit has four. All eight paired prompt
  and output hashes match. These statements match the raw and public records.
- The pilot's 906.08 ms cold versus 1,437.18 ms warm figures match its actual
  primary records, and the slower warm observation is retained.
- The RAM-snapshot confound and sole `--cache-ram 64` to `0` correction are
  disclosed. The unchanged model, fixture, grader, runner, and remaining flags
  match the two freezes. The separate isolation check records four reused
  tokens on both changed-prefix repetitions. No benchmark tuning is described
  as a generally beneficial production setting.

## Quality and scope checks

The page leads with the failed exact-reference quality gate, repeats the **4/8
correct in each arm** result in its table, explains that matching wrong answers
remain wrong, and identifies exit 1 as the intended quality-gate result. It does
not reinterpret zero observed paired score difference or matching output hashes
as adequate quality, production equivalence, or approval to adopt the change.

It explicitly says this native local experiment does not execute or rank
OpenCode, Cline, Continue, other reviewed IDEs, LiteLLM routing, or remote
providers. It preserves null provider charges and electricity cost, reports
zero hosted-provider inference calls, and leaves remote TTLs, eligibility,
invoices, production workload effects, and wider quality unmeasured. Its
credential statement is limited to the checked dedicated benchmark environment;
it does not claim the user has no account or credentials anywhere.

## Hardware, exports, sources, and reproduction

- The raw Windows GPU-memory snapshot has a 452,718,592-byte dedicated-use row
  associated with the owned server PID, equal to 431.74609375 MiB. It was
  captured after the corrected result. Thus the page's **431.75 MiB snapshot**
  is accurate; it does not present this as a peak, continuous trace, or energy
  measurement. The retained native device listing maps `Vulkan0` to the GTX
  1650. The page does not substitute the empty supplementary native-device
  evidence array for this actual Windows-counter observation.
- All four public exports preserve every nonfixture field of their raw
  counterparts exactly, apart from added `public_export` provenance. Their
  request records, summaries, controls, and quality outcomes are unchanged.
  All four public-file digests match `execution.json`; their raw digests match
  the retained captures. The page accurately discloses the omitted synthetic
  catalogue and separately labelled raw/public digests.
- The runner's SHA-256 remains
  `4c674b9ee73bf80fa558a02f9f57bdcda7e997a2cdead03930904d6f5d9ea35e`.
  `build_fixture()` reconstructs the public fixture; fake transport tests are
  explicitly excluded as model-measurement evidence.
- The reproduction command matches the corrected frozen server options,
  device, model filename, single slot, context, batch settings, and local
  endpoint. The second-terminal command uses the actual runner, eight cases,
  and a separate reproduction output file. A different machine may require
  another device; the page scopes its command to the measured Windows setup.
- The primary-source URLs identify the frozen llama.cpp source commit,
  matching server contract, official b12774 release, and frozen official Qwen
  model revision. The publisher archive digest in retained release metadata
  matches the execution record. Source retrieval is dated November 30, 2026.
  Repository artifact links name existing files. This reviewer did not make
  network calls or assert that not-yet-published links were already served;
  deployed availability remains part of the lead's publication gate.

The page is ready to publish under the source digest above. This verdict
approves the accuracy and boundaries of the report; it does **not** approve the
failed-quality optimization for production use.
