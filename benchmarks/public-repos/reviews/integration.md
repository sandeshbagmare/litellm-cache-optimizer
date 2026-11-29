# Independent integration review

Reviewer: `/root/public_repo_benchmarks/integration_review`  
Reviewed: 2026-11-29  
State: product contract reviewed; final case records pending.  
Scope: read-only review of product contracts and case artifacts. This reviewer owns only this report.

## Product contract checked

These are observations of the inspected source at product commit
`86741fabce72f43cfb604a0f8e72eddf7e1244c5`, not performance claims.

- **High confidence, I-01.** `scanner.audit` inventories source without executing
  target code. Every reconstructed call has `boundary: static_source_only`.
  Expanded arguments, wrappers, runtime history, branches, and cross-file values
  can remain unresolved. The report explicitly declines to infer model
  eligibility, token minima, cache hits, cost, quality, measured coverage, or
  final parameter forwarding. Source: [scanner.py, lines 760-925 and
  1064-1159](https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/86741fabce72f43cfb604a0f8e72eddf7e1244c5/src/cacheopt/scanner.py#L760-L925),
  opened and inspected 2026-11-29.
- **High confidence, I-02.** The automatic transformer accepts the narrow
  `json_sort_keys` operation. It rechecks current audit identity and accepted
  source hashes, generates an existing-framework structural guard, records a
  journal, and refuses unsupported operations. Its results preserve cache and
  quality deltas as null. A supported caching configuration or a separate source
  patch therefore must not be described as a `cacheopt apply` transformation.
  Source: [transform.py, lines 25-45, 100-125 and
  345-430](https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/86741fabce72f43cfb604a0f8e72eddf7e1244c5/src/cacheopt/transform.py#L345-L430),
  opened and inspected 2026-11-29.

## Publication gate

The following are review requirements for this experiment, rather than external
provider facts.

1. Run the actual audit against each pinned, unmodified checkout and retain its
   result and limitations. A scan with no resolved calls is an analysis gap,
   not proof that the repository has no prompt or cache opportunity.
2. Name the change path: supported user configuration, agent-assisted source
   change, or CLI automatic transformation. Do not turn successful manual
   changes into an unsupported claim of CLI automation.
3. Name the execution boundary accurately: imported upstream builder,
   AST-extracted function, stubbed support modules, installed LiteLLM adapter,
   SDK mock transport, or loopback HTTP. None means the entire production agent
   was tested unless its complete flow actually ran.
4. Require immutable upstream SHA, license, exact baseline/candidate settings,
   patch or config recipe, dependency versions, exact commands and test counts.
   Separate custom benchmark tests from existing upstream tests.
5. For marker-only changes, compare the full captured request after removing
   only the intended cache metadata. Keep prompt text, tool definitions and
   their order, tasks, history, and generation options exact. Fresh source
   inputs must prevent mutation in one arm contaminating the other.
6. When changing tool or message order, call it an ordering change. Equal tool
   inventories and unchanged dispatch are useful invariants but do not prove
   identical model behavior. Answer quality remains unverified without a
   representative model-output evaluation.
7. Show exact reversal and idempotence. A config-only case can revert by
   removing the option; a source case must supply a minimal reviewed patch and
   demonstrate repeat application creates no second diff.
8. Keep provider cached tokens, cache-read/write counts, hit rate, price,
   latency, and answer-quality change null when unavailable. Synthetic local
   response usage cannot populate these fields. Prefix bytes and marker
   coverage are distinct offline metrics and must retain their own units.
9. Show negative controls for a stripped parameter or injected prefix fault
   when applicable. Confirm that the final request capture sees the failure,
   rather than relying only on a kwargs assertion.
10. Do not aggregate different serializers and marker metrics into one global
    percentage of cache improvement.

## Preliminary case inspection

Inspected case files existed on disk while their owners were still working;
the findings below are provisional until final outputs and test logs arrive.

| Case | Reviewed files and findings | Publication condition |
| --- | --- | --- |
| smolagents | `configured_model.py`, `benchmark.py`, `test_case.py`: existing `LiteLLMModel` option is used; loopback HTTP captures the installed adapter output; marker-stripped request equality is asserted; fake usage and model-quality scores stay unavailable. | Label as agent-assisted supported configuration. Verify installed adapter version and pinned source in the final record; publish actual test command/counts separately from upstream tests. |
| OpenManus | `apply_candidate.py`, `harness.py`, `test_case.py`: an AST-targeted patch sorts serialized tool schemas by name; SDK serialization runs under local mock transport and support-module stubs; schema inventory, dispatch, and prompt text assertions are present. | Label as agent-assisted source ordering change. Tool order changes deliberately; do not claim prompt semantics or model quality are proven unchanged. State support stubs and partial flow explicitly. |

## Final case review

### smolagents: independent deterministic rerun passed

Inspected `artifacts/public-repo-benchmarks/smolagents/final/results.json`,
`tests.log`, `requirements-lock.txt`, `audit.json`, and the three case source
files on 2026-11-29. The run records Python 3.14.8, smolagents 1.27.0.dev0,
LiteLLM 1.111.1, and upstream SHA
`474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2`.

The custom test suite was independently rerun by this reviewer:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:LITELLM_LOCAL_MODEL_COST_MAP='True'
$env:LITELLM_TELEMETRY='False'
& artifacts/public-repo-benchmarks/smolagents/venv/Scripts/python.exe -m pytest benchmarks/public-repos/cases/smolagents/test_case.py -q -p no:cacheprovider -p no:cov
```

Observed final result: **7 passed in 15.53s**, exit 0. The final suite was rerun
after the owner replaced the initial smaller ToolCallingAgent workload with
the native CodeAgent system template. An earlier reviewer run also passed all
seven checks, but its development-workload byte counts are superseded. This is
the custom case suite,
not an upstream repository-wide suite or a model-output evaluation. The
workload captures six baseline, six candidate, and six deliberately stripped
configuration requests. The baseline has zero system checkpoints; the
candidate has one per request. The unchanged tools-plus-system projection is
8,759 UTF-8 bytes, and marker-covered system text changes from zero to 8,480
UTF-8 bytes per candidate request. The request body is equal after removing only
`cache_control`; model quality, cache reads, cost, and latency remain null.

**Required disclosure:** the actual product `audit.json` contains zero call
sites, zero findings, and zero automatic proposals for this checkout. The
cross-library route was found by source inspection and validated by runtime
capture. This successful supported-configuration case does not demonstrate
automatic scanner discovery or `cacheopt apply` support. The coordinator and
case owner were informed before publication.

### OpenManus: independent deterministic rerun passed, ordering risk retained

Inspected the minimal `candidate.patch`, `measure.py`, harness, tests, baseline
and candidate metrics, and upstream-slice results. Verified local checkout SHA
`3309bf4e416fb1c74b008f3e86494439a31bad53`; its diff contains only one changed
serialization line in `app/tool/tool_collection.py`.

The custom suite was independently rerun:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:OPENMANUS_BENCHMARK_REPO='C:/Users/bagma/Documents/litellm-cache-optimizer/artifacts/public-repo-benchmarks/openmanus/repo'
& artifacts/public-repo-benchmarks/openmanus/venv312/Scripts/python.exe -m pytest benchmarks/public-repos/cases/openmanus/test_case.py -q -p no:cacheprovider
```

Observed result: **6 passed, 5 warnings in 13.13s**, exit 0. Warnings concerned
upstream Pydantic configuration deprecations and the pytest-asyncio fixture-loop
default. Python is 3.12.16. Source imports use isolated support-module stubs and
the real OpenAI SDK serializes requests into `httpx.MockTransport`; this is not
a live provider or complete application run.

The two twelve-request metrics records preserve provider and quality fields as
null. Alternating discovery order produces two 4,239-byte static-prefix
projections in baseline and one in candidate. Adjacent projection equality is
0/11 versus 11/11; the 3,787-byte tool-schema JSON has mean adjacent common
prefix 3,566 versus 3,787 bytes. These are explicit local projections, not wire
token counts or cache hits. The baseline custom suite fails its intended
stability test (one failure); all six candidate checks pass. Two original
upstream test bodies were separately executed as an AST-isolated slice; the
full upstream module was not collected successfully. That slice must retain its
qualified label.

**Required disclosure:** sorting deliberately changes model-visible tool
order. Schema inventory, dispatch identity, and unchanged text are established;
model answer-quality equivalence is not. This patch is an agent-assisted source
change, not an operation supported by `cacheopt apply`. The case owner records
the scanner's zero findings separately, and no automatic discovery claim is
approved by this review.

### Aider: supported opt-in, provenance reviewed

Inspected `benchmark_case.py` and the initial `results.json`, then received the
owner's stable runner description. The executed route imports the real Coder,
formats its native source context, calls `Model.send_completion`, and captures
installed LiteLLM's Anthropic-shaped HTTP output on loopback. Model metadata and
token-count branch values are controlled doubles. The request is not an
AST-only reconstruction, and its answers are fixed transport acknowledgements.

The candidate uses existing `cache-prompts: true` with
`cache-keepalive-pings: 0`; it changes no upstream source. Twenty requests cover
two sessions of five turns per arm. Marker-covered text changes from zero to
9,830 UTF-8 bytes per candidate request, with ten paired content invariants
passing. Token/cache/cost/latency/quality fields remain null. Normalizing a
single text-block wrapper when comparing string versus block lowering is
explicit in the harness; this is a semantic text/role/order invariant rather
than raw JSON-body byte equality.

The product audit inventories 161 files with zero findings; the report must
retain that the CLI did not suggest or apply this opt-in. The recorded upstream
SHA is `5dc9490bb35f9729ef2c95d00a19ccd30c26339c`, Python 3.12.16, and installed
LiteLLM 1.82.3 follows the pinned upstream dependency set. Another independent
reviewer owns the final rerun, so this reviewer did not overwrite its outputs
or duplicate a run while the case was being finalized.

### Honest controls retained

Inspected completed Deep Agents and gptme records. Both explicitly say that no
safe new optimization was identified in the exercised route and must not count
toward five improved repositories. Deep Agents records 37 passing existing
upstream tests and six local adapter captures at
`d4841f3eac26eeff83b33068653601f292196ab1`; gptme records twenty baseline plus
twenty unchanged-control SDK captures at
`ced41609fd486dae83e0659ef0ce8c7490015dad`.

The gptme report correctly rejects an early diagnostic that omitted
`prepare_messages`; that diagnostic would have manufactured an unnecessary
patch. Its final whole-lifecycle path already merges and marks static context.
Neither control claims provider-cache or answer-quality measurements. This
review inspected their provenance and conclusions but did not independently
rerun their upstream tests.

Other selected final case records and logs remain pending.

Not checked: provider caches, provider billing or latency, model answer quality,
or full upstream suites. No external model calls, credential reads, product
changes, or third-party repository writes were performed by this reviewer.
