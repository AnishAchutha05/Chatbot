import json

import pytest

from app.streaming.sse import format_sse


def test_format_sse():
    out = format_sse("token", {"type": "token", "content": "hi"})
    assert out.startswith("event: token\n")
    assert "data: " in out
    assert out.endswith("\n\n")
    payload = json.loads(out.split("data: ", 1)[1].strip())
    assert payload["content"] == "hi"
