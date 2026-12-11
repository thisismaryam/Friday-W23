"""FRIDAY's brain for the voice loop: the same chat request as week 20, with "stream": true."""
import json
import os

from dotenv import load_dotenv

load_dotenv()

# Set FRIDAY_BASE_URL and FRIDAY_MODEL in .env to switch compatible providers, such as Ollama.
BASE_URL = os.environ.get("FRIDAY_BASE_URL", "https://api.groq.com/openai/v1")
MODEL = os.environ.get("FRIDAY_MODEL", "openai/gpt-oss-120b")
# Using a model that can switch thinking off (Ollama's qwen3:8b, for one)? Set FRIDAY_REASONING_EFFORT=none and the
# request asks for no thinking. Left empty, the request doesn't send the field, which some cloud models refuse.
REASONING_EFFORT = os.environ.get("FRIDAY_REASONING_EFFORT", "")
_session = None


def effort_for(model, reasoning_effort):
    """gpt-oss thinks at "medium" unless told otherwise, which delays the first word: ask for "low"."""
    if not reasoning_effort and "gpt-oss" in model:
        return "low"
    return reasoning_effort


def request_body(messages, model=MODEL, reasoning_effort=REASONING_EFFORT):
    """The streamed chat request: week 20's request plus "stream": true, and thinking off when asked."""
    body = {"model": model, "messages": messages, "stream": True}
    if reasoning_effort:
        body["reasoning_effort"] = reasoning_effort  # Ollama reads "none" as thinking off
    return body


def model_pieces(messages, base_url=BASE_URL, model=MODEL):
    """Stream text from the configured OpenAI-compatible model (Groq by default; Ollama can override settings)."""
    import requests
    key = os.environ.get("GROQ_API_KEY", "")
    headers = {"Authorization": "Bearer " + key} if key else {}
    body = request_body(messages, model, effort_for(model, REASONING_EFFORT))
    global _session
    if _session is None:
        _session = requests.Session()  # reuse the connection: no new TLS handshake on every turn
    try:
        with _session.post(base_url + "/chat/completions", json=body, headers=headers, stream=True, timeout=30) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if line.startswith(b"data: ") and line != b"data: [DONE]":
                    piece = json.loads(line[6:])["choices"][0]["delta"].get("content")
                    if piece:
                        yield piece
    except requests.RequestException as exc:
        raise RuntimeError(f"FRIDAY model request to {base_url} failed: {exc}") from exc
