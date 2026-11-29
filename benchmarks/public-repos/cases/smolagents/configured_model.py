"""Configuration-only candidate for the pinned smolagents benchmark.

The existing upstream LiteLLMModel forwards this native LiteLLM option. No
upstream source change or prompt rewrite is required. Recheck the linked source
before using this option against a different route or SDK release.
Source (retrieved 2026-11-29):
https://docs.litellm.ai/docs/tutorials/prompt_caching
"""

from typing import Any

from smolagents import LiteLLMModel


def build_model(api_base: str, *, cache_system: bool) -> LiteLLMModel:
    """Build a real upstream model; benchmark credentials are loopback-only."""
    kwargs: dict[str, Any] = {}
    if cache_system:
        kwargs["cache_control_injection_points"] = [{"location": "message", "role": "system"}]
    return LiteLLMModel(
        model_id="anthropic/claude-sonnet-4-5-20250929",
        api_base=api_base,
        api_key="offline-loopback-placeholder",
        max_tokens=256,
        temperature=0,
        **kwargs,
    )
