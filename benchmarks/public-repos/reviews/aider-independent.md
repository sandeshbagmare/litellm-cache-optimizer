# Independent Aider case review

What this change does: it enables Aider's existing `cache-prompts` option, with
cache warming disabled, and compares the resulting local HTTP request content
with the default configuration. It does not change upstream source or establish
provider cache reuse or model answer quality.

Reviewer: `/root/public_repo_benchmarks/aider_independent`  
Review date: **2026-11-29**  
Verdict: **Ship as an offline request-construction/configuration benchmark.**
No blocking finding remains in the reviewed final case. Live cache improvement
and answer-quality acceptance remain unverified.

## Independently executed evidence

The final independent runtime run was **2026-11-29T10:30:55.529374+00:00 to
2026-11-29T10:31:02.254301+00:00**. It executed **8 custom case tests: 8 passed,
0 failed, 0 errors, 0 skipped**, followed by **51 independent deterministic
assertions: 51 passed, 0 failed**. Assertions are not additional upstream tests.

The receiver observed exactly **20 HTTP POSTs to `/v1/messages`**, ten for each
configuration. Every request used the declared dummy API key. A socket guard
allowed only literal loopback addresses; **zero non-loopback connection attempts
were observed**. No real provider or model was called. The receiver returned a
fixed local acknowledgement with fixture usage values; those values are not
provider measurements.

The reviewer imported the case's `exercise` function and normal upstream modules,
then ran the case's `CaseTests`. It replaced only the local receiver context with
an independent loopback HTTP receiver that recorded method, path, raw body length
and raw-body SHA-256 before JSON parsing. It did not replace `litellm.completion`,
the provider adapter, or Aider's request builders. This avoided overwriting the
case owner's artifact files. The independent and owner **parsed/re-serialized
request captures** have identical SHA-256; equality of native raw HTTP-body bytes
between the two runs is not claimed.

Exact reviewer command, from the optimizer repository root:

```powershell
& 'R:/venv/Scripts/python.exe' -B 'artifacts/public-repo-benchmarks/aider/independent-review/rerun.py' *> 'artifacts/public-repo-benchmarks/aider/independent-review/rerun.log'
```

The independent script and its output are ignored local evidence under
`artifacts/public-repo-benchmarks/aider/independent-review/`:

- `rerun.py`: exact review procedure, including clean environment, isolated home,
  connection guard, receiver, fresh tests and independent request comparisons.
- `summary.json`: runtime versions, resolved module files, full installed
  dependency inventory, individual assertion names and observed results.
- `case-tests.log`, `rerun.log`, `http-metadata.json`: fresh execution evidence.
- `requests.json`: synthetic/public-source parsed request bodies; not tracked.

An earlier independent run at **10:25:04.095176–10:25:12.676051 UTC** also passed
8 tests and 51 assertions. The owner subsequently replaced the `typing.Iterator`
import with `collections.abc.Iterator` and sorted imports. The final run above
verified the resulting file, rather than relying on the earlier hash. Its earlier
summary and log remain as `summary-before-import-cleanup.json` and
`rerun-before-import-cleanup.log`. These are two runs of the same case, not two
distinct benchmark cases or independent provider replications.

## Pin, license, dependencies and actual execution boundary

The inspected checkout's origin is `https://github.com/Aider-AI/aider`; `git
rev-parse HEAD` returned **`5dc9490bb35f9729ef2c95d00a19ccd30c26339c`**.
`git status --porcelain=v1 --untracked-files=all` and `git diff --exit-code --stat`
were clean. The preserved upstream **`LICENSE.txt` is Apache-2.0**; its SHA-256 is
`3ddf9be5c28fe27dad143a5dc76eea25222ad1dd68934a047064e56ed2fa40c5`.
These are high-confidence observations of the local pinned primary source on
2026-11-29. This reviewer did not freshly clone or contact the source origin;
independent source-origin freshness is unknown.

The reviewer verified runtime module paths for `aider.args`,
`aider.coders.base_coder`, `aider.coders.chat_chunks` and `aider.models` under that
checkout. The installed `litellm` resolved under `R:/venv/Lib/site-packages/`.
Runtime: **Python 3.12.16, Windows-11-10.0.26200-SP0**. Relevant installed versions:

| Dependency | Version |
|---|---|
| LiteLLM | 1.82.3 |
| ConfigArgParse | 1.7.5 |
| PyYAML | 6.0.3 |
| httpx / httpcore | 0.28.1 / 1.0.9 |
| OpenAI Python package | 2.28.0 |
| Pydantic | 2.12.5 |
| GitPython | 3.1.46 |
| tiktoken / tokenizers | 0.12.0 / 0.22.2 |
| pytest / pytest-env | 9.2.0 / 1.7.1 |

The source flow was inspected through these pinned upstream functions:

1. `aider.args.get_parser` parses the actual baseline/candidate YAML files.
   The supported options default to `cache-prompts: false` and zero keepalive.
2. `Coder.create` constructs the native diff coder. `Coder.__init__` enables its
   cache-header flag only when both the opt-in and the model capability are true
   (`aider/coders/base_coder.py:426–427`).
3. `Coder.format_messages` calls native `format_chat_chunks`, then
   `ChatChunks.add_cache_control_headers`; `ChatChunks.all_messages` retains
   native chunk order (`base_coder.py:1226,1333`; `chat_chunks.py:16–64`).
4. `Model.send_completion` passes the constructed messages to the real installed
   `litellm.completion` (`aider/models.py:985–1037`). Installed LiteLLM's Anthropic
   transformation preserves system-block cache annotations, and its synchronous
   handler serializes and posts the request. The independent receiver verifies
   the final HTTP boundary, rather than relying on intermediate kwargs.

There is **no AST-extracted upstream execution and no dependency module stub** in
this case. There are deliberate method doubles for `Model.get_model_info`,
`Model.validate_environment` and `model.token_count`; a short fixed metadata/token
branch input prevents downloads and long-history work. `model.weak_model = model`
supplies the history helper without calling a summarizer. These are fixtures,
not measured token counts or provider limits. The receiver response is synthetic.
The harness manually calls the builder and `Model.send_completion`; it does not
exercise the complete interactive `Coder.run` loop, tool execution or edit
application.

Primary source references: the case's `results.json` and README link immutable
`aider/args.py`, `aider/coders/base_coder.py`, `aider/coders/chat_chunks.py`,
`aider/models.py`, `aider/resources/model-settings.yml`, `requirements.txt`,
`LICENSE.txt` and the selected upstream tests at the recorded commit. No mutable
provider documentation is used to infer service behavior.

## Configuration and setup provenance

The only candidate change is `cache-prompts: false` to `true` in the supplied
configuration; both arms retain `cache-keepalive-pings: 0`. The exact fixture
`claude-sonnet-4-5-20250929` has `cache_control: true` in the pinned upstream
settings at lines 1897–1907. The harness does **not** force that capability flag.
No upstream file is patched, and no warming is scheduled. Twenty observed HTTP
requests equal the declared workload; no additional keepalive calls appeared.

The initial fixture used a provider-prefixed name that did not match the pinned
cache-enabled settings entry. The final wire consequently had zero candidate
markers, and the marker tests failed. The owner corrected the fixture to the
exact sourced name. That is a fixture correction, not proof that arbitrary model
names or provider prefixes behave the same way. Present service availability,
minimum eligible size, retention and pricing for the fixture are untested.

The initial dependency installation failed on a long LiteLLM package-data path;
the preserved pip log reports a Windows long-path hint. Reinstalling the same
pinned requirements through a temporary short `R:` alias succeeded. The reviewer
inspected both install logs and the resulting runtime distribution metadata,
but did not repeat installation or change machine-wide path policy. Earlier
home-directory, history-helper and response-fixture failures remain in ignored
owner logs. They are not silently counted as successful benchmark runs.

The actual optimizer audit reports 161 scanned files and zero findings. This case
is therefore a manually reviewed supported opt-in, not an optimizer-discovered
defect or a plugin-applied transformation.

## Independently checked metrics and invariants

The finite workload uses two sessions of five changing synthetic user turns per
configuration, real native system/examples and two pinned public source files as
context. It adds no repeated padding to cross a cache minimum. Repository-map
generation is disabled; append-only assistant history is synthetic. The same
workload and source files are used in both arms.

| Local measure | Baseline | Candidate |
|---|---:|---:|
| Captured requests | 10 | 10 |
| Explicit markers per request | 0 | 3 |
| Requests containing markers | 0 | 10 |
| Explicitly marked prefix text, UTF-8 bytes per request | 0 | 9,830 |
| Distinct marked-prefix fingerprints | Not applicable | 1 |
| Paired content/options invariants | — | 10/10 passed |

Candidate markers are valid `ephemeral` annotations at zero-based flattened
block positions **6, 8 and 10**. The prefix through the final marker has **11
blocks**. It is identical across both sessions and all turns. The changing user
turn/history suffix is after the final marker. Total text bytes in both arms are
identical, following **12,301; 12,384; 12,448; 12,517; 12,584** bytes across each
session. The baseline already contains the same stable text; only explicit
annotation coverage changes. A finite percentage gain from the zero marker
baseline is not reported.

Metric definition: flatten top-level `system` blocks first, then `messages` in
their native order; a string becomes a single text block. For the coverage value,
sum `len(text.encode("utf-8"))` through the final marked block. This includes no
JSON punctuation, role/type labels, inserted separator, normalization or dynamic
suffix. Prefix fingerprints separately hash the flattened block list serialized
with `json.dumps(ensure_ascii=False, separators=(",", ":"))`, preserving field
insertion order; they include roles, block types and annotations. That analysis
serialization is **not** the provider's tokenization, cache key or native raw
HTTP-body byte stream.

Paired semantic comparison removes only cache annotations and normalizes the
adapter's singleton text-block/string representation. The independent verifier
also compared flattened text/type/role order and all non-content request options.
No HTTP `tools` or `tool_choice` array is present, so tool ordering is untested.

A count-assertion gap noticed during review was fixed before both independent
runs: the final suite checks all ten `(session, turn)` pairs per arm, and summary
workload counts are derived from observations. The timestamp mutation changes
the marked-prefix fingerprint. Disabling annotations is exercised by the real
baseline arm. Repeated builder formatting is checked by the case; this is a
configuration case with no source transformation to apply twice.

## Test accounting and deliberately unexecuted scope

The **reviewer independently ran the eight custom tests**, not the entire
upstream suite. The **owner separately ran four unmodified upstream tests** with
metadata, environment and token-count helpers mocked; their recorded result is
**4 passed, 0 failed, 0 errors, 0 skipped**. The reviewer inspected those source
tests, their wrapper and the result/log, but did not rerun those four tests.

The owner command is:

```powershell
R:/venv/Scripts/python.exe benchmarks/public-repos/cases/aider/upstream_selected.py
```

The selected names are:

- `tests.basic.test_main.TestMain.test_sonnet_and_cache_options`
- `tests.basic.test_main.TestMain.test_sonnet_and_cache_prompts_options`
- `tests.basic.test_main.TestMain.test_4o_and_cache_options`
- `tests.basic.test_coder.TestCoder.test_system_prompt_prefix`

The complete upstream suite, browser/help/scrape matrices, streaming, multimodal,
nonempty provider tool arrays, long-history compaction, edit correctness,
provider routing/expiry and target-model outputs were deliberately not executed.
This bounded request-construction review does not establish their behavior.
Coverage remains `null`; it is not inferred from assertion or test counts.

## Evidence fingerprints and measurement boundary

| Evidence | SHA-256 |
|---|---|
| Final reviewed `benchmark_case.py` | `08654ece833df56fa462487c632c18092a6d4ec2f5ea66193243315f3cc955cb` |
| Independent `requests.json` and matching owner `loopback-wire.json` | `164fe876307b230a78896982970fd45028d33d54aca43987867b4408a6e4adee` |
| Candidate marked-prefix analysis serialization | `e6f9c18935d157630e302b116fb40ef1db89fcd380fad3f8edd2841fcdf34d5d` |
| Pinned upstream `chat_chunks.py` | `895b9a6ea2fd607a706b37f38e93dfe46651bba47a1a65084f478c55969eb37a` |

Provider cache reads, writes, hit rate, token counts, input cost/savings,
provider/model latency change and model answer-quality change remain **`null`**
or explicitly unavailable. No mock response usage or local wall time is promoted
to a provider observation. No raw prompt text or credentials are included in this
tracked review. The review changed only this report and its own ignored evidence.

Not checked: real provider eligibility, acceptance, cache hits/writes, billing,
latency, expiry or target-model answer quality; no provider account or live
experiment was used.
