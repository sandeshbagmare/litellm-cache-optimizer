"""Dated documentary references, never inferred model or deployment approval.

``rules`` match a reviewed endpoint, but their original model/deployment scope
still requires verification. ``related_rules`` are reference material only.
An unlisted model, endpoint or provider never inherits numerical capabilities.
"""
from __future__ import annotations

import json
from importlib import resources
from typing import Any

_ALIASES = {"gemini": "google", "qwen": "dashscope"}

_ENDPOINT_RULES: dict[str, dict[str, tuple[str, ...]]] = {
    "openai": {
        "chat": ("OPENAI_PREFIX", "OPENAI_KEY_SCOPE", "OPENAI_TTL"),
        "responses": (
            "OPENAI_PREFIX", "OPENAI_MARKERS", "OPENAI_MODES", "OPENAI_KEY_SCOPE",
            "OPENAI_USAGE", "OPENAI_TTL", "APPEND_ONLY_CONTEXT", "TOOL_STABILITY",
        ),
    },
    "anthropic": {
        "messages": (
            "ANTHROPIC_MARKERS", "ANTHROPIC_ORDER", "ANTHROPIC_AUTOMATIC",
            "ANTHROPIC_USAGE", "ANTHROPIC_TTL_ORDER", "OBSERVATION_CUMULATIVE",
        ),
    },
    "google": {
        "generate_content": ("GEMINI_GENERATE_CONTENT", "GEMINI_USAGE"),
        "cached_contents": ("GEMINI_RESOURCE_SCOPE",),
        "interactions": ("GEMINI_INTERACTIONS",),
    },
    "bedrock": {
        "converse": ("BEDROCK_MARKER", "BEDROCK_USAGE", "BEDROCK_CUMULATIVE_MINIMUM"),
    },
    "azure": {
        "chat": ("AZURE_OPTIONS", "AZURE_USAGE"),
        "responses": ("AZURE_OPTIONS",),
    },
    "deepseek": {
        "chat": ("DEEPSEEK_USAGE",),
        "responses": ("DEEPSEEK_CONTROLS", "DEEPSEEK_USAGE"),
    },
    "xai": {
        "chat": ("XAI_KEYS", "XAI_USAGE"),
        "responses": ("XAI_KEYS", "XAI_USAGE"),
    },
    "mistral": {"chat": ("MISTRAL_KEY",)},
    "fireworks": {"chat": ("FIREWORKS_ISOLATION",)},
    "together": {"chat": ("TOGETHER_USAGE",)},
    "litellm": {
        "chat": (
            "LITELLM_INJECTION", "LITELLM_RESPONSE_CACHE", "LITELLM_CALLBACKS",
            "NORMALIZED_COUNTER_PRESENCE", "LITELLM_CALLBACK_EXCLUSIONS",
        ),
    },
}

# Notes establish inventory membership only; capability facts live in the registry.
_INVENTORY_ONLY: dict[str, tuple[str, str]] = {
    "vertex_ai": (
        "https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/context-cache/"
        "context-cache-overview", "R03 G05",
    ),
    "groq": ("https://console.groq.com/docs/prompt-caching", "R05 S12"),
    "zai": ("https://docs.z.ai/guides/capabilities/cache", "R05 S13"),
    "dashscope": (
        "https://www.alibabacloud.com/help/en/model-studio/context-cache", "R05-Qwen Q1",
    ),
    "minimax": ("https://docs.litellm.ai/docs/providers/", "R05 S14; R21 C13"),
    "moonshot": ("https://docs.litellm.ai/docs/providers/", "R05 S14; R21 C13"),
}

def knowledge() -> dict[str, Any]:
    """Read a fresh exact copy of the packaged claims-and-techniques registry."""
    value: object = json.loads(
        resources.files("cacheopt").joinpath("data", "knowledge.json").read_text(encoding="utf-8")
    )
    if not isinstance(value, dict):
        raise ValueError("Packaged knowledge registry must be a JSON object.")
    return value


def capability(
    provider: str, model: str | None = None, endpoint: str = "chat"
) -> dict[str, Any]:
    """Return scoped references, retaining unknown eligibility and numeric limits.

    A matching endpoint is not model approval. No name substring, provider-host
    guess, marketing-family inheritance or cross-protocol translation is used.
    The API lacks deployment/region, so even recognized models are not granted
    unconditional support. ``minimum_tokens`` intentionally stays unavailable:
    the claims registry does not contain an exact deployment-qualified table.
    """
    registry = knowledge()
    canonical = provider.strip().lower()
    canonical = _ALIASES.get(canonical, canonical)
    endpoints = _ENDPOINT_RULES.get(canonical, {})
    selected = set(endpoints.get(endpoint, ()))
    model_status = "unspecified" if model is None else "unknown"
    provider_status = (
        "documented" if canonical in _ENDPOINT_RULES
        else "inventory_only" if canonical in _INVENTORY_ONLY
        else "unknown"
    )
    available = [
        {**claim, "registry_claim": True}
        for claim in registry["claims"] if claim["provider"] == canonical
    ]
    rules: list[dict[str, Any]] = []
    related: list[dict[str, Any]] = []
    for rule in available:
        matches = rule["id"] in selected
        rule["applicability"] = (
            "requires_scope_verification" if matches else "reference_only"
        )
        (rules if matches else related).append(rule)
    sources: list[dict[str, Any]] = []
    if provider_status == "inventory_only":
        url, locator = _INVENTORY_ONLY[canonical]
        sources.append({
            "url": url, "locator": locator, "purpose": "inventory_reference",
            "as_of": "2026-11-29", "scope": "provider inventory only", "confidence": "high",
        })
    for rule in available:
        for source in rule["sources"]:
            if source not in sources:
                sources.append(dict(source))
    endpoint_status = "documented" if endpoint in endpoints else "unknown"
    return {
        "schema_version": 1, "as_of": registry["as_of"],
        "provider": provider, "canonical_provider": canonical,
        "model": model, "endpoint": endpoint,
        "provider_status": provider_status, "model_status": model_status,
        "endpoint_status": endpoint_status,
        "status": (
            "documented_reference" if rules and model_status != "unknown" else "unknown"
        ),
        "known_endpoints": list(endpoints),
        "cache_support": None, "minimum_tokens": None, "live_verified": False,
        "rules": rules, "related_rules": related, "sources": sources,
        "limitations": [
            "Scoped documentation is reference material, not approval to add provider controls.",
            "Unknown model/endpoint/deployment eligibility and numeric limits remain unknown.",
            "Native provider support does not establish installed LiteLLM or wrapper forwarding.",
            "No provider calls, actual cache hits, prices or performance are verified here.",
        ],
    }
