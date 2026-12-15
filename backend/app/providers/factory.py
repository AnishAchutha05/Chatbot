from __future__ import annotations

from app.core.exceptions import ConfigurationError
from app.providers.anthropic_provider import AnthropicProvider
from app.providers.base import ProviderAdapter
from app.providers.gemini_provider import GeminiProvider
from app.providers.openai_provider import OpenAIProvider
from app.providers.openrouter_provider import OpenRouterProvider
from app.schemas.common import ProviderName


_PROVIDERS: dict[ProviderName, ProviderAdapter] = {
    "openai": OpenAIProvider(),
    "gemini": GeminiProvider(),
    "anthropic": AnthropicProvider(),
    "openrouter": OpenRouterProvider(),
}

PROVIDER_DISPLAY_NAMES: dict[ProviderName, str] = {
    "openai": "OpenAI",
    "gemini": "Google Gemini",
    "anthropic": "Anthropic Claude",
    "openrouter": "OpenRouter",
}


def get_provider(provider: ProviderName) -> ProviderAdapter:
    try:
        return _PROVIDERS[provider]
    except KeyError as e:
        raise ConfigurationError(f"Unsupported provider '{provider}'.") from e


def list_provider_ids() -> list[ProviderName]:
    return list(_PROVIDERS.keys())
