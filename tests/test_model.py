"""The model request (voice/model.py): streamed, and no hidden thinking before the first word."""
import json

from voice.model import request_body

ASK = [{"role": "user", "content": "What's on tomorrow?"}]


def test_the_request_streams():
    body = request_body(ASK, model="qwen3:4b-instruct", reasoning_effort="")
    assert body == {"model": "qwen3:4b-instruct", "messages": ASK, "stream": True}, body


def test_thinking_off_only_when_asked():
    assert request_body(ASK, model="qwen3:8b", reasoning_effort="none")["reasoning_effort"] == "none"
    assert "reasoning_effort" not in request_body(ASK, model="qwen3:4b-instruct", reasoning_effort="")


def test_model_call_streams_from_the_configured_endpoint(monkeypatch):
    from voice.model import model_pieces

    calls = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def raise_for_status(self):
            pass

        def iter_lines(self):
            yield b'data: {"choices":[{"delta":{"content":"Hello"}}]}'
            yield b"data: [DONE]"

    def post(session, url, **kwargs):
        calls["url"] = url
        calls.update(kwargs)
        return Response()

    monkeypatch.setattr("requests.Session.post", post)
    monkeypatch.setenv("GROQ_API_KEY", "test-token")

    assert list(model_pieces(ASK, "https://api.groq.com/openai/v1", "openai/gpt-oss-120b")) == ["Hello"]
    assert calls["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert calls["headers"] == {"Authorization": "Bearer test-token"}
    assert calls["stream"] is True
    assert calls["json"]["model"] == "openai/gpt-oss-120b"


def test_gpt_oss_defaults_to_low_reasoning():
    from voice.model import effort_for

    assert effort_for("openai/gpt-oss-120b", "") == "low"
    assert effort_for("openai/gpt-oss-120b", "high") == "high"
    assert effort_for("qwen3:8b", "") == ""
