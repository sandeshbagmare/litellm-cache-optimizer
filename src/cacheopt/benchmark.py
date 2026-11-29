"""Reproducible fixture arithmetic, with provider evidence kept separate.

The mock declares token units; it does not emulate a provider tokenizer, price
table, cache implementation, or model quality. No optional package is imported
by the deterministic path.
"""

from __future__ import annotations

import argparse
import copy
import importlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from time import perf_counter_ns
from typing import Any

from .common import digest, utc_now, write_json

_CALLS = 20
_STABLE = 8192
_DYNAMIC = 2048
_MINIMUM_HIT_RATE = 0.90
_INSTRUCTIONS = [
    {"id": "order_identity", "text": "Return the supplied order_id and status without changing them."},
    {"id": "audit_tag", "text": "Include audit_tag equal to cacheopt-fixture."},
    {"id": "lookup", "text": "Call get_order with the exact order_id before any other tool."},
    {"id": "escalate", "text": "For delayed orders, call create_ticket with order_id and reason."},
]
_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order",
            "description": "Read one order; no write permission.",
            "parameters": {
                "type": "object", "properties": {"order_id": {"type": "string"}},
                "required": ["order_id"], "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_ticket",
            "description": "Create one support ticket for a delayed order.",
            "parameters": {
                "type": "object",
                "properties": {"order_id": {"type": "string"}, "reason": {"type": "string"}},
                "required": ["order_id", "reason"], "additionalProperties": False,
            },
        },
    },
]
_RATES = {"ordinary": "1", "read": "0.1", "write": "1.25"}


def _encoded(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()


def _commit() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parent,
            capture_output=True, text=True, check=False, timeout=2,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    value = result.stdout.strip()
    return value if result.returncode == 0 and len(value) == 40 else None


def mock_request(case_id: int, *, optimized: bool = True) -> dict[str, Any]:
    """Build a synthetic task; counts are declared mock units, not text tokens."""
    if isinstance(case_id, bool) or not 0 <= case_id < _CALLS:
        raise ValueError("case_id must be an integer from 0 through 19.")
    return {
        "case_id": case_id, "roles": ["system", "user"],
        "instructions": copy.deepcopy(_INSTRUCTIONS), "tools": copy.deepcopy(_TOOLS),
        "task": {
            "order_id": f"order-{case_id:02d}",
            "status": "shipped" if case_id % 2 == 0 else "delayed",
            "reason": f"follow-up-{case_id:02d}",
        },
        "segment_order": (
            ["roles", "instructions", "tools", "task"] if optimized
            else ["task", "roles", "instructions", "tools"]
        ),
        "declared_mock_tokens": {"stable": _STABLE, "dynamic": _DYNAMIC},
    }


def mock_completion(request: dict[str, Any]) -> dict[str, Any]:
    """Execute a small deterministic task interpreter, without any model calls."""
    task = request["task"]
    instructions = {instruction["id"] for instruction in request["instructions"]}
    tools = {tool["function"]["name"] for tool in request["tools"]}
    response: dict[str, Any] = {"order_id": task["order_id"], "status": task["status"]}
    if "audit_tag" in instructions:
        response["audit_tag"] = "cacheopt-fixture"
    calls = []
    if "lookup" in instructions and "get_order" in tools:
        calls.append({"name": "get_order", "arguments": {"order_id": task["order_id"]}})
    if task["status"] == "delayed" and "escalate" in instructions and "create_ticket" in tools:
        calls.append({"name": "create_ticket", "arguments": {
            "order_id": task["order_id"], "reason": task["reason"],
        }})
    response["tool_calls"] = calls
    return response


def evaluate_mock_quality(request: dict[str, Any], response: object) -> dict[str, Any]:
    """Check full requests and independently specified task outcomes."""
    expected = mock_request(request["case_id"])
    case_id = expected["case_id"]
    expected_calls = [{"name": "get_order", "arguments": {"order_id": f"order-{case_id:02d}"}}]
    if case_id in (1, 3, 5, 7, 9, 11, 13, 15, 17, 19):
        expected_calls.append({"name": "create_ticket", "arguments": {
            "order_id": f"order-{case_id:02d}", "reason": f"follow-up-{case_id:02d}",
        }})
    expected_response = {
        "order_id": f"order-{case_id:02d}",
        "status": "delayed" if len(expected_calls) == 2 else "shipped",
        "audit_tag": "cacheopt-fixture", "tool_calls": expected_calls,
    }
    checks = {name: request.get(name) == expected[name] for name in (
        "roles", "instructions", "tools", "task", "declared_mock_tokens",
    )}
    checks["output_and_tool_arguments"] = response == expected_response
    return {"passed": all(checks.values()), "checks": checks}


def _usage(prefix: str, seen: set[str], *, enabled: bool) -> dict[str, int]:
    hit = enabled and prefix in seen
    write = _STABLE if enabled and not hit else 0
    read = _STABLE if hit else 0
    if enabled:
        seen.add(prefix)
    return {
        "input_total": _STABLE + _DYNAMIC, "cache_read": read, "cache_write": write,
        "ordinary_input": _STABLE + _DYNAMIC - read - write, "eligible_tokens": _STABLE,
    }


def _sum_usage(records: list[dict[str, Any]], condition: str) -> dict[str, int]:
    return {key: sum(record[condition][key] for record in records) for key in (
        "input_total", "cache_read", "cache_write", "ordinary_input", "eligible_tokens",
    )}


def _input_cost(usage: dict[str, int]) -> Decimal:
    return (
        usage["ordinary_input"] * Decimal(_RATES["ordinary"])
        + usage["cache_read"] * Decimal(_RATES["read"])
        + usage["cache_write"] * Decimal(_RATES["write"])
    ) / Decimal(1_000_000)


def _negative_controls(eligible_hit_rate: float) -> list[dict[str, Any]]:
    controls = []
    cache_passed = eligible_hit_rate >= _MINIMUM_HIT_RATE
    for fault in ("missing_instruction", "missing_tool", "reordered_tools"):
        request = mock_request(1)
        if fault == "missing_instruction":
            request["instructions"].pop(1)
        elif fault == "missing_tool":
            request["tools"].pop()
        else:
            request["tools"].reverse()
        quality = evaluate_mock_quality(request, mock_completion(request))
        controls.append({
            "fault": fault, "quality_passed": quality["passed"],
            "cache_threshold_passed": cache_passed,
            "accepted": cache_passed and quality["passed"],
            "eligible_hit_rate": eligible_hit_rate,
            "minimum_hit_rate": _MINIMUM_HIT_RATE,
            "checks": quality["checks"],
            "cache_evidence": "same favorable simulated counters; no live measurement",
        })
    return controls


def run_benchmark(output: Path | None = None) -> dict[str, Any]:
    """Run the fixed 20-case simulation and optionally write its JSON evidence."""
    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    started = perf_counter_ns()
    for case_id in range(_CALLS):
        baseline_request = mock_request(case_id, optimized=False)
        optimized_request = mock_request(case_id)
        baseline_response = mock_completion(baseline_request)
        optimized_response = mock_completion(optimized_request)
        prefix = digest(_encoded({name: optimized_request[name] for name in (
            "roles", "instructions", "tools",
        )}))
        records.append({
            "case_id": f"order-{case_id:02d}", "repetition": case_id,
            "pair_id": f"fixture-order-{case_id:02d}-initial-state-0",
            "initial_state": "empty_order_session",
            "cache_condition": "cold" if case_id == 0 else "warm",
            "baseline": _usage(prefix, set(), enabled=False),
            "optimized": _usage(prefix, seen, enabled=True),
            "quality_baseline": evaluate_mock_quality(baseline_request, baseline_response),
            "quality_optimized": evaluate_mock_quality(optimized_request, optimized_response),
            "stable_prefix_sha256": prefix,
            "output_sha256": digest(_encoded(optimized_response)),
        })
    local_elapsed = perf_counter_ns() - started
    baseline = _sum_usage(records, "baseline")
    optimized = _sum_usage(records, "optimized")
    eligible_rate = optimized["cache_read"] / optimized["eligible_tokens"]
    total_rate = optimized["cache_read"] / optimized["input_total"]
    baseline_passed = sum(bool(record["quality_baseline"]["passed"]) for record in records)
    optimized_passed = sum(bool(record["quality_optimized"]["passed"]) for record in records)
    quality_delta = (optimized_passed - baseline_passed) / _CALLS
    baseline_cost, optimized_cost = _input_cost(baseline), _input_cost(optimized)
    counts = {"planned": _CALLS, "executed": _CALLS, "passed": optimized_passed,
              "failed": _CALLS - optimized_passed, "skipped": 0, "errors": 0}
    result: dict[str, Any] = {
        "schema_version": 1, "created_at": utc_now(), "commit": _commit(),
        "command": "python examples/benchmark_mock_llm.py --benchmark",
        "provenance": {
            "origin": "simulation", "fixture_version": 1,
            "fixture_specification": "fixtures/benchmark/protocol.json",
            "real_response_fixture_count": 0, "python_version": platform.python_version(),
            "scope": "Declared mock token units and deterministic task invariants only.",
        },
        "fixture": {
            "calls": _CALLS, "stable_tokens_per_call": _STABLE,
            "dynamic_tokens_per_call": _DYNAMIC, "cold_calls": 1, "warm_calls": 19,
            "token_provenance": "declared_mock_units_not_provider_tokenization",
            "baseline_write_policy": "cache_disabled_zero_writes",
            "baseline_assumption": "Ordinary-only counterfactual, not an observed provider baseline.",
        },
        "counts": {
            "synthetic_calls": _CALLS, "cold_calls": 1, "warm_calls": 19,
            "paired_mock_evaluations": _CALLS * 2, "real_provider_calls": 0,
            "deterministic": counts,
            "live": {"unit": "real_provider_acceptance_cases", "planned": 1,
                     "executed": 0, "passed": 0, "failed": 0, "skipped": 1, "errors": 0},
        },
        "cache": {
            "baseline": baseline, "optimized": optimized,
            "baseline_write_policy": "cache_disabled_zero_writes",
            "eligible_hit_rate": eligible_rate, "total_input_hit_rate": total_rate,
            "request_hit_rate": sum(r["optimized"]["cache_read"] > 0 for r in records) / _CALLS,
            "warm_only_eligible_hit_rate": 1.0,
            "usage_coverage": {"observed": _CALLS, "total": _CALLS, "unknown": 0},
            "minimum_hit_rate": _MINIMUM_HIT_RATE,
            "passed": eligible_rate >= _MINIMUM_HIT_RATE,
        },
        "cache_delta": eligible_rate,
        "quality": {
            "method": "deterministic_fixture_invariants", "pairs_total": _CALLS,
            "pairs_evaluated": _CALLS, "baseline_passed": baseline_passed,
            "optimized_passed": optimized_passed, "quality_delta": quality_delta,
            "max_quality_loss": 0.0, "passed": quality_delta >= 0 and optimized_passed == _CALLS,
            "production_quality_status": "unverified",
            "limitation": "No real model, calibrated judge, or application-quality corpus was evaluated.",
        },
        "quality_delta": quality_delta,
        "cost": {
            "origin": "declared_fixture_rates", "currency": "USD",
            "rates_per_million_mock_tokens": _RATES.copy(),
            "baseline_input_usd": str(baseline_cost),
            "optimized_input_usd": str(optimized_cost),
            "input_reduction_fraction": str(1 - optimized_cost / baseline_cost),
            "provider_cost_usd": None, "output_cost_usd": None,
            "limitation": "Illustrative input-only arithmetic; rates are not provider prices.",
        },
        "latency": {"provider_elapsed_ms": None, "first_token_ms": None,
                    "reason": "No provider requests; local timing is not provider latency."},
        "local_overhead": {
            "origin": "measured_local_code", "elapsed_ns": local_elapsed,
            "measured_operations": "20 paired fixture interpretations, hashing and invariant checks",
            "provider_network_calls": 0, "scope": "Local simulation loop; excludes Git and JSON IO.",
        },
        "records": records, "negative_controls": _negative_controls(eligible_rate),
        "coverage": None, "coverage_reason": "No coverage instrumentation in this benchmark run.",
        "live": {
            "status": "unavailable", "cache_delta": None, "quality_delta": None,
            "reason": "Not requested; use the separately opted-in live runner for provider evidence.",
        },
    }
    result["passed"] = result["cache"]["passed"] and result["quality"]["passed"]
    if output is not None:
        write_json(output, result)
    return result


def run_live_benchmark(
    output: Path | None = None, *, model: str | None = None, allow_paid: bool = False,
    budget_usd: str | None = None, max_calls: int = 2,
) -> dict[str, Any]:
    """Opt-in real LiteLLM probe; no unsupported quality or savings inference.

    The budget is an explicit spend acknowledgement, not a monetary cap: no
    provider tariff is guessed. Requests are serial and capped by max_calls,
    with LiteLLM retries disabled; upstream infrastructure may have its own.
    """
    model = model or os.environ.get("CACHEOPT_LIVE_MODEL")
    opted_in = allow_paid or os.environ.get("CACHEOPT_LIVE_ALLOW_PAID") == "1"
    budget_text = budget_usd or os.environ.get("CACHEOPT_LIVE_BUDGET_USD", "")
    try:
        budget = Decimal(budget_text)
    except InvalidOperation:
        budget = Decimal(0)
    valid_budget = budget.is_finite() and budget > 0
    valid_call_limit = type(max_calls) is int and 1 <= max_calls <= 20
    planned = max_calls if valid_call_limit else 0
    result: dict[str, Any] = {
        "schema_version": 1, "created_at": utc_now(), "commit": _commit(),
        "status": "unavailable", "reason": "Paid live requests require explicit opt-in and model/deployment.",
        "provenance": {"origin": "not_run", "model": model, "endpoint": "litellm_completion",
                       "real_response_fixture_count": 0},
        "counts": {"planned": planned, "executed": 0, "passed": 0,
                   "failed": 0, "skipped": planned, "errors": 0},
        "budget": {"acknowledged_usd": str(budget) if valid_budget else None,
                   "enforced_monetary_cap": False,
                   "warning": "A spend acknowledgement, not a price-based cap; provider tariffs are unknown."},
        "records": [], "cache_delta": None, "quality_delta": None,
        "quality": {"status": "unverified", "reason": "No paired real-application evaluator configured."},
        "cost": {"provider_cost_usd": None, "reason": "No verified provider tariff configured."},
        "coverage": None,
    }
    if not opted_in or not model or not model.strip():
        pass
    elif not valid_budget:
        result["reason"] = "A positive finite budget acknowledgement in USD is required."
    elif not valid_call_limit:
        result["reason"] = "max_calls must be an integer between 1 and 20."
    else:
        try:
            litellm = importlib.import_module("litellm")
        except ImportError:
            result["reason"] = "LiteLLM is not installed; no provider calls were made."
        else:
            _execute_live(litellm, model, max_calls, result)
    if output is not None:
        write_json(output, result)
    return result


def _execute_live(litellm: Any, model: str, max_calls: int, result: dict[str, Any]) -> None:
    """Call the optional real library; output content and credentials are not logged."""
    from .usage import normalize_usage

    try:
        result["provenance"]["litellm_version"] = importlib.metadata.version("litellm")
    except importlib.metadata.PackageNotFoundError:
        result["provenance"]["litellm_version"] = None
    result["status"] = "completed"
    result["provenance"]["origin"] = "live_provider"
    result["reason"] = "Live probe only; no measured counterfactual or paired quality comparison."
    result["counts"]["skipped"] = 0
    for index in range(max_calls):
        started = perf_counter_ns()
        result["counts"]["executed"] += 1
        try:
            response = litellm.completion(
                model=model,
                messages=[
                    {"role": "system", "content": "Return only the requested fixture identifier."},
                    {"role": "user", "content": f"fixture-{index:02d}"},
                ],
                max_tokens=32, num_retries=0, timeout=30,
            )
            usage = normalize_usage(response, usage_format="litellm", provenance="live_provider")
        except Exception as error:
            result["status"] = "failed"
            result["counts"]["failed"] += 1
            result["counts"]["errors"] += 1
            result["records"].append({"attempt": index + 1, "status": "error",
                                      "error_type": type(error).__name__, "usage": None})
            result["counts"]["skipped"] = max_calls - index - 1
            break
        result["counts"]["passed"] += 1
        result["records"].append({
            "attempt": index + 1, "status": "success", "usage": usage,
            "client_elapsed_ns": perf_counter_ns() - started,
        })


def main(argv: list[str] | None = None) -> int:
    """Standalone stdlib entry point; live mode is always explicit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--model")
    parser.add_argument("--allow-paid", action="store_true")
    parser.add_argument("--budget-usd")
    args = parser.parse_args(argv)
    result = (
        run_live_benchmark(args.output, model=args.model, allow_paid=args.allow_paid,
                           budget_usd=args.budget_usd)
        if args.live else run_benchmark(args.output)
    )
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result.get("passed", result.get("status") == "completed") else 1


if __name__ == "__main__":
    sys.exit(main())
