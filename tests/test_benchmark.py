"""Synthetic evidence stays separate from unexecuted provider evidence."""

from __future__ import annotations

import importlib
import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]


def benchmark_module() -> ModuleType:
    return importlib.import_module("cacheopt.benchmark")


def test_fixture_schedule_reproduces_declared_cache_arithmetic() -> None:
    result = benchmark_module().run_benchmark()
    assert result["provenance"]["origin"] == "simulation"
    assert result["counts"]["synthetic_calls"] == 20
    assert result["counts"]["cold_calls"] == 1
    assert result["counts"]["warm_calls"] == 19
    assert result["cache"]["baseline"] == {
        "input_total": 204800, "cache_read": 0, "cache_write": 0,
        "ordinary_input": 204800, "eligible_tokens": 163840,
    }
    assert result["cache"]["optimized"] == {
        "input_total": 204800, "cache_read": 155648, "cache_write": 8192,
        "ordinary_input": 40960, "eligible_tokens": 163840,
    }
    assert result["cache"]["eligible_hit_rate"] == 0.95
    assert result["cache"]["total_input_hit_rate"] == 0.76
    assert result["cache_delta"] == 0.95
    assert result["cache"]["baseline_write_policy"] == "cache_disabled_zero_writes"
    assert len(result["records"]) == 20
    assert result["records"][0]["optimized"]["cache_read"] == 0
    assert result["records"][19]["optimized"]["cache_read"] == 8192


def test_fixture_cost_uses_decimal_rates_and_never_claims_real_savings() -> None:
    result = benchmark_module().run_benchmark()
    cost = result["cost"]
    assert cost["origin"] == "declared_fixture_rates"
    assert cost["baseline_input_usd"] == "0.2048"
    assert cost["optimized_input_usd"] == "0.0667648"
    assert cost["input_reduction_fraction"] == "0.674"
    assert cost["provider_cost_usd"] is None
    assert cost["output_cost_usd"] is None
    assert result["latency"]["provider_elapsed_ms"] is None
    overhead = result["local_overhead"]
    assert overhead["origin"] == "measured_local_code"
    assert overhead["elapsed_ns"] >= 0
    assert overhead["provider_network_calls"] == 0


def test_paired_quality_and_negative_controls_detect_instruction_and_tool_loss() -> None:
    result = benchmark_module().run_benchmark()
    quality = result["quality"]
    assert quality["method"] == "deterministic_fixture_invariants"
    assert quality["pairs_total"] == 20
    assert quality["pairs_evaluated"] == 20
    assert quality["baseline_passed"] == 20
    assert quality["optimized_passed"] == 20
    assert quality["quality_delta"] == 0.0
    assert quality["max_quality_loss"] == 0.0
    assert quality["passed"] is True
    assert quality["production_quality_status"] == "unverified"
    controls = result["negative_controls"]
    assert len(controls) == 3
    assert all(control["quality_passed"] is False for control in controls)
    assert all(control["cache_threshold_passed"] is True for control in controls)
    assert all(control["accepted"] is False for control in controls)
    assert {control["fault"] for control in controls} == {
        "missing_instruction", "missing_tool", "reordered_tools",
    }
    assert len({record["output_sha256"] for record in result["records"]}) == 20


def test_quality_checks_entire_instruction_and_tool_schemas() -> None:
    benchmark = benchmark_module()
    request = benchmark.mock_request(0)
    response = benchmark.mock_completion(request)
    assert benchmark.evaluate_mock_quality(request, response)["passed"] is True
    request["tools"][0]["function"]["parameters"]["required"] = []
    assert benchmark.evaluate_mock_quality(request, response)["passed"] is False
    request = benchmark.mock_request(0)
    request["instructions"][0]["text"] += " Changed."
    assert benchmark.evaluate_mock_quality(request, response)["passed"] is False
    request = benchmark.mock_request(0)
    response["order_id"] = "incorrect"
    assert benchmark.evaluate_mock_quality(request, response)["passed"] is False


def test_export_records_provenance_denominators_and_unavailable_live_evidence(
    tmp_path: Path,
) -> None:
    output = tmp_path / "nested" / "benchmark.json"
    result = benchmark_module().run_benchmark(output)
    assert json.loads(output.read_text(encoding="utf-8")) == result
    assert result["schema_version"] == 1
    assert result["created_at"]
    assert "commit" in result
    assert result["provenance"]["real_response_fixture_count"] == 0
    assert result["counts"]["real_provider_calls"] == 0
    assert result["counts"]["deterministic"]["passed"] == 20
    assert result["counts"]["live"]["executed"] == 0
    assert result["live"]["status"] == "unavailable"
    assert result["live"]["cache_delta"] is None
    assert result["live"]["quality_delta"] is None
    assert result["coverage"] is None


def test_metric_results_are_reproducible_apart_from_run_metadata() -> None:
    benchmark = benchmark_module()
    first = benchmark.run_benchmark()
    second = benchmark.run_benchmark()
    for field in ("cache", "cost", "quality", "records", "negative_controls", "fixture"):
        assert first[field] == second[field]


def test_golden_fixture_reproduces_each_usage_bucket_and_price() -> None:
    fixture = json.loads((ROOT / "fixtures" / "benchmark" / "protocol.json").read_text())
    result = benchmark_module().run_benchmark()
    for condition in ("baseline", "optimized"):
        for bucket, expected in fixture[f"expected_{condition}"].items():
            assert result["cache"][condition][bucket] == expected
        assert result["cost"][f"{condition}_input_usd"] == fixture[
            f"expected_{condition}_input_usd"
        ]
    for record in result["records"]:
        for condition in ("baseline", "optimized"):
            usage = record[condition]
            assert usage["input_total"] == (
                usage["ordinary_input"] + usage["cache_read"] + usage["cache_write"]
            )


def test_offline_path_does_not_load_optional_litellm(monkeypatch: pytest.MonkeyPatch) -> None:
    benchmark = benchmark_module()
    real_import = importlib.import_module

    def forbid_provider(name: str, package: str | None = None) -> ModuleType:
        if name == "litellm":
            pytest.fail("Offline benchmark imported an optional provider dependency.")
        return real_import(name, package)

    monkeypatch.setattr(importlib, "import_module", forbid_provider)
    assert benchmark.run_benchmark()["counts"]["real_provider_calls"] == 0


def test_negative_controls_use_the_same_cache_threshold_as_the_main_gate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    benchmark = benchmark_module()
    monkeypatch.setattr(benchmark, "_MINIMUM_HIT_RATE", 0.96)
    result = benchmark.run_benchmark()
    assert result["cache"]["passed"] is False
    assert result["passed"] is False
    assert all(control["cache_threshold_passed"] is False for control in result["negative_controls"])


@pytest.mark.parametrize("max_calls", [0, 21, True])
def test_live_call_limit_is_validated_before_import(max_calls: int) -> None:
    result = benchmark_module().run_live_benchmark(
        model="explicit/model", allow_paid=True, budget_usd="0.10", max_calls=max_calls,
    )
    assert result["status"] == "unavailable"
    assert result["counts"]["executed"] == 0
    assert "max_calls" in result["reason"]


@pytest.mark.parametrize("case_id", [-1, 20, True])
def test_mock_rejects_out_of_protocol_case(case_id: int) -> None:
    with pytest.raises(ValueError):
        benchmark_module().mock_request(case_id)


def test_stdlib_example_runs_from_any_working_directory(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "examples" / "benchmark_mock_llm.py"), "--benchmark"],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["cache"]["eligible_hit_rate"] == 0.95


def test_stdlib_mock_executes_task_from_stdin(tmp_path: Path) -> None:
    benchmark = benchmark_module()
    request = benchmark.mock_request(3)
    result = subprocess.run(
        [sys.executable, str(ROOT / "examples" / "benchmark_mock_llm.py")],
        input=json.dumps(request), cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    response = json.loads(result.stdout)
    assert response["order_id"] == "order-03"
    assert response["tool_calls"][1]["name"] == "create_ticket"
    assert benchmark.evaluate_mock_quality(request, response)["passed"] is True


def test_live_runner_requires_paid_opt_in_model_and_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    benchmark = benchmark_module()
    for key in ("CACHEOPT_LIVE_ALLOW_PAID", "CACHEOPT_LIVE_MODEL", "CACHEOPT_LIVE_BUDGET_USD"):
        monkeypatch.delenv(key, raising=False)
    result = benchmark.run_live_benchmark()
    assert result["status"] == "unavailable"
    assert result["counts"]["executed"] == 0
    assert result["cache_delta"] is None
    result = benchmark.run_live_benchmark(model="explicit/model", allow_paid=True)
    assert result["status"] == "unavailable"
    assert result["counts"]["executed"] == 0
    assert "budget" in result["reason"].lower()


def test_live_runner_unavailable_when_real_litellm_is_absent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    benchmark = benchmark_module()
    real_import = importlib.import_module

    def missing_litellm(name: str, package: str | None = None) -> ModuleType:
        if name == "litellm":
            raise ModuleNotFoundError("litellm")
        return real_import(name, package)

    monkeypatch.setattr(importlib, "import_module", missing_litellm)
    result = benchmark.run_live_benchmark(
        model="explicit/model", allow_paid=True, budget_usd="0.10",
    )
    assert result["status"] == "unavailable"
    assert result["reason"] == "LiteLLM is not installed; no provider calls were made."
    assert result["counts"]["executed"] == 0


def test_live_unavailable_has_no_observed_provider_provenance_or_invalid_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for key in ("CACHEOPT_LIVE_ALLOW_PAID", "CACHEOPT_LIVE_MODEL", "CACHEOPT_LIVE_BUDGET_USD"):
        monkeypatch.delenv(key, raising=False)
    result = benchmark_module().run_live_benchmark(
        model="explicit/model", allow_paid=True, budget_usd="invalid-budget-canary",
    )
    assert result["provenance"]["origin"] == "not_run"
    assert result["budget"]["acknowledged_usd"] is None
    assert "invalid-budget-canary" not in json.dumps(result)


@pytest.mark.litellm
def test_actual_installed_litellm_probe_to_loopback_has_usage_and_no_response_content(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Actual package/HTTP wiring only; the fake upstream is not provider evidence."""
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    litellm = pytest.importorskip("litellm", reason="Actual LiteLLM is not installed.")
    benchmark = benchmark_module()
    requests: list[dict[str, Any]] = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            pass

        def do_POST(self) -> None:
            requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            payload = json.dumps({
                "id": "synthetic-loopback", "object": "chat.completion", "created": 0,
                "model": "cacheopt-fixture",
                "choices": [{"index": 0, "finish_reason": "stop", "message": {
                    "role": "assistant", "content": "response-content-canary",
                }}],
                "usage": {
                    "prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12,
                    "prompt_tokens_details": {"cached_tokens": 8, "cache_write_tokens": 0},
                },
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    real_completion = litellm.completion
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def local_completion(**kwargs: Any) -> object:
            return real_completion(
                **kwargs, api_base=f"http://127.0.0.1:{server.server_port}/v1",
                api_key="local-only-fixture-key",
            )

        monkeypatch.setattr(litellm, "completion", local_completion)
        try:
            result = benchmark.run_live_benchmark(
                model="openai/cacheopt-fixture", allow_paid=True, budget_usd="0.01", max_calls=2,
            )
        finally:
            server.shutdown()
            thread.join(timeout=5)
    assert result["status"] == "completed", result
    assert result["counts"]["executed"] == 2
    assert result["counts"]["passed"] == 2
    assert len(requests) == 2
    assert requests[0]["messages"][1]["content"] == "fixture-00"
    assert requests[1]["messages"][1]["content"] == "fixture-01"
    assert requests[0]["max_tokens"] == 32
    assert result["records"][0]["usage"]["input_tokens"] == 10
    assert result["records"][0]["usage"]["cache_read_tokens"] == 8
    assert result["cache_delta"] is None
    assert result["quality_delta"] is None
    assert "response-content-canary" not in json.dumps(result)
    assert "local-only-fixture-key" not in json.dumps(result)


def test_live_error_stops_after_one_attempt_without_leaking_error_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fault injection tests our failure path, not LiteLLM compatibility."""
    fixture_module = ModuleType("local_error_fixture")

    def fail_completion(**kwargs: object) -> object:
        raise RuntimeError("secret-provider-error-canary")

    fixture_module.__dict__["completion"] = fail_completion
    real_import = importlib.import_module

    def fixture_import(name: str, package: str | None = None) -> ModuleType:
        return fixture_module if name == "litellm" else real_import(name, package)

    monkeypatch.setattr(importlib, "import_module", fixture_import)
    result = benchmark_module().run_live_benchmark(
        model="explicit/model", allow_paid=True, budget_usd="0.10", max_calls=2,
    )
    assert result["status"] == "failed"
    assert result["counts"] == {
        "planned": 2, "executed": 1, "passed": 0, "failed": 1, "skipped": 1, "errors": 1,
    }
    assert result["records"][0]["error_type"] == "RuntimeError"
    assert "secret-provider-error-canary" not in json.dumps(result)


@pytest.mark.parametrize("budget", ["0", "-1", "NaN", "Infinity", "invalid"])
def test_live_invalid_budget_never_imports_provider(budget: str) -> None:
    result = benchmark_module().run_live_benchmark(
        model="explicit/model", allow_paid=True, budget_usd=budget,
    )
    assert result["status"] == "unavailable"
    assert result["counts"]["executed"] == 0


@pytest.mark.live
def test_real_provider_benchmark_is_separate_opt_in_evidence() -> None:
    import os

    if os.environ.get("CACHEOPT_LIVE_ALLOW_PAID") != "1":
        pytest.skip("Paid provider benchmark is not explicitly enabled.")
    pytest.importorskip("litellm", reason="Actual LiteLLM is unavailable.")
    result: dict[str, Any] = benchmark_module().run_live_benchmark()
    if result["status"] == "unavailable":
        pytest.skip(result["reason"])
    assert result["provenance"]["origin"] == "live_provider"
    assert result["status"] == "completed"
    assert result["counts"]["failed"] == 0
    assert result["counts"]["errors"] == 0
    assert result["counts"]["executed"] > 0
