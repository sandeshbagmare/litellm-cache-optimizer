"""Synthetic contract fixtures; none are provider recordings or measurements."""

from __future__ import annotations

import importlib
import importlib.util
import json
from typing import Any

import pytest


def normalize(payload: object, **kwargs: str) -> dict[str, Any]:
    assert importlib.util.find_spec("cacheopt.usage") is not None, "usage normalizer missing"
    module = importlib.import_module("cacheopt.usage")
    result: dict[str, Any] = module.normalize_usage(payload, **kwargs)
    return result


def test_native_anthropic_disjoint_input_is_not_already_inclusive() -> None:
    result = normalize(
        {
            "usage": {
                "input_tokens": 50,
                "cache_read_input_tokens": 100000,
                "cache_creation_input_tokens": 0,
                "output_tokens": 12,
            }
        },
        provider="anthropic",
        usage_format="anthropic_messages",
        provenance="synthetic_test",
    )
    assert result["input_tokens"] == 100050
    assert result["ordinary_input_tokens"] == 50
    assert result["cache_read_tokens"] == 100000
    assert result["cache_write_tokens"] == 0
    assert result["states"]["cache_write_tokens"] == "observed"
    assert result["provenance"] == "synthetic_test"


@pytest.mark.parametrize(
    "payload,state",
    [({}, "absent"), ({"cached_tokens": None}, "null"), ({"cached_tokens": 0}, "observed")],
)
def test_native_nested_presence_survives_dictionary_extraction(
    payload: dict[str, object],
    state: str,
) -> None:
    result = normalize(
        {"input_tokens": 100, "output_tokens": 1, "input_tokens_details": payload},
        usage_format="openai_responses",
    )
    assert result["states"]["cache_read_tokens"] == state
    assert result["cache_read_tokens"] == (0 if state == "observed" else None)


class SyntheticSDK:
    """Field-presence double, not a real SDK compatibility claim."""

    def __init__(self, fields: dict[str, object], **defaults: object) -> None:
        self.model_fields_set = set(fields)
        self.__dict__.update(defaults)
        self.__dict__.update(fields)

    def model_dump(self, **kwargs: object) -> object:
        raise AssertionError("normalization must never invoke arbitrary serializers")


@pytest.mark.parametrize(
    "fields,state",
    [({}, "absent"), ({"cached_tokens": None}, "null"), ({"cached_tokens": 0}, "observed")],
)
def test_sdk_fields_set_preserves_nested_absent_null_and_zero(
    fields: dict[str, object],
    state: str,
) -> None:
    details = SyntheticSDK(fields, cached_tokens=None)
    usage = SyntheticSDK({"input_tokens": 100, "output_tokens": 1, "input_tokens_details": details})
    result = normalize(SyntheticSDK({"usage": usage}), usage_format="openai_responses")
    assert result["states"]["cache_read_tokens"] == state
    assert result["counter_provenance"]["cache_read_tokens"]["native_presence"] == (
        "sdk_fields_set" if state == "observed" else state
    )
    assert result["observation_surface"] == "sdk_fields_set"


def test_normalized_litellm_input_never_adds_native_aliases_again() -> None:
    result = normalize(
        {
            "prompt_tokens": 100050,
            "completion_tokens": 12,
            "cache_read_input_tokens": 100000,
            "cache_creation_input_tokens": 0,
            "prompt_tokens_details": {"cached_tokens": 100000, "cache_creation_tokens": 0},
        },
        provider="anthropic",
        usage_format="litellm",
    )
    assert result["input_tokens"] == 100050
    assert result["ordinary_input_tokens"] == 50
    assert result["states"]["cache_write_tokens"] == "normalized"
    assert result["counter_provenance"]["cache_write_tokens"]["native_presence"] == "unknown"


def test_explicit_zero_beats_conflicting_alias_by_presence() -> None:
    result = normalize(
        {
            "prompt_tokens": 100,
            "completion_tokens": 1,
            "cache_read_input_tokens": 0,
            "cache_creation_input_tokens": 0,
            "prompt_tokens_details": {"cached_tokens": 90},
        },
        usage_format="litellm",
    )
    assert result["cache_read_tokens"] == 0
    assert result["ordinary_input_tokens"] == 100
    assert any("alias_conflict" in item for item in result["warnings"])


@pytest.mark.parametrize("value", [True, False, -1, 1.0, "12", float("inf"), float("nan"), []])
def test_invalid_counts_remain_unavailable(value: object) -> None:
    result = normalize(
        {"input_tokens": 10, "input_tokens_details": {"cached_tokens": value}},
        usage_format="openai_responses",
    )
    assert result["cache_read_tokens"] is None
    assert result["states"]["cache_read_tokens"] == "invalid"


def test_missing_write_counter_does_not_fabricate_ordinary_input() -> None:
    result = normalize(
        {"input_tokens": 100, "output_tokens": 10, "input_tokens_details": {"cached_tokens": 80}},
        usage_format="openai_responses",
    )
    assert result["input_tokens"] == 100
    assert result["cache_write_tokens"] is None
    assert result["ordinary_input_tokens"] is None
    assert result["usage_complete"] is False


def test_openai_write_partitions_are_counted_once() -> None:
    result = normalize(
        {
            "input_tokens": 12000,
            "output_tokens": 10,
            "input_tokens_details": {
                "cached_tokens": 4000,
                "cache_write_tokens": 7000,
                "cache_write_tokens_details": {"ttl_30m_tokens": 3000, "ttl_12h_tokens": 4000},
            },
        },
        usage_format="openai_responses",
    )
    assert result["ordinary_input_tokens"] == 1000
    assert result["cache_write_tokens"] == 7000
    assert result["writes_by_ttl"] == {"30m": 3000, "12h": 4000}
    assert result["write_ttl_complete"] is True
    assert result["unattributed_cache_write_tokens"] == 0


def test_partial_ttl_partition_leaves_unattributed_writes_visible() -> None:
    result = normalize(
        {
            "input_tokens": 12000,
            "output_tokens": 10,
            "input_tokens_details": {
                "cached_tokens": 4000,
                "cache_write_tokens": 7000,
                "cache_write_tokens_details": {"ttl_30m_tokens": 3000},
            },
        },
        usage_format="openai_responses",
    )
    assert result["cache_write_tokens"] == 7000
    assert result["writes_by_ttl"] == {"30m": 3000}
    assert result["unattributed_cache_write_tokens"] == 4000
    assert result["write_ttl_complete"] is False


def test_inconsistent_inclusive_buckets_are_reported_without_clamping() -> None:
    result = normalize(
        {"input_tokens": 10, "input_tokens_details": {"cached_tokens": 9, "cache_write_tokens": 5}},
        usage_format="openai_responses",
    )
    assert result["input_tokens"] == 10
    assert result["cache_read_tokens"] == 9
    assert result["ordinary_input_tokens"] is None
    assert result["states"]["ordinary_input_tokens"] == "invalid"
    assert "inconsistent_input_buckets" in result["warnings"]


def test_anthropic_ttl_partition_does_not_inflate_disjoint_input() -> None:
    result = normalize(
        {
            "input_tokens": 10,
            "output_tokens": 3,
            "cache_read_input_tokens": 20,
            "cache_creation_input_tokens": 30,
            "cache_creation": {"ephemeral_5m_input_tokens": 10, "ephemeral_1h_input_tokens": 20},
        },
        usage_format="anthropic_messages",
    )
    assert result["input_tokens"] == 60
    assert result["writes_by_ttl"] == {"5m": 10, "1h": 20}


def test_native_bedrock_disjoint_input_and_unordered_ttl_details() -> None:
    result = normalize(
        {
            "usage": {
                "inputTokens": 10,
                "outputTokens": 3,
                "totalTokens": 63,
                "cacheReadInputTokens": 20,
                "cacheWriteInputTokens": 30,
                "cacheDetails": [
                    {"ttl": "1h", "inputTokens": 20},
                    {"ttl": "5m", "inputTokens": 10},
                ],
            }
        },
        usage_format="bedrock_converse",
    )
    assert result["input_tokens"] == 60
    assert result["provider_total_tokens"] == 63
    assert result["writes_by_ttl"] == {"1h": 20, "5m": 10}


def test_gemini_candidate_output_stays_separate_from_thought_and_tool_counts() -> None:
    result = normalize(
        {
            "usageMetadata": {
                "promptTokenCount": 100,
                "cachedContentTokenCount": 60,
                "candidatesTokenCount": 10,
                "thoughtsTokenCount": 5,
                "toolUsePromptTokenCount": 20,
                "totalTokenCount": 135,
            }
        },
        usage_format="gemini_generate_content",
    )
    assert result["input_tokens"] == 100
    assert result["output_tokens"] == 10
    assert result["reasoning_output_tokens"] == 5
    assert result["tool_input_tokens"] == 20
    assert result["provider_total_tokens"] == 135
    assert result["cache_write_tokens"] is None


def test_deepseek_hit_and_miss_fields_have_direct_semantics() -> None:
    result = normalize(
        {
            "usage": {
                "prompt_tokens": 100,
                "completion_tokens": 5,
                "prompt_cache_hit_tokens": 80,
                "prompt_cache_miss_tokens": 20,
            }
        },
        usage_format="deepseek_chat",
    )
    assert result["cache_read_tokens"] == 80
    assert result["ordinary_input_tokens"] == 20
    assert result["cache_write_tokens"] is None


def test_anthropic_cumulative_stream_snapshots_replace_instead_of_sum() -> None:
    result = normalize(
        [
            {
                "type": "message_start",
                "message": {
                    "usage": {
                        "input_tokens": 10,
                        "cache_read_input_tokens": 20,
                        "cache_creation_input_tokens": 0,
                        "output_tokens": 2,
                    }
                },
            },
            {"type": "message_delta", "usage": {"output_tokens": 5}},
            {"type": "message_delta", "usage": {"output_tokens": 5}},
            {"type": "message_stop"},
        ],
        usage_format="anthropic_messages",
    )
    assert result["input_tokens"] == 30
    assert result["output_tokens"] == 5
    assert result["stream_complete"] is True
    assert result["usage_complete"] is True


def test_decreasing_stream_snapshot_is_an_anomaly_not_a_silent_maximum() -> None:
    result = normalize(
        [
            {"type": "message_delta", "usage": {"output_tokens": 5}},
            {"type": "message_delta", "usage": {"output_tokens": 2}},
        ],
        usage_format="anthropic_messages",
    )
    assert result["output_tokens"] == 2
    assert result["stream_complete"] is False
    assert any("decreasing_cumulative_counter" in item for item in result["warnings"])


def test_openai_final_usage_chunk_with_empty_choices_is_retained() -> None:
    result = normalize(
        [
            {
                "object": "chat.completion.chunk",
                "choices": [{"finish_reason": "stop"}],
                "usage": None,
            },
            {
                "object": "chat.completion.chunk",
                "choices": [],
                "usage": {
                    "prompt_tokens": 100,
                    "completion_tokens": 5,
                    "prompt_tokens_details": {"cached_tokens": 80, "cache_write_tokens": 0},
                },
            },
        ],
        usage_format="openai_chat",
    )
    assert result["input_tokens"] == 100
    assert result["cache_read_tokens"] == 80
    assert result["usage_complete"] is True


def test_response_incomplete_event_keeps_known_usage_separate_from_outcome() -> None:
    result = normalize(
        {
            "type": "response.incomplete",
            "response": {
                "object": "response",
                "status": "incomplete",
                "usage": {
                    "input_tokens": 10,
                    "output_tokens": 3,
                    "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
                },
            },
        },
        usage_format="openai_responses",
    )
    assert result["terminal"] == "incomplete"
    assert result["output_tokens"] == 3
    assert result["usage_complete"] is True


@pytest.mark.parametrize(
    "payload,format_name",
    [
        (
            {
                "custom_id": "do-not-retain",
                "response": {
                    "status_code": 200,
                    "body": {
                        "usage": {
                            "prompt_tokens": 100,
                            "completion_tokens": 5,
                            "prompt_tokens_details": {"cached_tokens": 80, "cache_write_tokens": 0},
                        }
                    },
                },
            },
            "openai_chat",
        ),
        (
            {
                "custom_id": "do-not-retain",
                "result": {
                    "type": "succeeded",
                    "message": {
                        "usage": {
                            "input_tokens": 20,
                            "output_tokens": 5,
                            "cache_read_input_tokens": 80,
                            "cache_creation_input_tokens": 0,
                        }
                    },
                },
            },
            "anthropic_messages",
        ),
    ],
)
def test_batch_success_envelopes_expose_only_usage(payload: object, format_name: str) -> None:
    result = normalize(payload, usage_format=format_name)
    assert result["input_tokens"] == 100
    assert result["cache_read_tokens"] == 80
    assert "do-not-retain" not in json.dumps(result)


def test_failed_batch_without_usage_is_unavailable() -> None:
    result = normalize(
        {"custom_id": "secret", "result": {"type": "expired"}}, usage_format="anthropic_messages"
    )
    assert result["input_tokens"] is None
    assert result["cache_read_tokens"] is None
    assert result["terminal"] == "expired"


def test_basic_litellm_batch_usage_does_not_fabricate_cache_counters() -> None:
    result = normalize(
        {
            "usage": {"prompt_tokens": 100, "completion_tokens": 5, "total_tokens": 105},
            "request": {"messages": ["secret"]},
        },
        usage_format="litellm",
    )
    assert result["input_tokens"] == 100
    assert result["cache_read_tokens"] is None
    assert result["cache_write_tokens"] is None
    assert result["usage_complete"] is False


def test_ambiguous_input_tokens_never_selects_anthropic_from_provider_name() -> None:
    result = normalize({"usage": {"input_tokens": 100, "output_tokens": 5}}, provider="anthropic")
    assert result["input_tokens"] is None
    assert "unsupported_usage_format" in result["warnings"]


def test_vetted_raw_numeric_envelope_never_contains_content_or_arbitrary_metadata() -> None:
    result = normalize(
        {
            "messages": [{"content": "PROMPT_CANARY"}],
            "api_key": "SECRET_CANARY",
            "usage": {
                "input_tokens": 100,
                "output_tokens": 5,
                "input_tokens_details": {"cached_tokens": 80, "cache_write_tokens": 0},
                "new_token_count": 7,
                "content": "CONTENT_CANARY",
                "request_id": "ID_CANARY",
                "messages": [{"input_tokens": 999}],
            },
            "output": "OUTPUT_CANARY",
        },
        usage_format="openai_responses",
        provenance="synthetic_test",
    )
    serialized = json.dumps(result)
    assert "CANARY" not in serialized
    assert result["raw_usage"]["input_tokens"] == 100
    assert result["unknown_field_count"] == 1
    assert result["unknown_fields"] == []
    assert "new_token_count" not in result["raw_usage"]
    assert "messages" not in result["raw_usage"]


class BrokenObject:
    @property
    def model_fields_set(self) -> object:
        raise RuntimeError("SECRET_CANARY")

    def model_dump(self) -> object:
        raise AssertionError("must not serialize unknown objects")


@pytest.mark.parametrize(
    "payload",
    [
        None,
        12,
        True,
        "secret",
        BrokenObject(),
        {"usage": []},
        {"usage": None},
        {"usage": "secret"},
        [{"unexpected": object()}],
    ],
)
def test_arbitrary_response_shapes_never_raise_or_leak(payload: object) -> None:
    result = normalize(payload, usage_format="openai_responses")
    assert result["input_tokens"] is None
    assert "SECRET_CANARY" not in json.dumps(result)


def test_cycles_and_oversized_streams_are_bounded() -> None:
    cyclic: dict[str, object] = {}
    cyclic["usage"] = cyclic
    assert normalize(cyclic, usage_format="openai_responses")["input_tokens"] is None
    result = normalize(
        [{"type": "message_delta", "usage": {"output_tokens": 2}}] * 1000,
        usage_format="anthropic_messages",
    )
    assert result["output_tokens"] == 2
    assert "stream_snapshot_limit" in result["warnings"]


def test_registry_extends_mapping_without_returning_unsafe_mapper_extras() -> None:
    assert importlib.util.find_spec("cacheopt.usage") is not None, "usage normalizer missing"
    module = importlib.import_module("cacheopt.usage")
    module.add_mapping(
        "synthetic_vendor",
        lambda usage: {
            "input_tokens": usage.get("vendor_input"),
            "cache_read_tokens": usage.get("vendor_read"),
            "cache_write_tokens": 0,
            "output_tokens": 2,
            "unsafe": "SECRET_CANARY",
        },
    )
    result = normalize(
        {"usage": {"vendor_input": 100, "vendor_read": 80, "content": "PROMPT_CANARY"}},
        usage_format="synthetic_vendor",
    )
    assert result["input_tokens"] == 100
    assert result["cache_read_tokens"] == 80
    assert "CANARY" not in json.dumps(result)
    module.register_mapping("synthetic_broken", lambda usage: 1 / 0)
    assert "mapper_failed" in normalize({}, usage_format="synthetic_broken")["warnings"]


def test_unknown_format_retains_vetted_numeric_diagnostics_without_guessing() -> None:
    result = normalize(
        {
            "usage": {
                "input_tokens": 100,
                "output_tokens": 1,
                "new_token_count": 7,
                "content": "SECRET_CANARY",
            }
        },
        usage_format="future_schema",
    )
    assert result["input_tokens"] is None
    assert result["raw_usage"] == {"input_tokens": 100, "output_tokens": 1}
    assert result["unknown_fields"] == []
    assert result["unknown_field_count"] == 1
    assert "CANARY" not in json.dumps(result)


def test_stream_invalid_counter_does_not_turn_into_absent() -> None:
    result = normalize(
        [{"type": "message_delta", "usage": {"output_tokens": False}}],
        usage_format="anthropic_messages",
    )
    assert result["states"]["output_tokens"] == "invalid"


def test_failed_stream_is_not_complete_merely_because_initial_usage_exists() -> None:
    result = normalize(
        [
            {
                "type": "message_start",
                "message": {
                    "usage": {
                        "input_tokens": 10,
                        "cache_read_input_tokens": 0,
                        "cache_creation_input_tokens": 0,
                        "output_tokens": 1,
                    }
                },
            },
            {"type": "error", "error": {"message": "SECRET_CANARY"}},
        ],
        usage_format="anthropic_messages",
    )
    assert result["output_tokens"] == 1
    assert result["terminal"] == "failed"
    assert result["usage_complete"] is False
    assert result["stream_complete"] is False


def test_successful_stream_terminal_status_is_retained() -> None:
    result = normalize(
        {
            "events": [
                {"type": "message_delta", "usage": {"output_tokens": 1}},
                {"type": "message_stop"},
            ]
        },
        usage_format="anthropic_messages",
    )
    assert result["terminal"] == "completed"


def test_bedrock_stream_preserves_ttl_enums_without_retaining_arbitrary_text() -> None:
    result = normalize(
        [
            {
                "metadata": {
                    "usage": {
                        "inputTokens": 10,
                        "outputTokens": 1,
                        "cacheReadInputTokens": 0,
                        "cacheWriteInputTokens": 5,
                        "cacheDetails": [{"ttl": "5m", "inputTokens": 5}],
                    }
                }
            }
        ],
        usage_format="bedrock_converse",
    )
    assert result["writes_by_ttl"] == {"5m": 5}


def test_missing_ttl_partition_is_not_upgraded_to_an_observed_zero() -> None:
    result = normalize(
        {
            "input_tokens": 100,
            "input_tokens_details": {
                "cached_tokens": 0,
                "cache_write_tokens": 20,
                "cache_write_tokens_details": {"ttl_30m_tokens": 20},
            },
        },
        usage_format="openai_responses",
    )
    assert result["write_ttl_complete"] is False
    assert result["unattributed_cache_write_tokens"] == 0


def test_normalized_ordinary_counter_is_validated_instead_of_silently_recomputed() -> None:
    result = normalize(
        {
            "input_tokens": 100,
            "ordinary_input_tokens": 100,
            "cache_read_tokens": 80,
            "cache_write_tokens": 0,
            "output_tokens": 1,
        },
        usage_format="normalized",
    )
    assert result["ordinary_input_tokens"] == 100
    assert "inconsistent_input_buckets" in result["warnings"]
    assert result["usage_complete"] is False


def test_explicit_null_ordinary_is_preserved_in_normalized_schema() -> None:
    result = normalize(
        {
            "input_tokens": 100,
            "ordinary_input_tokens": None,
            "cache_read_tokens": 80,
            "cache_write_tokens": 0,
        },
        usage_format="normalized",
    )
    assert result["ordinary_input_tokens"] is None
    assert result["states"]["ordinary_input_tokens"] == "null"


def test_gemini_four_part_equation_is_checked_without_changing_reported_counts() -> None:
    result = normalize(
        {
            "usageMetadata": {
                "promptTokenCount": 100,
                "cachedContentTokenCount": 60,
                "candidatesTokenCount": 10,
                "thoughtsTokenCount": 5,
                "toolUsePromptTokenCount": 20,
                "totalTokenCount": 120,
            }
        },
        usage_format="gemini_generate_content",
    )
    assert result["provider_total_tokens"] == 120
    assert result["output_tokens"] == 10
    assert "inconsistent_provider_total" in result["warnings"]


def test_deepseek_hit_miss_equation_is_checked_without_inventing_writes() -> None:
    result = normalize(
        {
            "prompt_tokens": 100,
            "completion_tokens": 1,
            "prompt_cache_hit_tokens": 80,
            "prompt_cache_miss_tokens": 30,
        },
        usage_format="deepseek_chat",
    )
    assert result["ordinary_input_tokens"] == 30
    assert result["cache_write_tokens"] is None
    assert "inconsistent_input_buckets" in result["warnings"]


def test_arbitrary_unknown_usage_field_names_never_leak_content() -> None:
    result = normalize(
        {"usage": {"input_tokens": 10, "PRIVATE_PROMPT_CANARY": 7}}, usage_format="openai_responses"
    )
    assert "CANARY" not in json.dumps(result)
    assert result["unknown_field_count"] == 1


def test_auto_does_not_assert_native_openai_presence_from_provider_name() -> None:
    result = normalize(
        {
            "usage": {
                "prompt_tokens": 100,
                "completion_tokens": 1,
                "prompt_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
            }
        },
        provider="openai",
    )
    assert result["usage_format"] == "litellm"
    assert result["states"]["cache_read_tokens"] == "normalized"
    assert result["counter_provenance"]["cache_read_tokens"]["native_presence"] == "unknown"


def test_missing_sdk_presence_metadata_does_not_attest_native_absence() -> None:
    class UnknownSDK:
        input_tokens = 100
        output_tokens = 1

        def model_dump(self) -> object:
            raise AssertionError("unknown serializers must not execute")

    result = normalize(UnknownSDK(), usage_format="openai_responses")
    assert result["input_tokens"] is None
    assert result["counter_provenance"]["input_tokens"]["native_presence"] == "unknown"


def test_snapshot_limit_prevents_finality_claim_even_if_early_stop_was_present() -> None:
    events = [
        {
            "type": "message_start",
            "message": {
                "usage": {
                    "input_tokens": 10,
                    "cache_read_input_tokens": 0,
                    "cache_creation_input_tokens": 0,
                    "output_tokens": 1,
                }
            },
        },
        {"type": "message_stop"},
    ]
    events += [{"type": "message_delta", "usage": {"output_tokens": 2}}] * 1000
    result = normalize(events, usage_format="anthropic_messages")
    assert result["usage_complete"] is False
    assert result["stream_complete"] is False


def test_batch_submission_metadata_has_no_inference_usage() -> None:
    result = normalize({"object": "batch", "status": "completed"}, usage_format="openai_chat")
    assert result["usage_state"] == "absent"
    assert result["input_tokens"] is None


@pytest.mark.parametrize(
    "fields,state",
    [({}, "absent"), ({"cached_tokens": None}, "null"), ({"cached_tokens": 0}, "observed")],
)
def test_installed_openai_sdk_preserves_presence_on_synthetic_constructed_objects(
    fields: dict[str, object],
    state: str,
) -> None:
    sdk = pytest.importorskip("openai.types.responses.response_usage")
    details = sdk.InputTokensDetails.model_construct(**fields)
    usage = sdk.ResponseUsage.model_construct(
        input_tokens=100, output_tokens=1, input_tokens_details=details
    )
    result = normalize(usage, usage_format="openai_responses", provenance="synthetic_test")
    assert result["states"]["cache_read_tokens"] == state
    assert result["provenance"] == "synthetic_test"
    assert result["observation_surface"] == "sdk_fields_set"


def test_installed_sdk_default_dump_does_not_restore_lost_presence() -> None:
    sdk = pytest.importorskip("openai.types.completion_usage")
    details = sdk.PromptTokensDetails.model_construct()
    usage = sdk.CompletionUsage.model_construct(
        prompt_tokens=100, completion_tokens=1, prompt_tokens_details=details
    )
    original = normalize(usage, usage_format="openai_chat")
    lossy = normalize(usage.model_dump(), usage_format="openai_chat")
    assert original["states"]["cache_read_tokens"] == "absent"
    assert lossy["states"]["cache_read_tokens"] == "null"


@pytest.mark.parametrize("wrapped", [False, True])
def test_installed_litellm_usage_zeros_are_only_normalized_observations(wrapped: bool) -> None:
    sdk = pytest.importorskip("litellm.types.utils")
    usage = sdk.Usage(
        prompt_tokens=100,
        completion_tokens=1,
        total_tokens=101,
        cache_read_input_tokens=0,
        cache_creation_input_tokens=0,
    )
    payload = sdk.ModelResponse(usage=usage) if wrapped else usage
    result = normalize(payload, usage_format="litellm_chat", provenance="synthetic_test")
    assert result["input_tokens"] == 100
    assert result["cache_read_tokens"] == 0
    assert result["states"]["cache_read_tokens"] == "normalized"
    assert result["counter_provenance"]["cache_read_tokens"]["native_presence"] == "unknown"


@pytest.mark.parametrize(
    "format_name,payload",
    [
        (
            "litellm_responses",
            {
                "input_tokens": 100,
                "output_tokens": 1,
                "input_tokens_details": {"cached_tokens": 80, "cache_write_tokens": 0},
            },
        ),
        (
            "litellm_messages",
            {
                "input_tokens": 20,
                "output_tokens": 1,
                "cache_read_input_tokens": 80,
                "cache_creation_input_tokens": 0,
            },
        ),
    ],
)
def test_proxy_protocol_mappings_keep_counts_without_attesting_native_presence(
    format_name: str,
    payload: object,
) -> None:
    result = normalize({"usage": payload}, usage_format=format_name)
    assert result["input_tokens"] == 100
    assert result["ordinary_input_tokens"] == 20
    assert result["states"]["cache_read_tokens"] == "normalized"
    assert result["counter_provenance"]["cache_read_tokens"]["native_presence"] == "unknown"


def test_conflicting_usage_after_final_snapshot_is_visible_and_incomplete() -> None:
    result = normalize(
        [
            {
                "type": "message_start",
                "message": {
                    "usage": {
                        "input_tokens": 10,
                        "cache_read_input_tokens": 0,
                        "cache_creation_input_tokens": 0,
                        "output_tokens": 1,
                    }
                },
            },
            {"type": "message_stop"},
            {"type": "message_delta", "usage": {"output_tokens": 2}},
        ],
        usage_format="anthropic_messages",
    )
    assert result["output_tokens"] == 2
    assert "conflicting_final_usage" in result["warnings"]
    assert result["usage_complete"] is False


def test_out_of_order_stream_sequence_is_not_complete_evidence() -> None:
    result = normalize(
        [
            {
                "type": "message_start",
                "sequence_number": 2,
                "message": {
                    "usage": {
                        "input_tokens": 10,
                        "cache_read_input_tokens": 0,
                        "cache_creation_input_tokens": 0,
                        "output_tokens": 1,
                    }
                },
            },
            {"type": "message_delta", "sequence_number": 1, "usage": {"output_tokens": 2}},
            {"type": "message_stop", "sequence_number": 3},
        ],
        usage_format="anthropic_messages",
    )
    assert result["output_tokens"] == 2
    assert "out_of_order_or_duplicate_stream_sequence" in result["warnings"]
    assert result["usage_complete"] is False


def test_raw_numeric_diagnostics_have_a_total_node_budget() -> None:
    branch: object = {"cached_tokens": 1}
    for _ in range(4):
        branch = {
            key: branch
            for key in (
                "input_tokens",
                "output_tokens",
                "cache_read_tokens",
                "cache_write_tokens",
                "total_tokens",
                "cached_tokens",
                "inputTokens",
                "outputTokens",
            )
        }
    result = normalize(
        {
            "input_tokens": 100,
            "output_tokens": 1,
            "input_tokens_details": {
                "cached_tokens": 0,
                "cache_write_tokens": 0,
                "cache_write_tokens_details": branch,
            },
        },
        usage_format="openai_responses",
    )
    assert result["input_tokens"] == 100
    assert len(json.dumps(result["raw_usage"])) < 65536
    assert "raw_usage_truncated" in result["warnings"]
