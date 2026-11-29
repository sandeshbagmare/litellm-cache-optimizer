"""Scope-preserving capability views must never grant model-family capabilities."""
from __future__ import annotations

import json
from importlib import resources
from pathlib import Path

import pytest

from cacheopt import capabilities


def test_knowledge_keeps_the_complete_source_registry_and_isolation() -> None:
    expected = json.loads(
        (Path(__file__).resolve().parents[1] / "knowledge" / "claims.json").read_text(
            encoding="utf-8"
        )
    )
    actual = capabilities.knowledge()
    assert actual == expected
    assert len(actual["claims"]) == 58
    assert len(actual["techniques"]) == 28
    actual["claims"].clear()
    assert len(capabilities.knowledge()["claims"]) == 58


def test_packaged_registry_is_the_exact_source_copy() -> None:
    original = Path(__file__).resolve().parents[1] / "knowledge" / "claims.json"
    packaged = resources.files("cacheopt").joinpath("data", "knowledge.json")
    assert packaged.read_bytes() == original.read_bytes()


@pytest.mark.parametrize("provider", ["unknown", "my-openai-proxy", "not-anthropic", ""])
def test_unreviewed_provider_names_do_not_gain_capabilities(provider: str) -> None:
    result = capabilities.capability(provider, "gpt-5.6", "responses")
    assert result["provider_status"] == "unknown"
    assert result["status"] == "unknown"
    assert result["rules"] == []
    assert result["minimum_tokens"] is None
    assert result["cache_support"] is None
    assert result["sources"] == []


@pytest.mark.parametrize(
    ("provider", "endpoint", "expected"),
    [
        ("openai", "responses", "OPENAI_USAGE"),
        ("openai", "chat", "OPENAI_TTL"),
        ("anthropic", "messages", "ANTHROPIC_MARKERS"),
        ("google", "generate_content", "GEMINI_USAGE"),
        ("gemini", "interactions", "GEMINI_INTERACTIONS"),
        ("bedrock", "converse", "BEDROCK_MARKER"),
        ("azure", "chat", "AZURE_USAGE"),
        ("deepseek", "responses", "DEEPSEEK_CONTROLS"),
        ("xai", "chat", "XAI_KEYS"),
        ("mistral", "chat", "MISTRAL_KEY"),
        ("fireworks", "chat", "FIREWORKS_ISOLATION"),
        ("together", "chat", "TOGETHER_USAGE"),
        ("litellm", "chat", "LITELLM_INJECTION"),
    ],
)
def test_known_endpoint_exposes_original_scoped_claims(
    provider: str, endpoint: str, expected: str
) -> None:
    result = capabilities.capability(provider, endpoint=endpoint)
    assert result["provider_status"] == "documented"
    assert result["endpoint_status"] == "documented"
    rule = next(rule for rule in result["rules"] if rule["id"] == expected)
    original = next(c for c in capabilities.knowledge()["claims"] if c["id"] == expected)
    assert all(rule[key] == value for key, value in original.items())
    assert rule["registry_claim"] is True
    assert rule["applicability"] == "requires_scope_verification"
    assert result["live_verified"] is False


@pytest.mark.parametrize(
    ("provider", "wrong_endpoint", "excluded"),
    [
        ("anthropic", "chat", "ANTHROPIC_MARKERS"),
        ("bedrock", "responses", "BEDROCK_MARKER"),
        ("google", "chat", "GEMINI_GENERATE_CONTENT"),
        ("google", "interactions", "GEMINI_GENERATE_CONTENT"),
        ("deepseek", "chat", "DEEPSEEK_CONTROLS"),
        ("openai", "chat", "OPENAI_MARKERS"),
        ("vertex_ai", "generate_content", "GEMINI_GENERATE_CONTENT"),
    ],
)
def test_native_protocol_scopes_are_not_inherited(
    provider: str, wrong_endpoint: str, excluded: str
) -> None:
    result = capabilities.capability(provider, endpoint=wrong_endpoint)
    assert excluded not in [rule["id"] for rule in result["rules"]]


@pytest.mark.parametrize("model", ["gpt-999", "claude-made-up", "qwen4-unlisted", ""])
def test_unknown_models_do_not_inherit_numeric_floors_or_support(model: str) -> None:
    result = capabilities.capability("openai", model, "responses")
    assert result["model_status"] == "unknown"
    assert result["status"] == "unknown"
    assert result["minimum_tokens"] is None
    assert result["cache_support"] is None
    assert result["model"] == model


def test_unknown_endpoint_preserves_references_without_applying_them() -> None:
    result = capabilities.capability("openai", endpoint="completely_unknown")
    assert result["endpoint_status"] == "unknown"
    assert result["status"] == "unknown"
    assert result["rules"] == []
    assert "OPENAI_PREFIX" in [rule["id"] for rule in result["related_rules"]]
    assert result["minimum_tokens"] is None


@pytest.mark.parametrize(
    "provider", ["vertex_ai", "groq", "zai", "dashscope", "qwen", "minimax", "moonshot"]
)
def test_note_only_provider_inventory_never_emits_independent_capability_facts(provider: str) -> None:
    endpoint = "generate_content" if provider == "vertex_ai" else "chat"
    result = capabilities.capability(provider, "qwen4-max", endpoint)
    assert result["provider_status"] == "inventory_only"
    assert result["status"] == "unknown"
    assert result["endpoint_status"] == "unknown"
    assert result["model_status"] == "unknown"
    assert result["known_endpoints"] == []
    assert result["cache_support"] is None
    assert result["rules"] == []
    assert result["related_rules"] == []
    assert result["sources"]
    for source in result["sources"]:
        assert source["url"].startswith("https://")
        assert source["purpose"] == "inventory_reference"
        assert source["as_of"] == "2026-11-29"
        assert "assertion" not in source


@pytest.mark.parametrize("endpoint", ["responses", "chat"])
def test_qwen_model_names_do_not_create_nonregistry_capability_rules(endpoint: str) -> None:
    for model in ("qwen4-max", "qwen4-max-custom"):
        result = capabilities.capability("dashscope", model, endpoint)
        assert result["rules"] == []
        assert result["related_rules"] == []
        assert result["minimum_tokens"] is None
        assert result["model_status"] == "unknown"


def test_every_emitted_rule_is_derived_from_the_authoritative_claim_registry() -> None:
    registry = {rule["id"]: rule for rule in capabilities.knowledge()["claims"]}
    for provider in {rule["provider"] for rule in registry.values()} | {"groq", "dashscope"}:
        result = capabilities.capability(provider)
        for endpoint in ["chat", *result["known_endpoints"]]:
            scoped = capabilities.capability(provider, endpoint=endpoint)
            for rule in scoped["rules"] + scoped["related_rules"]:
                original = registry[rule["id"]]
                assert all(rule[key] == value for key, value in original.items())
                assert rule["registry_claim"] is True


def test_mutating_a_capability_does_not_poison_later_callers() -> None:
    first = capabilities.capability("openai", endpoint="responses")
    first["rules"][0]["sources"].clear()
    first["known_endpoints"].clear()
    later = capabilities.capability("openai", endpoint="responses")
    assert later["rules"][0]["sources"]
    assert "responses" in later["known_endpoints"]


def test_registry_refresh_does_not_redate_inventory_source_references(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    refreshed = capabilities.knowledge()
    refreshed["as_of"] = "2027-01-01"
    monkeypatch.setattr(capabilities, "knowledge", lambda: refreshed)
    result = capabilities.capability("groq")
    assert result["as_of"] == "2027-01-01"
    assert result["sources"][0]["as_of"] == "2026-11-29"
