# Actual local inference measurement

`run.py` sends genuine inference requests to a separately running, single-slot
llama.cpp server. It contains no model emulator. Its unit and loopback HTTP tests
use explicit fake responses and are not measurement evidence.

The pinned backend contract is the official
[llama.cpp b12774 server README](https://github.com/ggml-org/llama.cpp/blob/171527522610996f5f0acf12334e185156ca8f44/tools/server/README.md),
retrieved November 30, 2026. The execution receipt must additionally identify the
exact backend binary, source commit, model revision, model-file hash, hardware,
and server launch options used. Downloaded binaries, model files and private
machine logs belong in ignored artifacts, not this directory.

From a checkout with the project package installed, or with `PYTHONPATH=src`:

```sh
python benchmarks/local-inference/run.py \
  --endpoint http://127.0.0.1:8123 \
  --case-count 8 \
  --timeout 120 \
  --output artifacts/real-inference/final.json
```

Use a literal loopback IP, an explicit port, HTTP, and no URL credentials.
Environment HTTP proxies and HTTP redirects are disabled. The harness neither
looks up credentials nor calls remote inference. Start a fresh dedicated server
with `--parallel 1 --ctx-size 2048 --cache-ram 0`. Disabling the separate RAM
prompt cache keeps prior pilot variants from being restored; ordinary slot KV
prefix reuse remains enabled. An uncached primer clears the active computation
state but does not erase RAM snapshots. The retained first attempt exposed this
through its failed changed-prefix control. Two subsequent changed-prefix checks
with RAM caching disabled each reused only four prefix tokens.
The frozen request uses `id_slot=0`, `temperature=0`, `seed=4242`, and
`n_predict=16`. Rendering through `/apply-template` uses the loaded model's own
template and is outside inference timing.

## Fixed protocol

The fixture has 64 public synthetic catalogue rows and eight distinct lookup
questions. Expected answers are independent arithmetic values defined in the
fixture; the primer question is not one of the eight evaluated questions.

1. Run an initial uncached primer as warmup.
2. For every lookup, run both cold and warm conditions. Alternate the order
   between cold/warm and warm/cold for successive lookups.
3. Immediately before **each** condition, execute the same primer task with
   `cache_prompt=false` in slot zero. These independent primers establish the
   comparison state and are recorded separately.
4. Execute the lookup with `cache_prompt=false` for cold, and `true` for warm.
   The full lookup prompt is identical between its paired conditions.
5. After all pairs, prime and repeat the exact primer as a positive control.
   Independently prime again, then change `Run A.` to `Run B.` at the start of
   the system instruction as the early-prefix-change negative control.

A full eight-case run makes **37 inference requests**: one warmup, 18 primers,
16 primary measured requests, and two controls. The primary latency/token
summary includes only the 16 measured requests. Primers, warmup and controls
remain in the receipt so their work is not hidden. Running with fewer than eight
cases is a labelled pilot, not the final eight-case experiment.

## What the receipt means

Each completion records monotonic client wall time through the final native
`stop=true` event. First-content time starts at the same clock and ends when the
first nonempty native `content` string arrives; comments, progress events and
empty/role-only events do not count. It is first visible content, not a claim
about an unobservable internal model-token emission time.

The native `timings` fields are kept separate: `cache_n`, `prompt_n`,
`prompt_ms`, `predicted_n`, and `predicted_ms`. Missing or malformed fields stay
null. When both input counters are available, the local input denominator is
`cache_n + prompt_n`; the reported reuse fraction sums these counters across
all primary requests in a condition. These are local server KV-prefix counters,
not provider-native billing tokens or remote cache eligibility evidence.

The receipt reports cold and warm medians and their ratio-derived reductions.
It makes no population significance claim. It flags missing counters,
truncation, failed requests, nonzero cold reuse, and failed positive/negative
controls through `experiment_valid`.

Actual answer text stays in memory. Exports retain SHA-256 output hashes and
exact-reference correctness after stripping surrounding whitespace. The
existing `cacheopt.regression.evaluate_quality` evaluates all planned pairs;
missing pairs remain inconclusive, and an incorrect candidate fails even when
the baseline is also wrong. Request success, experimental validity and answer
correctness are separate results. The CLI exits nonzero for an invalid
experiment or failing/inconclusive paired quality.

The backend documentation warns that enabling prompt reuse can change numerical
results because different processing batch sizes need not have bit-identical
logits. The paired answer check is therefore required even with a fixed seed and
greedy sampling. A successful synthetic lookup run establishes only that narrow
quality result, not production equivalence or arbitrary task quality.

Provider charges, electricity use, cache TTLs, remote provider minimum lengths,
and production workload improvements remain unmeasured by this harness. No
provider prices or simulated monetary savings are substituted for those gaps.
