"""Gemini client wrapper (Layer 4).

Isolated so it can be mocked in verification and configured via env.
"""

from __future__ import annotations

from typing import Any

from app.core.config import settings


class GeminiNotConfiguredError(RuntimeError):
    pass


def get_gemini_client():
    if not settings.gemini_api_key:
        raise GeminiNotConfiguredError("Gemini API key is not configured.")
    from google import genai  # imported lazily
    return genai.Client(api_key=settings.gemini_api_key)


def build_generate_config(
    *,
    tool_declarations: list[dict],
    system_instruction: str,
    thinking_level: str = "LOW",
) -> Any:
    from google.genai import types

    config_kwargs: dict[str, Any] = {
        "system_instruction": system_instruction,
        "tools": [types.Tool(function_declarations=tool_declarations)],
    }
    try:
        config_kwargs["thinking_config"] = types.ThinkingConfig(thinking_level=thinking_level)
    except Exception:
        # Compatibility fallback: omit thinking_config if the SDK/model rejects it.
        pass
    return types.GenerateContentConfig(**config_kwargs)


def generate_content(*, client: Any, model: str, contents: list[Any], config: Any):
    return client.models.generate_content(model=model, contents=contents, config=config)


def generate_content_stream(*, client: Any, model: str, contents: list[Any], config: Any):
    """Return Gemini native streaming iterator (sync iterator of chunks)."""
    return client.models.generate_content_stream(model=model, contents=contents, config=config)
