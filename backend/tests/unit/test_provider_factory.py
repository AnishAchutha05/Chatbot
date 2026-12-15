import pytest

from app.core.exceptions import ConfigurationError
from app.providers.factory import get_provider, list_provider_ids


def test_list_provider_ids():
    ids = list_provider_ids()
    assert ids == ["openai", "gemini", "anthropic", "openrouter"]


def test_get_provider_returns_adapter():
    p = get_provider("openai")
    assert p.provider_id == "openai"


def test_get_provider_unknown():
    with pytest.raises(ConfigurationError):
        get_provider("unknown")  # type: ignore[arg-type]
