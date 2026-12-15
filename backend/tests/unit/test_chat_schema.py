import pytest
from pydantic import ValidationError

from app.schemas.chat import ChatRequest


def test_chat_request_defaults():
    req = ChatRequest(message="hi", provider="openai", model="gpt-4o")
    assert req.options.web_search is False
    assert req.conversation_id is None


def test_chat_request_rejects_empty_message():
    with pytest.raises(ValidationError):
        ChatRequest(message="", provider="openai", model="gpt-4o")


def test_chat_request_rejects_bad_provider():
    with pytest.raises(ValidationError):
        ChatRequest(message="hi", provider="nope", model="x")  # type: ignore[arg-type]
