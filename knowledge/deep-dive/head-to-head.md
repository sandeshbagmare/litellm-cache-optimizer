# DD17: reproducible mock head-to-head and economics

Status: completed offline experiment; provider performance unmeasured. Inspected and executed **2026-11-30**. No paid provider calls, provider credentials, account inspection, dependency installation, product-code changes, or upstream agent benchmarks are part of this experiment.

## What this comparison answers

This is a head-to-head of **declared cache strategies inside a synthetic model**, not a ranking of Cline, Codex, OpenCode, Aider, or providers. It tests whether the accounting and quality gates respond correctly when cache enablement, placement of changing material, and cache partitions change independently. Confidence is high for the locally reproduced deterministic counts; external validity for provider behavior, prices, tokenization, or answer quality is unestablished.

The existing reference benchmark remains useful but answers a narrower question. `src/cacheopt/benchmark.py:run_benchmark` pairs twenty deterministic order tasks, forces caching off in the baseline, and enables it in the optimized arm. Its `_usage` receives a digest of only roles/instructions/tools and does not inspect `segment_order`. Therefore the reference alone cannot attribute its gain to prefix reordering, routing, TTL, or an actual cache-control parameter. Its interpreter does not call an LLM. The separately opted-in live probe is not invoked here.

The DD17 reproduction below leaves those implementations intact, reuses their public fixture/interpreter/quality APIs, and adds an explicitly synthetic prefix/partition model only in this document. `src/cacheopt/prefix.py:analyze_requests` independently checks the declared adjacent-segment prefix. The JSON evidence contains counts and digests rather than request contents.

## Frozen protocol and controls

Every arm evaluates the same twenty scheduled tasks, IDs 0–19, in order, with the same initial empty task state, roles, complete ordered instructions, complete ordered tool schemas, task inputs, and independently expected fixture outcomes. Each candidate is paired with a fresh ordinary-only fixture evaluation for that task. Cache state is new for every arm; no arm can warm another. No output/response cache is present: every candidate executes the interpreter even on a simulated prefix hit.

| Factor | Levels | Exact meaning in this mock |
|---|---|---|
| Cache policy | `off`, `on` | Off performs no reads or writes. On admits a fixed first 8,192-unit prefix and immediately makes a successful cold write available. This models enablement, not a provider's marker/TTL/admission API. |
| Prefix order | `dynamic_first`, `stable_first` | The supplied `segment_order` determines the order of the declared segment projection. Changing task data either precedes or follows the stable roles/instructions/tools material. No actual role priority, tool order, or instruction text is changed. |
| Routing | `one_partition`, `two_partitions` | Route index is 0, or `case_id % 2`. Each partition owns an independent key set. Both use the same interpreter, rates, and task semantics; this is partition fragmentation, not a LiteLLM Router/deployment test. |

The 10,240 input units per request are **declared mock units**: roles 128, instructions 4,096, tools 3,968, task 2,048. The first three sum to 8,192. The units are not obtained by tokenizing the text. A cache key hashes the names, retained unit spans, and complete values of segments intersecting the first 8,192 declared units. Partial segments are opaque identity spans, not tokenized substrings. This simplification suffices for this corpus because stable values do not change and the first dynamic segment changes on every task; it does not model reuse within a segment.

Consequently, stable-first has one cache key per used partition; dynamic-first has twenty distinct cache keys. Each enabled cold event writes 8,192 units, each enabled warm event reads 8,192, and the remaining 2,048 are ordinary input. A disabled event bills all 10,240 as ordinary input. No expiration, eviction, capacity limit, concurrent write race, write delay, prefix growth, retry, failed attempt, fallback, tool-round history, or provider minimum/granularity is simulated. Route membership is declared, never discovered from a provider.

Quality is an independent hard gate: all ordered fixture invariants and expected output/tool arguments must pass. The existing three degraded controls remove an instruction, remove a required tool, or reorder tools; each must be rejected even while receiving favorable simulated cache counters. In particular, reordered tools can preserve the interpreter's output but still fail the ordered-schema check. The evaluator deliberately does not treat the abstract `segment_order` list as an application semantic invariant; successful equality here cannot establish that rearranging real prompts is safe.

The script installs a Python audit hook that rejects socket operations, imports no optional provider package, and calls neither the live probe nor a network tool. Its only explicit result-file write is the named JSON artifact; ordinary Python import bytecode caching can also occur. This is a guard on this reproduction's Python process, not an operating-system sandbox or a general guarantee about arbitrary subprocesses.

## Reproduce from the repository root

The fenced block is the complete additional harness; no new installed command or product module is required. PowerShell invocation using the existing local virtual environment:

```powershell
@'
from pathlib import Path
note = Path("knowledge/deep-dive/head-to-head.md").read_text(encoding="utf-8")
code = note.split("<!-- DD17-REPRODUCTION -->\n```python\n", 1)[1].split("\n```", 1)[0]
exec(compile(code, "DD17-documentation-harness", "exec"))
'@ | .\.venv\Scripts\python.exe -S -
```

<!-- DD17-REPRODUCTION -->
```python
import hashlib
import itertools
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path.cwd()
assert (ROOT / "src/cacheopt/benchmark.py").is_file(), "Run from the repository root."

def deny_network(event, arguments):
    if event.startswith("socket."):
        raise RuntimeError("DD17 reproduction forbids Python socket operations.")

sys.addaudithook(deny_network)
sys.path.insert(0, str(ROOT / "src"))
from cacheopt.benchmark import (
    evaluate_mock_quality, mock_completion, mock_request, run_benchmark,
)
from cacheopt.prefix import analyze_requests

N, P, D = 20, 8192, 2048
UNITS = {"roles": 128, "instructions": 4096, "tools": 3968, "task": D}
LABELS = {"roles": "system", "instructions": "instructions",
          "tools": "tools", "task": "current_turn"}
RATES = {"ordinary": Decimal("1"), "read": Decimal("0.1"), "write": Decimal("1.25")}
checks = []

def check(condition, label):
    if not condition:
        raise AssertionError(label)
    checks.append(label)

def encoded(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")

def fingerprint(request):
    remaining, spans = P, []
    for name in request["segment_order"]:
        taken = min(UNITS[name], remaining)
        if taken:
            spans.append([name, taken, request[name]])
        remaining -= taken
        if remaining == 0:
            break
    check(remaining == 0, "fixed mock prefix fully represented")
    return hashlib.sha256(encoded(spans)).hexdigest()

reference = run_benchmark()
golden = json.loads((ROOT / "fixtures/benchmark/protocol.json").read_text(encoding="utf-8"))
for condition in ("baseline", "optimized"):
    for bucket, expected in golden[f"expected_{condition}"].items():
        check(reference["cache"][condition][bucket] == expected, "reference golden bucket")
    check(reference["cost"][f"{condition}_input_usd"] ==
          golden[f"expected_{condition}_input_usd"], "reference golden input cost")
check(reference["counts"]["real_provider_calls"] == 0, "reference made no provider calls")
check(all(not row["accepted"] for row in reference["negative_controls"]),
      "all degraded controls rejected")

arms = []
for enabled, stable_first, partitions in itertools.product((False, True), (False, True), (1, 2)):
    stores = [set() for _ in range(partitions)]
    totals = {name: 0 for name in ("input_total", "ordinary_input", "cache_read", "cache_write")}
    records, captures = [], []
    baseline_passed = candidate_passed = read_events = write_events = 0
    for case_id in range(N):
        baseline = mock_request(case_id, optimized=False)
        candidate = mock_request(case_id, optimized=stable_first)
        baseline_ok = evaluate_mock_quality(baseline, mock_completion(baseline))["passed"]
        candidate_ok = evaluate_mock_quality(candidate, mock_completion(candidate))["passed"]
        baseline_passed += baseline_ok
        candidate_passed += candidate_ok
        route = case_id % partitions
        key = fingerprint(candidate)
        hit = enabled and key in stores[route]
        read, write = (P if hit else 0), (P if enabled and not hit else 0)
        if enabled:
            stores[route].add(key)
        ordinary = P + D - read - write
        usage = {"input_total": P + D, "ordinary_input": ordinary,
                 "cache_read": read, "cache_write": write}
        check(sum(usage[name] for name in ("ordinary_input", "cache_read", "cache_write"))
              == usage["input_total"], "disjoint buckets conserve input units")
        for name in totals:
            totals[name] += usage[name]
        read_events += hit
        write_events += write > 0
        records.append({"case_id": case_id, "pair_id": f"fixture-{case_id:02d}-state-0",
                        "partition": route, "mock_prefix_sha256": key, "usage": usage,
                        "baseline_quality_passed": baseline_ok,
                        "candidate_quality_passed": candidate_ok})
        captures.append({"segments": [
            {"name": LABELS[name], "path": "/" + LABELS[name],
             "value": candidate[name], "token_count": UNITS[name]}
            for name in candidate["segment_order"]]})
    prefix_report = analyze_requests(captures)
    shares = [row["cacheable_token_share"] for row in prefix_report["comparisons"]]
    check(set(shares) == ({0.8} if stable_first else {0.0}), "declared prefix shares")
    check(baseline_passed == candidate_passed == N, "all paired fixture outcomes pass")
    expected_writes = (partitions if stable_first else N) if enabled else 0
    expected_reads = N - expected_writes if enabled else 0
    check((write_events, read_events) == (expected_writes, expected_reads),
          "factorial schedule has exact cold and warm event counts")
    cost = sum(Decimal(totals[bucket]) * RATES[rate] for bucket, rate in (
        ("ordinary_input", "ordinary"), ("cache_read", "read"), ("cache_write", "write")
    )) / Decimal(1_000_000)
    baseline_cost = Decimal(N * (P + D)) * RATES["ordinary"] / Decimal(1_000_000)
    arms.append({"cache_policy": "on" if enabled else "off",
                 "prefix_order": "stable_first" if stable_first else "dynamic_first",
                 "partitions": partitions, "requests": N, "usage": totals,
                 "read_events": read_events, "write_events": write_events,
                 "read_share_of_declared_prefix_units": totals["cache_read"] / (N * P),
                 "read_share_of_total_input_units": totals["cache_read"] / totals["input_total"],
                 "adjacent_declared_stable_share": shares[0],
                 "quality": {"pairs": N, "baseline_passed": baseline_passed,
                             "candidate_passed": candidate_passed},
                 "illustrative_input_usd": str(cost),
                 "illustrative_input_reduction": str(1 - cost / baseline_cost),
                 "records": records})

expected_costs = ["0.2048"] * 4 + ["0.24576", "0.24576", "0.0667648", "0.0761856"]
check([Decimal(arm["illustrative_input_usd"]) for arm in arms] ==
      list(map(Decimal, expected_costs)), "all eight expected Decimal costs")
check(len(arms) == 8 and sum(arm["quality"]["pairs"] for arm in arms) == 160,
      "eight arms and 160 complete factorial pairs")
payload = {"schema_version": 1, "origin": "simulation", "experiment": "DD17-v1",
           "assumptions": {"requests_per_arm": N, "prefix_units": P, "dynamic_units": D,
                           "segment_units": UNITS, "rates_per_million_mock_units":
                           {name: str(rate) for name, rate in RATES.items()},
                           "cache_capacity": "unbounded", "expiry": "none",
                           "write_readiness": "immediate", "retries": 0},
           "counts": {"factorial_arms": 8, "factorial_pairs": 160,
                      "factorial_paired_interpreter_evaluations": 320,
                      "reference_pairs": 20, "degraded_controls": 3,
                      "real_provider_calls": 0, "real_response_fixtures": 0},
           "arms": arms, "negative_controls": reference["negative_controls"],
           "unavailable": {"provider_input_cost_usd": None, "output_cost_usd": None,
                           "provider_latency_ms": None, "production_answer_quality": None}}
source_files = ("src/cacheopt/benchmark.py", "src/cacheopt/prefix.py",
                "fixtures/benchmark/protocol.json", "fixtures/benchmark/negative_controls.json")
result = {"created_at": datetime.now(timezone.utc).isoformat(),
          "python_version": platform.python_version(),
          "checkout_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                            check=True, capture_output=True, text=True).stdout.strip(),
          "source_sha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                            for name in source_files},
          "deterministic_payload_sha256": hashlib.sha256(encoded(payload)).hexdigest(),
          "assertions_passed": len(checks), "payload": payload}
output = ROOT / "artifacts/deep-dive/dd17-head-to-head.json"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
print(json.dumps({name: result[name] for name in
                  ("python_version", "deterministic_payload_sha256", "assertions_passed")}))
print(output.relative_to(ROOT).as_posix())
```

Run the existing independent fixture checks without the live/installed-LiteLLM cases:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_benchmark.py tests/test_prefix.py tests/test_routing.py -m "not live and not litellm"
```

The optional `litellm` marker exercises installed-package wiring against a loopback fake upstream. It is excluded here to keep the comparison standard-library-only and is not evidence of provider cache behavior. The `live` case is excluded explicitly. The eight-arm harness is a document reproduction with assertions, not a new pytest module or installed public API.

## Executed results

Every row is twenty requests and 204,800 total mock input units. Writes/reads are event counts as well as disjoint unit buckets. Zero reads under policy off are assigned by that policy, not inferred from omitted usage. All 160 factorial pairs passed their fixture invariants; every candidate still executed its current task.

| Cache | Order | Partitions | Write / read events | Write units | Read units | Ordinary units | Read / declared prefix units | Read / all input | Illustrative input USD | Reduction vs off |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| off | dynamic first | 1 | 0 / 0 | 0 | 0 | 204,800 | 0% | 0% | 0.2048 | 0% |
| off | dynamic first | 2 | 0 / 0 | 0 | 0 | 204,800 | 0% | 0% | 0.2048 | 0% |
| off | stable first | 1 | 0 / 0 | 0 | 0 | 204,800 | 0% | 0% | 0.2048 | 0% |
| off | stable first | 2 | 0 / 0 | 0 | 0 | 204,800 | 0% | 0% | 0.2048 | 0% |
| on | dynamic first | 1 | 20 / 0 | 163,840 | 0 | 40,960 | 0% | 0% | 0.24576 | -20% |
| on | dynamic first | 2 | 20 / 0 | 163,840 | 0 | 40,960 | 0% | 0% | 0.24576 | -20% |
| on | stable first | 1 | 1 / 19 | 8,192 | 155,648 | 40,960 | 95% | 76% | 0.0667648 | 67.4% |
| on | stable first | 2 | 2 / 18 | 16,384 | 147,456 | 40,960 | 90% | 72% | 0.0761856 | 62.8% |

The adjacent declared stable share is 80% for all nineteen stable-first transitions and 0% for all nineteen dynamic-first transitions, regardless of cache enablement or route schedule. That is a prefix-analysis result, not a provider cache-hit rate. In enabled stable-first arms, warm-only read share of the fixed prefix is 100%; the table includes every cold write. Dynamic-first never has a repeated admitted prefix, so its warm-only ratio is unavailable rather than a claim of 100% after removing all requests.

This model has three deliberately visible consequences: enablement alone can increase illustrative cost by 20%; a stable prefix has no cache effect when policy is off; and splitting identical stable content across two private partitions adds one write and loses one read. That final change adds 0.0094208 illustrative USD, reducing savings by 4.6 percentage points. It is not evidence that real routing necessarily fragments a provider cache or that session affinity guarantees reuse.

The reference's independent degraded controls all retain its 95% simulated prefix-read share, but **0/3 are accepted**. Removing the instruction or required tool also changes the deterministic outcome; reversing tools leaves the fixture outcome unchanged but fails ordered request-schema equality. Cache metrics and output-only equality cannot override that failure.

### Run evidence

- JSON output: the reproduction writes `artifacts/deep-dive/dd17-head-to-head.json`; the byte-identical [published evidence](../../benchmarks/deep-dive/results.json) is retained in the tracked benchmark tree. The deterministic payload excludes time, Python version, checkout identity and source hashes so it can be compared across repeat runs.
- Executed twice with Python 3.14.8; **358 assertions passed on each run** and both produced deterministic payload SHA-256 `b18a7933277eb0ba90fbaf096c0b5aa719eb9bde158517094d0862c2c872e31b`. The second execution was at `2026-11-29T20:38:45.763748+00:00` (2026-11-30 in the local Asia/Calcutta timezone). The JSON was read back, its payload digest recomputed, and every recorded source hash matched the current file bytes.
- The source-file hashes pin `benchmark.py`, `prefix.py` and both protocol/control fixture files; the recorded checkout `fd00a1d0500556b4c7492574ac27f737997f2d76` alone is insufficient while the parent task's working tree contains ongoing changes.
- Existing focused offline tests: 88 passed, 2 deselected, on Python 3.14.8; exit 0. One pytest-cache permission warning occurred while writing `.pytest_cache/v/cache/nodeids`. No test failure was suppressed.
- No provider latency, first-token timing, throughput, production quality score, invoice, real cache read/write, real response capture, or measured provider savings exists for this run. Those fields remain null. Local interpreter timing from the reference is not reported as inference latency.

## Economics: assumptions and break-even

All currency amounts above are illustrative **input-only arithmetic**, not a price snapshot. The fixture rates are ordinary `u = 1`, read `r = 0.1`, write `w = 1.25` USD per million mock units. Outputs, reasoning output, tools, storage, service tiers, residency, long-context pricing, failed/retried attempts and explicit warming traffic are not priced; their absence from the fixture is not evidence of a real zero charge. No output-cost assumption is needed to compute the displayed input line item; comparing total bills would require those missing components.

For `N` requests, fixed prefix `P`, suffix `D`, and `K` cold admission events, the declared enabled policy has:

```text
ordinary = N D
write    = K P
read     = (N - K) P
off input cost = N(P + D) u / 1,000,000
on input cost  = [N D u + K P w + (N - K) P r] / 1,000,000
input saving   = P [N(u - r) - K(w - r)] / 1,000,000
```

With the same positive suffix cost in both arms and `u > r`, enabled caching is strictly cheaper only when `N/K > (w-r)/(u-r)`, approximately **1.2778 requests per cold admission** under these rates. An evenly reused cache key therefore needs at least two uses. Equivalently, the warm-read event fraction must exceed `(w-u)/(w-r)`, approximately **21.74%**. These are algebraic break-even conditions for this mock tariff, not operating advice or universal provider thresholds. Exact equality is break-even, not a saving.

The two-route stable-first condition has `K=2`, not one. Dynamic-first has `K=N`: each unique prefix pays a write premium without earning a read discount. Expiration, eviction or a write-readiness race could increase the number of cold events in a future model, but none was measured here. Additional storage, warming and retry costs would need their own explicit terms before a real break-even conclusion.

## Next experiments and acceptance boundaries

The existing fixtures provide a regression starting point, not enough evidence to rank real agents. A future request-boundary extension should pin each upstream agent/version and serializer, use a task-appropriate synthetic corpus, and separately test stable/volatile metadata placement, tool-list changes, JSON serialization, multi-turn tool results, history growth/compaction and a wrapper stripping a marker. First demonstrate that the candidate preserves roles, instructions, permissions and intended task outcomes; do not move user text into privileged messages for cache stability. Keep the resulting wire-byte/prefix/marker assertions distinct from provider performance claims.

TTL, concurrency and routing studies need additional declared dimensions rather than deductions from this table: a fake monotonic clock around expiry, capacity/eviction state, delayed write visibility, concurrent cold submissions, retries/fallback attempt records, and affinity versus shared/private storage. Reproduce the same base schedule and report every cold event, failure and unknown. These are proposed extensions; they were not executed by DD17.

A paid-provider head-to-head would be a separate authorized experiment. It would require pinned model/deployment/endpoint and SDK/LiteLLM versions, a current verified price/capability snapshot, observed native usage with provenance and completeness, response caching disabled or separately tagged, isolated or otherwise documented cold/warm conditions, paired application-specific quality trials, and a bounded explicit call/spend policy. Randomized paired blocks, repetitions across independent sessions and uncertainty belong to that stochastic experiment; this exact deterministic arithmetic has no meaningful provider confidence interval or latency p95. The reference live probe by itself is neither such a quality evaluation nor an enforced dollar cap.

## Evidence and provenance register

All evidence here is **local primary repository evidence inspected 2026-11-30**, or explicitly declared experiment policy/arithmetic. No new external factual claim, provider documentation claim, price, or hosted-service guarantee is introduced; therefore no external refresh is implied.

| Evidence | Support | Confidence and limit |
|---|---|---|
| `src/cacheopt/benchmark.py`, `examples/benchmark_mock_llm.py` | Fixed reference accounting; interpreter; ordered invariant and outcome checks; separate opt-in live path. | High for inspected local implementation; it is not a provider emulator. Source hash in artifact. |
| `fixtures/benchmark/protocol.json`, `negative_controls.json`, `provider_response.schema.json`, fixture README | Golden counts/rates; three negative controls; schema-only future capture envelope. | High for fixture contract; genuine provider capture count remains zero. |
| `tests/test_benchmark.py` | Bucket conservation, exact Decimal results, repeatability, no optional-provider import on offline path, paid-path guard cases. | Fresh focused run above; synthetic and guard tests do not validate live behavior. |
| `src/cacheopt/prefix.py`, `tests/test_prefix.py` | Adjacent caller-declared projection and unit-share analysis; raw values excluded from report. | High for checked local behavior; not wire bytes/tokenizer/cache eligibility. |
| `src/cacheopt/routing.py`, `tests/test_routing.py` | Source/config inventory is distinguished from observation; synthetic provenance cannot become live route evidence. | Fresh focused tests; DD17 does not exercise a real router or final provider transport. |
| This harness and `artifacts/deep-dive/dd17-head-to-head.json` | Eight independent mock conditions; per-task disjoint buckets/partitions/quality; deterministic digest and assertions. | High for reproduced model and arithmetic only. No product-code/test change. |
| `knowledge/notes/R08-measurement.md`, `R19-regression.md`, `R20-quality.md`; `benchmarks/public-repos/REPORT.md` | Existing measurement/quality policy and offline request-boundary precedent. | Context only; prior research claims are not fresh external verification or new DD17 provider results. |
