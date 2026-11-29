# LiteLLM Cache Optimizer

Audit prompt construction, review narrow code changes, observe cache usage, and
check exact declared prefixes and paired output quality. The Python core has no
runtime dependencies; the LiteLLM callback and live probe are optional.

Start with the [local documentation](docs/index.html),
[architecture](DESIGN.md), and [source registry](knowledge/claims.json).
Public documentation:
<https://sandeshbagmare.github.io/litellm-cache-optimizer/>.

[All 28 techniques, implementation status and the latest verification report](https://sandeshbagmare.github.io/litellm-cache-optimizer/research/V01-user-verification-2026-11-29.html).

## Install and run

Python 3.11 or later is required. From this repository:

```sh
python -m pip install .
cacheopt --help
python -m cacheopt --help
```

Install the optional adapter only when using LiteLLM:

```sh
python -m pip install ".[litellm]"
```

The repository includes an in-tree PEP 517 build backend. No separate build
backend package is needed for `pip install .`.

## Use the agent plugin

From the cloned repository root, register the local Claude Code catalog:

```sh
claude plugin marketplace add .
claude plugin install litellm-cache-optimizer@litellm-cache-optimizer-local
```

For a transient Copilot CLI session:

```sh
copilot --plugin-dir ./plugin
```

See [installation and host limits](docs/installation.md). Native validation and
skill discovery passed; full host model execution remains unverified.

## Run the local mock benchmark

```sh
cacheopt benchmark --output benchmark.json
```

This makes **zero provider calls**. Its 20 synthetic requests declare 8,192
stable and 2,048 dynamic mock token units per request. One cold request and 19
warm requests produce 95% eligible-prefix reuse and 76% total-input reuse by
construction. The fixture checks deterministic instruction and tool invariants,
including negative controls. Its token counts, rates, and cost arithmetic are
fixture assumptions, not provider tokenization, prices, savings, or model quality.
Provider latency and application quality remain unverified.

See the [fixture protocol](fixtures/benchmark/protocol.json) and
[benchmark implementation](src/cacheopt/benchmark.py) for the exact calculation.

## Audit, review, then apply

Keep generated review artifacts outside the target repository:

```sh
cacheopt audit ../my-app --output ../audit.json
cacheopt optimize ../my-app --output-dir ../cacheopt-review
```

`audit` reads supported source files without importing or executing target code.
With no `--output`, it prints JSON. `optimize` is also a read-only analysis of the
target: it writes `audit.json`, `verification.json`, `review.html`, and
`decisions.json` to its output directory. Its default directory is outside the
target. It does not apply findings.
Use a new output directory; an existing directory is refused to protect prior reviews.

1. Open `review.html` locally. Inspect the rationale, limitations, and source
   evidence for each finding.
2. Select Accept, Reject, or Question and export decisions JSON. A Question
   needs text; leave uncertain findings unaccepted.
3. Review the applicable source claims in `verification.json`. Record actual
   retrieval and semantic assessment; a fetched page alone is not confirmation.
4. Run apply with the exact audit and decisions you reviewed:

```sh
cacheopt review ../cacheopt-review/audit.json --verification ../cacheopt-review/verification.json --output ../cacheopt-review/review.html
cacheopt apply ../my-app --audit ../cacheopt-review/audit.json --decisions ../cacheopt-review/decisions.json --verification ../cacheopt-review/verification.json --output ../cacheopt-review/results.json --html ../cacheopt-review/results.html
```

Only explicitly accepted, currently supported operations are eligible. The
initial automatic operation adds `sort_keys=True` to a statically resolved
`json.dumps` call. Prompt reordering and provider configuration changes remain
advisory. Apply rechecks current source and AST evidence, rejects stale or
ambiguous edits, and blocks findings invalidated by changed source claims.
Unverified claims and unavailable cache/quality measurements remain visible.

An accepted edit adds a structural guard using an existing pytest or unittest
convention. Without a recognized convention, automatic modification is blocked.
The tool does not install a target test framework, add CI, or invent coverage.
Run the target application's own tests and paired quality/cache checks before
using a change. A structural guard proves neither cache benefit nor answer quality.

Apply returns a journal path under the target's `.cacheopt/journals/` directory.
Use that path to reverse an operation:

```sh
cacheopt rollback ../my-app ../my-app/.cacheopt/journals/JOURNAL_ID.json
```

Rollback refuses to overwrite subsequent source changes. Journals retain paths
and hashes, not raw source backups. Replacement is atomic per file, not across a
whole repository; this is a tool for a trusted local workspace.

## Check provider and routing evidence

```sh
cacheopt capabilities
cacheopt capabilities openai --model YOUR_MODEL --endpoint chat
cacheopt detect ../my-app
cacheopt guide openai --mode callback
cacheopt guide anthropic --mode proxy
```

Capabilities are scoped documentary evidence from the bundled registry.
Unknown models and endpoints stay unknown. Detection inventories explicit
configuration and available integration metadata; it cannot prove a custom
wrapper's final request. Check the resolved provider, model/deployment, endpoint,
native cache counters, and installed adapter behavior at the actual boundary.

Source-check artifacts can also be managed separately:

```sh
cacheopt verify template ../audit.json --output ../verification.json
cacheopt verify check ../audit.json ../verification.json --output ../verification-check.json
```

These commands create or validate local assessment records. They do not fetch
pages or independently authenticate the assessor. The report counts every
applicable claim, including unattempted checks, as confirmed, changed, or
unverified. The registry records source URLs, dates, scope, confidence, and
limitations; current source assessments belong to each run.

## Observe and inspect local usage

Generate a workspace-specific HMAC key once and keep the file private:

```sh
cacheopt keygen ../cacheopt.key
```

`keygen` creates a new file exclusively with 32 random bytes and never prints
the key. It refuses to replace an existing file. Commands that fingerprint
content require `--key-file` or `CACHEOPT_FINGERPRINT_KEY` with at least 16 bytes;
there is no shared default. Use the same key and public scope for observation
and prefix checks you want to compare. Keyed fingerprints still reveal equality
and do not encrypt SQLite files or establish filesystem confidentiality.

To inspect a response's usage separately:

```sh
cacheopt normalize response.json --provider openai --output usage.json
```

Native, normalized, unknown, and malformed counters remain distinguishable.
Missing cache usage is unavailable, not zero. Batch response-file records can be
normalized; a batch creation response does not prove line-level cache usage.

For an imported observation, supply an event object or event list in JSON. An
event's `usage` field holds normalized usage. For example, the following is a
**manually supplied synthetic event**, not a captured provider response:

```json
{
  "provider": "mock",
  "status": "success",
  "capture_surface": "import",
  "observation_level": "attempt",
  "usage": {
    "input_tokens": 1000,
    "ordinary_input_tokens": 200,
    "cache_read_tokens": 800,
    "cache_write_tokens": 0,
    "output_tokens": 50,
    "total_tokens": 1050
  }
}
```

```sh
cacheopt observe event.json --database ../observations.sqlite --key-file ../cacheopt.key
cacheopt dashboard ../observations.sqlite --output ../dashboard.html
cacheopt metrics ../observations.sqlite --output ../metrics.prom
```

Use `--prefix-file prefix.bin --scope local` with `observe` only when you have
captured an explicit, meaningful prefix boundary. The observer does not infer
prefixes from messages. It persists allowlisted counters and keyed identifiers;
it excludes prompt/output content. Its queue is bounded, with drops and write
errors exposed. No-log requests and special batch callback paths are excluded.

Dashboard and metrics commands accept observation JSON as well as the observer's
SQLite database, opening SQLite read-only. They report denominator coverage and
weighted ratios. Unknown provider prices remain unavailable; grouped alerts do
not establish a causal TTL diagnosis. For runtime callback setup, follow the
generated `guide` for your existing LiteLLM runtime and close the observer during
shutdown.

## Use the local development gateway

The gateway relays to an **already configured local LiteLLM proxy**. It is a
loopback development utility. Set `CACHEOPT_PROXY_TOKEN` for client-to-gateway
authentication and a distinct `CACHEOPT_UPSTREAM_TOKEN` for gateway-to-proxy
authentication through your local secret mechanism, then run:

```sh
cacheopt gateway --upstream http://127.0.0.1:4000 --database ../observations.sqlite --key-file ../cacheopt.key
```

The default bind is `127.0.0.1:8765`; both bind and upstream require loopback IP
literals. Route allowlisting, bounded side parsing, and separate tokens limit
the supported surface. Provider credentials and native endpoint translation
belong in the upstream proxy. Review the [gateway implementation](src/cacheopt/gateway.py)
before use; it is not a public production server. Stop it with Ctrl+C so its
server and observer can close.

## Keep prefix, cache, and quality gates separate

Create a candidate from the exact bytes at your declared boundary, review it,
and approve it to a separate baseline path:

```sh
cacheopt snapshot create prefix.bin --key-file ../cacheopt.key --scope local --output candidate.json
cacheopt snapshot approve candidate.json --output baseline.json --reason "Reviewed the intended stable prefix"
cacheopt snapshot check baseline.json prefix.bin --key-file ../cacheopt.key --scope local
```

Replacing an existing baseline also requires
`--expected-previous-fingerprint` with its current approved fingerprint.
Candidate creation also requires a new path and cannot replace a key or baseline.
Approval records acknowledgement, not authenticated human identity. Prefix
checks compare supplied bytes; JSON structure is only drift diagnostics. A
normalized serialization is not proof of exact HTTP bytes or provider tokens.

For adjacent-request diagnostics, declare the ordered segments you want to
compare in `requests.json` (a JSON array, or an object with a `records` array).
Each record has a nonempty `segments` array; every segment requires `name`, an
absolute structural `path`, and a JSON `value`. Supply at least two records.
An optional `token_count` is an exact nonnegative integer supplied by your
application's tokenizer for that segment.

```sh
cacheopt prefix analyze requests.json
cacheopt prefix analyze requests.json --minimum-stable-token-share 0.75
```

The report contains projection-byte counts and allowlisted divergence labels,
not segment values. Token shares require the relevant caller-supplied counts;
missing counts and zero-token prompts make a threshold check inconclusive
(exit 2). A known share below the threshold exits 1; a passing check exits 0.
These diagnostics do not establish provider tokenization, eligibility, cache
hits, savings, or latency. See the [source review and controlled experiment
index](knowledge/deep-dive/repository-selection.md) for implementation evidence
and the [mock comparison](knowledge/deep-dive/head-to-head.md) for its limits.

Quality checks accept paired application outputs and explicit expected results.
For example, save this as `quality-cases.json`:

```json
[
  {"baseline_output": {"status": "ok"}, "optimized_output": {"status": "ok"}, "expected": {"status": "ok"}}
]
```

```sh
cacheopt regression quality quality-cases.json --max-quality-loss 0
cacheopt regression cache cache-records.json --minimum-hit-rate 0.9
```

Cache records must supply observed native cache-read and inclusive input counters,
including their per-counter provenance; see the [regression contract](src/cacheopt/regression.py).
This gate divides cache-read tokens by total input tokens across all submitted
records, including cold requests. It is separate from the mock benchmark's
eligible-prefix reuse ratio. Missing paired outputs, graders, denominators, or usage
do not pass. The JSON CLI performs deterministic
reference checks; Python callers can supply a trusted local grader. A model-judge
prompt or a claim of calibration is not executed quality evidence. Neither a
prefix match nor a favorable cache rate substitutes for a paired quality gate.

## Explicit live probe

Real provider calls are optional and separate from the mock. Configure the
provider credentials required by your existing LiteLLM deployment, then opt in:

```sh
cacheopt benchmark --live --model YOUR_CONFIGURED_MODEL --allow-paid --budget-usd 0.10 --output live-probe.json
```

The positive budget is a spend acknowledgement, **not an enforced monetary
cap**: the tool does not guess tariffs. The serial probe limits call count and
disables LiteLLM retries, but upstream infrastructure may retry independently.
It reports observed usage or explicit failures without logging returned content
or credential-bearing exception text. It does not establish application quality,
a measured counterfactual, or provider savings. No official-provider response
fixtures or successful live cache measurements are bundled as evidence.

## Development and evidence

```sh
python -m pip install ".[dev,litellm,proxy-test]"
python -m pytest
python -m ruff check .
python -m mypy src/cacheopt
python maintainer/generate.py --check
```

Tests default to offline deterministic cases. Live and optional LiteLLM coverage
must be reported separately with attempted, passed, failed, and skipped counts.
The `proxy-test` extra supplies FastAPI for the real proxy-routing security
regression; it is not a core runtime dependency.
The generated [docs](docs/index.html) and agent plugin use the same knowledge
base; maintainer refresh procedures are separate from the installed runtime.
See [the implementation plan](IMPLEMENTATION_PLAN.md),
[research exploration](research/EXPLORATION.md), and
[dated knowledge notes](knowledge/notes/) for provenance and unresolved limits.

See [validation results and limitations](VALIDATION.md) and the [machine evidence](VALIDATION.json).
