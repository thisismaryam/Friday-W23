"""The model request (voice/model.py): streamed, and no hidden thinking before the first word."""
from voice.model import request_body

ASK = [{"role": "user", "content": "What's on tomorrow?"}]


def test_the_request_streams():
    body = request_body(ASK, model="qwen3:4b-instruct", reasoning_effort="")
    assert body == {"model": "qwen3:4b-instruct", "messages": ASK, "stream": True}, body


def test_thinking_off_only_when_asked():
    assert request_body(ASK, model="qwen3:8b", reasoning_effort="none")["reasoning_effort"] == "none"
    assert "reasoning_effort" not in request_body(ASK, model="qwen3:4b-instruct", reasoning_effort="")
