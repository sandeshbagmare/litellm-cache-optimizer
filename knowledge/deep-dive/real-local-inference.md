# Real local inference: measured cache reuse, latency, and quality

Measured **November 30, 2026 UTC** on a real, locally running Qwen model. This is not the earlier deterministic mock experiment. The corrected experiment passed its cache controls, but **failed its answer-quality gate**. No production adoption is approved by these results.

## What actually ran

A dedicated standard-library client sent native streaming completion requests to the official llama.cpp server, using the loaded model's own chat template. The backend was **b12774**, source commit `171527522610996f5f0acf12334e185156ca8f44`. The model was **Qwen2.5-0.5B-Instruct Q4_K_M**, official model revision `9217f5db79a29953eb74d5343926648285ec7e67`. The archive and model file were checked against publisher SHA-256 digests.

The Windows laptop has an Intel Core i5-10300H, 7.84 GiB of OS-visible RAM, and an NVIDIA GTX 1650 with 4 GiB VRAM. The server selected `Vulkan0`. A Windows counter snapshot after measurement recorded **431.75 MiB of dedicated GPU memory** for the owned inference process. This is a small-model, single-machine experiment, not a representative production deployment.

The fixed fixture contains 64 synthetic catalogue records and eight lookup questions. Every measured prompt was identical between its two conditions. Generation used greedy sampling, seed 4242, and a 16-token output limit. Each condition received an independent identical uncached primer immediately beforehand; cold and warm order alternated across questions. The warm condition reused the ordinary slot KV prefix; it did not cache a finished response.

The corrected run made **37 genuine model completion requests**: 16 measured requests, 18 primers, one warmup, and two controls. Only the 16 measured requests enter the following latency comparison. Including the pilot, rejected first attempt, and isolation checks, **87 completion requests** are retained in the evidence.

## Measured results

| Measure | Cold: reuse disabled | Warm: prefix reuse enabled |
| --- | ---: | ---: |
| Primary requests | 8 | 8 |
| Native reused input tokens | 0 | 8,129 |
| Newly processed input tokens | 8,208 | 79 |
| Total input tokens | 8,208 | 8,208 |
| Token-weighted native prefix reuse | 0.00% | 99.04% |
| Median time to first nonempty text | 837.34 ms | 63.61 ms |
| Median complete-response wall time | 891.16 ms | 122.46 ms |
| Median server prompt-processing time | 807.82 ms | 41.68 ms |
| Exact-reference answers correct | **4/8** | **4/8** |

The ratios of condition medians show **92.40% lower first-content time** and **86.26% lower complete-response time** for these conditional warm requests. These are not whole-job savings: the separately retained priming, warmup, and control work is excluded from those medians. Eight pairs do not establish a population estimate, tail-latency guarantee, or statistical equivalence.

First-content timing starts immediately before the HTTP request and ends at the first nonempty generated `content` event. Empty events and headers do not count. It is a client-observed time to visible text, not an internal token-emission timestamp. Native `cache_n` and `prompt_n` are reported separately; their sum supplies the local input denominator. These counters do not establish hosted-provider cache eligibility or billed-token categories.

All 37 requests succeeded without reported truncation or counter warnings. All 18 primers and all eight cold requests reported zero reused tokens. The repeated-prompt positive control reused **1,025** tokens; the changed-prefix negative control reused only **four** prefix tokens. All eight paired prompt hashes and raw answer hashes matched.

## Quality failed even though caching worked

Four questions were answered incorrectly in both conditions. The paired observed score difference is zero, but matching an incorrect answer is not adequate quality. The existing exact-reference evaluator therefore reports **quality: fail**, and the benchmark intentionally exits with status **1**. The experimental-control result is independently **valid: true**.

No question, expected answer, grading threshold, model, or inference-client code was changed to make this outcome pass. This measures only the stated synthetic lookup accuracy and paired behavior. Production coding-agent task quality, tool execution, safety, and arbitrary prompt equivalence remain unmeasured.

## The failed attempt and the state-isolation correction

The initial nine-request pilot passed its controls, but its first cached measured response was slower: **906.08 ms cold versus 1,437.18 ms warm**. That observation is retained; a warm median should not be read as a promise about a first-use request.

The first full attempt then failed its changed-prefix control. Its server had a separate **64 MiB RAM prompt cache**. An uncached primer prevented reuse on that primer request, but did not erase stored snapshots. The changed-prefix prompt had already appeared in the pilot and was restored with **1,025 reused tokens**, invalidating the intended negative control. This was a flaw in our experimental state-isolation assumption, not evidence of a llama.cpp defect.

We retained that failed attempt, started a fresh process, and changed only the RAM-cache setting to **`--cache-ram 0`**. Model, fixture, grader, remaining server flags, and inference-client hash stayed unchanged. Two focused repetitions then each reused only **four** tokens for the changed-prefix prompt. The corrected 37-request run passed all controls. Disabling this additional cache is an isolation setting for this benchmark, not a general production recommendation.

## Reproduce and inspect

Download the official pinned runtime archive and model file, verify the digests in the execution record, and use a dedicated server. The measured server command, from the repository root on Windows, was:

```powershell
.\artifacts\real-inference\runtime\b12774\llama-server.exe `
  --model .\artifacts\real-inference\model\qwen2.5-0.5b-instruct-q4_k_m.gguf `
  --host 127.0.0.1 --port 18081 --device Vulkan0 --gpu-layers 99 `
  --ctx-size 2048 --parallel 1 --batch-size 128 --ubatch-size 128 `
  --threads 4 --threads-batch 4 --cache-ram 0 --cache-reuse 0
```

In a second terminal:

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe benchmarks/local-inference/run.py `
  --endpoint http://127.0.0.1:18081 --case-count 8 --timeout 120 `
  --output artifacts/real-inference/reproduction.json
```

The executed runner SHA-256 is `4c674b9ee73bf80fa558a02f9f57bdcda7e997a2cdead03930904d6f5d9ea35e`. The public exports omit synthetic prompt text while preserving every request record, measurement, output hash, control, and quality outcome. Raw-capture and public-export digests are recorded separately. The public fixture can be reconstructed from `build_fixture()` in the runner. Transport unit tests use explicit fake responses and are not model-measurement evidence.

- [Executed runner and reproduction guide](https://github.com/sandeshbagmare/litellm-cache-optimizer/tree/main/benchmarks/local-inference)
- [Corrected measured results](https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/main/benchmarks/local-inference/results.json)
- [Execution, source, model, hardware, and digest record](https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/main/benchmarks/local-inference/execution.json)
- [Retained pilot](https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/main/benchmarks/local-inference/pilot-results.json)
- [Rejected RAM-cache attempt](https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/main/benchmarks/local-inference/rejected-ram-cache-results.json)
- [Focused isolation checks](https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/main/benchmarks/local-inference/state-isolation-results.json)

## Scope and primary sources

This experiment executes a genuine local model. It does not execute or rank OpenCode, Cline, Continue, the other reviewed IDEs, LiteLLM routing, or remote providers. Their implementation reviews remain separately available through **Agent & IDE caching** in the site navigation.

No dedicated provider-benchmark endpoint or standard provider API key was present in the checked environment, and no IDE or coding-agent credentials were borrowed for inference. The run made **zero hosted-provider inference requests**. Provider billed charges and electricity cost remain **null**, rather than estimated or labelled zero. Remote cache TTLs, provider minimum lengths, invoices, and production workload improvements were not measured. The owned model server was stopped after the experiment.

- [Official llama.cpp backend source](https://github.com/ggml-org/llama.cpp/tree/171527522610996f5f0acf12334e185156ca8f44)
- [Pinned native server contract and timing fields](https://github.com/ggml-org/llama.cpp/blob/171527522610996f5f0acf12334e185156ca8f44/tools/server/README.md)
- [Official b12774 release assets](https://github.com/ggml-org/llama.cpp/releases/tag/b12774)
- [Official Qwen GGUF model revision](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67)

Primary sources were retrieved November 30, 2026. Confidence is high for the retained single-machine counters and arithmetic; external validity for hosted services, other hardware, other models, and production tasks is not established. An independent protocol/results reviewer recomputed the counters, medians, paired hashes, quality failures, and correction from the retained evidence without rerunning inference.
