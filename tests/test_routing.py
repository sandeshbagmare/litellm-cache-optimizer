"""Static routing evidence and final-boundary verification, without provider calls."""
from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

import pytest


def routing() -> Any:
    return importlib.import_module("cacheopt.routing")


def test_python_aliases_are_inventory_not_target_execution(tmp_path: Path) -> None:
    marker = tmp_path / "executed"
    (tmp_path / "client.py").write_text(
        "from litellm import completion as ask\n"
        f"open({str(marker)!r}, 'w').write('executed')\n"
        "ask(model='anthropic/verified-model', api_key='SECRET_CANARY')\n",
        encoding="utf-8",
    )
    result = routing().detect_configuration(tmp_path)
    row = result["configurations"][0]
    assert (row["provider"], row["model"], row["kind"]) == (
        "anthropic", "anthropic/verified-model", "litellm_call"
    )
    assert row["status"] == "source_observed"
    assert row["line"] == 3
    assert not marker.exists()
    assert "SECRET_CANARY" not in json.dumps(result)


def test_dynamic_environment_and_wrappers_stay_unresolved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MODEL_SECRET", "anthropic/SECRET_CANARY")
    (tmp_path / "app.py").write_text(
        "import os\nimport litellm as ll\n"
        "def wrapper(model, **kwargs):\n"
        "    return ll.completion(model=os.environ['MODEL_SECRET'], **kwargs)\n",
        encoding="utf-8",
    )
    row = routing().detect_configuration(tmp_path)["configurations"][0]
    assert row["provider"] is None
    assert row["model"] is None
    assert row["status"] == "unresolved"
    assert {"model", "kwargs_unpacking", "wrapper_forwarding"} <= set(row["unresolved"])
    assert "SECRET_CANARY" not in json.dumps(row)


def test_yaml_deployments_keep_aliases_and_unknown_custom_routes(tmp_path: Path) -> None:
    (tmp_path / "config.yaml").write_text(
        "model_list:\n"
        "  - model_name: friendly-alias\n"
        "    litellm_params:\n"
        "      model: anthropic/verified-model\n"
        "      api_key: SECRET_CANARY\n"
        "  - model_name: private-alias\n"
        "    litellm_params:\n"
        "      model: private-cloud/model-id\n"
        "      custom_llm_provider: private-cloud\n"
        "      api_base: https://user:SECRET_CANARY@example.test/private?key=SECRET_CANARY\n",
        encoding="utf-8",
    )
    result = routing().detect_configuration(tmp_path)
    first, second = result["configurations"]
    assert first["model_alias"] == "friendly-alias"
    assert first["provider"] == "anthropic"
    assert second["provider"] == "private-cloud"
    assert second["status"] == "unresolved"
    assert second["api_base_present"] is True
    custom = next(r for r in result["provider_catalogue"] if r["provider_id"] == "private-cloud")
    assert custom["native_protocol"] is None
    assert custom["integration_status"] == "unknown"
    assert custom["supported_endpoints"] is None
    assert "SECRET_CANARY" not in json.dumps(result)


def test_yaml_runtime_models_and_non_litellm_text_are_not_guessed(tmp_path: Path) -> None:
    (tmp_path / "config.yml").write_text(
        "description: anthropic/example\nmodel_list:\n"
        "  - model_name: dynamic\n    litellm_params:\n"
        "      model: os.environ/MODEL_ID\n",
        encoding="utf-8",
    )
    (tmp_path / "arbitrary.py").write_text("description = 'openai/not-a-route'\n")
    rows = routing().detect_configuration(tmp_path)["configurations"]
    assert len(rows) == 1
    assert rows[0]["provider"] is None
    assert rows[0]["model"] is None
    assert rows[0]["status"] == "unresolved"


def test_native_sdk_base_override_never_proves_hosted_provider(tmp_path: Path) -> None:
    (tmp_path / "native.py").write_text(
        "from openai import OpenAI as Client\n"
        "client = Client(base_url='https://example.test/v1', api_key='SECRET_CANARY')\n"
        "client.chat.completions.create(model='configured-alias', messages=[])\n",
        encoding="utf-8",
    )
    rows = routing().detect_configuration(tmp_path)["configurations"]
    assert rows[0]["kind"] == "native_client"
    assert rows[0]["provider"] is None
    assert rows[0]["protocol"] == "openai_compatible"
    assert rows[0]["api_base_present"] is True
    assert "endpoint_override" in rows[0]["unresolved"]


def test_parse_failures_and_excluded_directories_are_reported_safely(tmp_path: Path) -> None:
    (tmp_path / "bad.py").write_text("def SECRET_CANARY(\n")
    (tmp_path / ".env").write_text("API_KEY=SECRET_CANARY")
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "hidden.py").write_text("import litellm\n")
    result = routing().detect_configuration(tmp_path)
    assert result["configurations"] == []
    assert result["files"] == [{"path": "bad.py", "status": "parse_error"}]
    assert "SECRET_CANARY" not in json.dumps(result)


def test_missing_root_is_actionable(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="directory"):
        routing().detect_configuration(tmp_path / "missing")


def test_installed_enum_is_parsed_without_importing_package(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    package = tmp_path / "installed"
    source = package / "litellm" / "types" / "utils.py"
    source.parent.mkdir(parents=True)
    source.write_text(
        "raise RuntimeError('must not execute')\n"
        "class LlmProviders(str, Enum):\n"
        "    CUSTOM = 'json-only-route'\n"
        "    NONCHAT = 'vector_store'\n"
        "    DYNAMIC = make_name()\n",
        encoding="utf-8",
    )

    class Distribution:
        version = "fixture-version"

        def locate_file(self, path: str) -> Path:
            return package / path

    module = routing()
    monkeypatch.setattr(module.metadata, "distribution", lambda name: Distribution())
    result = module.detect_configuration(tmp_path / "installed")
    assert result["installed_litellm"]["version"] == "fixture-version"
    row = next(r for r in result["provider_catalogue"] if r["provider_id"] == "vector_store")
    assert row["integration_status"] == "unknown"
    assert row["native_protocol"] is None
    assert row["sources"][0]["sha256"]
    assert "dynamic_enum_members" in result["installed_litellm"]["limitations"]


def test_installed_json_only_identifiers_are_inventoried_without_endpoint_guesses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "litellm" / "llms" / "openai_like" / "providers.json"
    source.parent.mkdir(parents=True)
    source.write_text(json.dumps({"json_only": {
        "base_url": "https://SECRET_CANARY@example.test", "api_key_env": "SECRET_CANARY"
    }}))

    class Distribution:
        version = "fixture-version"

        def locate_file(self, path: str) -> Path:
            return tmp_path / path

    module = routing()
    monkeypatch.setattr(module.metadata, "distribution", lambda name: Distribution())
    result = module.detect_configuration(tmp_path)
    row = next(r for r in result["provider_catalogue"] if r["provider_id"] == "json_only")
    assert row["inventory_sources"] == ["installed_openai_like_registry"]
    assert row["native_protocol"] is None
    assert row["sources"][0]["sha256"]
    assert "SECRET_CANARY" not in json.dumps(result)


def test_router_model_list_and_custom_provider_registration_are_literal_only(tmp_path: Path) -> None:
    (tmp_path / "router.py").write_text(
        "import litellm as ll\n"
        "ll.custom_provider_map = [{'provider': 'private-handler', 'custom_handler': make_handler()}]\n"
        "router = ll.Router(model_list=[{'model_name': 'route-a', 'litellm_params': "
        "{'model': 'bedrock/verified-model'}}])\n"
    )
    rows = routing().detect_configuration(tmp_path)["configurations"]
    assert [(r["kind"], r["provider"]) for r in rows] == [
        ("custom_provider_registry", "private-handler"), ("litellm_router", "bedrock")
    ]
    assert rows[0]["status"] == "unresolved"
    assert rows[1]["model_alias"] == "route-a"


def test_litellm_endpoint_override_requires_runtime_route_verification(tmp_path: Path) -> None:
    (tmp_path / "client.py").write_text(
        "import litellm\nlitellm.completion(model='openai/alias', api_base='https://custom.test')\n"
    )
    row = routing().detect_configuration(tmp_path)["configurations"][0]
    assert row["provider"] == "openai"
    assert row["status"] == "unresolved"
    assert "endpoint_override" in row["unresolved"]


def test_unrelated_attribute_call_is_not_a_litellm_completion(tmp_path: Path) -> None:
    (tmp_path / "unrelated.py").write_text(
        "import litellm\nlitellm.unrelated.completion(model='openai/not-a-route')\n"
    )
    assert routing().detect_configuration(tmp_path)["configurations"] == []


def test_yaml_nested_metadata_does_not_supply_deployment_model(tmp_path: Path) -> None:
    (tmp_path / "config.yaml").write_text(
        "model_list:\n  - model_name: alias\n    litellm_params:\n"
        "      metadata:\n        model: openai/not-the-route\n"
        "      model: anthropic/actual-route\n"
    )
    row = routing().detect_configuration(tmp_path)["configurations"][0]
    assert row["model"] == "anthropic/actual-route"
    assert row["provider"] == "anthropic"


def test_shadowed_imports_do_not_become_provider_calls(tmp_path: Path) -> None:
    (tmp_path / "shadow.py").write_text(
        "from litellm import completion\n"
        "def completion(**kwargs):\n    return kwargs\n"
        "completion(model='openai/not-a-route')\n"
    )
    assert routing().detect_configuration(tmp_path)["configurations"] == []


@pytest.mark.parametrize("binding", [
    "completion: object = lambda **kw: kw\ncompletion(model='openai/not-a-route')\n",
    "for completion in [lambda **kw: kw]:\n    completion(model='openai/not-a-route')\n",
])
def test_annotated_and_loop_bindings_shadow_imports(tmp_path: Path, binding: str) -> None:
    (tmp_path / "binding.py").write_text("from litellm import completion\n" + binding)
    assert routing().detect_configuration(tmp_path)["configurations"] == []


def test_branch_dependent_alias_does_not_prove_a_route(tmp_path: Path) -> None:
    (tmp_path / "conditional.py").write_text(
        "if runtime_setting:\n    import unrelated as ll\n"
        "else:\n    import litellm as ll\n"
        "ll.completion(model='openai/not-a-proven-route')\n"
    )
    assert routing().detect_configuration(tmp_path)["configurations"] == []


@pytest.mark.parametrize("text", [
    "documentation: |\n  model_list:\n    - model_name: example\n"
    "      litellm_params:\n        model: anthropic/not-a-route\n",
    "model_list:\n  - model_name: example\n    metadata:\n"
    "      litellm_params:\n        model: anthropic/not-a-route\n",
])
def test_yaml_examples_and_nested_params_do_not_prove_routes(tmp_path: Path, text: str) -> None:
    (tmp_path / "config.yaml").write_text(text)
    rows = routing().detect_configuration(tmp_path)["configurations"]
    assert all(row["provider"] is None and row["status"] == "unresolved" for row in rows)


def test_callback_and_proxy_guides_declare_different_transport_scopes() -> None:
    callback = routing().integration_guide("anthropic")
    proxy = routing().integration_guide("anthropic", "proxy")
    assert callback["mode"] == "callback"
    assert callback["scope"] == "existing_litellm_python_runtime"
    assert "callbacks.append" in callback["template"]
    assert proxy["scope"] == "client_to_existing_litellm_proxy"
    assert "base_url=" in proxy["template"]
    assert proxy["client_protocol"] == "openai_compatible"
    assert proxy["native_protocol"] == "anthropic_messages"
    assert proxy["configuration_paths"] == [
        "model_list[].model_name", "model_list[].litellm_params.model", "general_settings.master_key"
    ]
    assert all(source["retrieved_at"] == "2026-11-29" for source in proxy["sources"])


@pytest.mark.parametrize("provider", ["unknown-private", "copilot", "claude-code"])
def test_unsourced_client_configuration_paths_have_no_invented_recipe(provider: str) -> None:
    guide = routing().integration_guide(provider, "proxy")
    assert guide["status"] == "unknown"
    assert guide["configuration_paths"] == []
    assert guide["template"] is None
    assert guide["native_protocol"] is None


def test_claude_style_is_a_protocol_guide_and_never_a_config_rewrite() -> None:
    guide = routing().integration_guide("anthropic", "messages")
    assert guide["scope"] == "messages_client_to_existing_litellm_proxy"
    assert guide["client_protocol"] == "anthropic_messages"
    assert guide["configuration_paths"] == []
    assert guide["template"] is None
    assert any("Responses" in limitation for limitation in guide["limitations"])


def test_unknown_guide_mode_is_actionable() -> None:
    with pytest.raises(ValueError, match="mode"):
        routing().integration_guide("openai", "blind-rewrite")


def native_observation() -> dict[str, Any]:
    return {
        "resolved_provider": "anthropic", "resolved_model": "verified-model",
        "protocol": "anthropic_messages", "endpoint": "messages",
        "routing_verified": True, "observation_level": "attempt",
        "usage": {
            "cache_read_tokens": 0, "states": {"cache_read_tokens": "observed"},
            "counter_provenance": {"cache_read_tokens": {
                "native_presence": "mapping", "source_path": "cache_read_input_tokens"
            }},
        },
    }


def test_final_native_zero_verifies_evidence_but_does_not_claim_cache_hit() -> None:
    result = routing().verify_observation(
        native_observation(), provider="anthropic", model="verified-model",
        protocol="anthropic_messages", endpoint="messages",
    )
    assert result["status"] == "verified"
    assert result["cache_hit"] is False
    assert all(check["status"] == "verified" for check in result["checks"].values())


@pytest.mark.parametrize("field", ["resolved_provider", "resolved_model", "protocol", "endpoint",
                                  "routing_verified", "observation_level"])
def test_missing_final_route_evidence_is_inconclusive(field: str) -> None:
    observation = native_observation()
    del observation[field]
    assert routing().verify_observation(observation)["status"] == "inconclusive"


@pytest.mark.parametrize("counter", [None, -1, True, "0", float("nan")])
def test_invalid_native_cache_counters_do_not_verify(counter: object) -> None:
    observation = native_observation()
    observation["usage"]["cache_read_tokens"] = counter
    assert routing().verify_observation(observation)["status"] == "inconclusive"


def test_normalized_only_zero_is_not_native_evidence() -> None:
    observation = native_observation()
    observation["usage"]["states"]["cache_read_tokens"] = "normalized"
    observation["usage"]["counter_provenance"]["cache_read_tokens"]["native_presence"] = "unknown"
    assert routing().verify_observation(observation)["status"] == "inconclusive"


def test_native_usage_normalizer_envelope_is_accepted() -> None:
    from cacheopt.usage import normalize_usage

    observation = native_observation()
    observation["usage"] = normalize_usage({"usage": {
        "input_tokens": 8, "output_tokens": 1, "cache_read_input_tokens": 4,
        "cache_creation_input_tokens": 0,
    }}, provider="anthropic", usage_format="anthropic_messages", provenance="native")
    result = routing().verify_observation(observation)
    assert result["status"] == "verified"
    assert result["cache_hit"] is True


def test_write_only_usage_does_not_turn_invalid_read_into_cache_hit() -> None:
    observation = native_observation()
    observation["usage"]["cache_read_tokens"] = True
    observation["usage"]["cache_write_tokens"] = 1
    observation["usage"]["states"]["cache_write_tokens"] = "observed"
    observation["usage"]["counter_provenance"]["cache_write_tokens"] = {
        "native_presence": "sdk_fields_set", "source_path": "cache_creation_input_tokens"
    }
    result = routing().verify_observation(observation)
    assert result["cache_hit"] is None


def test_explicitly_synthetic_observation_does_not_verify_a_live_route() -> None:
    observation = native_observation()
    observation["capture_surface"] = "synthetic"
    assert routing().verify_observation(observation)["status"] == "inconclusive"


@pytest.mark.parametrize("provenance", ["synthetic", "synthetic_test", "fixture", "simulation"])
def test_usage_provenance_cannot_disguise_synthetic_route_evidence(provenance: str) -> None:
    observation = native_observation()
    observation["usage"]["provenance"] = provenance
    assert routing().verify_observation(observation)["status"] == "inconclusive"


def test_simulation_origin_cannot_disguise_synthetic_route_evidence() -> None:
    observation = native_observation()
    observation["origin"] = "simulation"
    assert routing().verify_observation(observation)["status"] == "inconclusive"


def test_expected_provider_model_and_protocol_mismatches_fail() -> None:
    result = routing().verify_observation(
        native_observation(), provider="openai", model="other-model", protocol="openai_responses"
    )
    assert result["status"] == "failed"
    assert result["checks"]["provider"]["status"] == "failed"
    assert result["checks"]["model"]["status"] == "failed"
    assert result["checks"]["protocol"]["status"] == "failed"


def test_observation_verifier_does_not_echo_arbitrary_values() -> None:
    observation = native_observation()
    observation["resolved_model"] = "https://user:SECRET_CANARY@host/model?key=secret"
    observation["prompt"] = "SECRET_CANARY"
    result = routing().verify_observation(observation)
    assert result["status"] == "inconclusive"
    assert "SECRET_CANARY" not in json.dumps(result)


@pytest.mark.parametrize("value", [None, [], "bad", 123])
def test_malformed_observation_is_inconclusive(value: object) -> None:
    assert routing().verify_observation(value)["status"] == "inconclusive"
