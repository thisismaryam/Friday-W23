"""FRIDAY's brain for the voice loop: the same chat request as week 20, with "stream": true."""
import json
import os

from dotenv import load_dotenv

load_dotenv()

# TODO 10 (s6-w20-d1 "local-address", and s6-w23-d1 note "Stream the model, speak in phrases"): point these
#   at your own FRIDAY brain. Week 20's runner on your laptop answers at http://localhost:11434/v1. A free
#   cloud model needs its own base URL and model name, and a key read from the environment, never typed here.
#   The tests don't check this: talk to FRIDAY to see it work.
BASE_URL = os.environ.get("FRIDAY_BASE_URL", "https://api.groq.com/openai/v1")
# A model that answers at once, with no hidden thinking first (s6-w23-d1 note "Stream the model, speak in phrases").
# Week 20's "qwen3:4b-instruct" (Qwen3-4B-Instruct-2507, about 2.5 GB) never thinks, so the voice reuses it:
#   ollama pull qwen3:4b-instruct   (only if it isn't on this laptop yet)
# A thinking build such as "qwen3:4b" always thinks before its first word, which adds seconds to
# first_token_ms and puts the 800 ms median out of reach.
MODEL = os.environ.get("FRIDAY_MODEL", "openai/gpt-oss-120b")
# Using a model that can switch thinking off (Ollama's qwen3:8b, for one)? Set FRIDAY_REASONING_EFFORT=none and the
# request asks for no thinking. Left empty, the request doesn't send the field, which some cloud models refuse.
REASONING_EFFORT = os.environ.get("FRIDAY_REASONING_EFFORT", "")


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
    body = request_body(messages, model)
    try:
        with requests.post(base_url + "/chat/completions", json=body, headers=headers, stream=True, timeout=30) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if line.startswith(b"data: ") and line != b"data: [DONE]":
                    piece = json.loads(line[6:])["choices"][0]["delta"].get("content")
                    if piece:
                        yield piece
    except requests.RequestException as exc:
        raise RuntimeError(f"FRIDAY model request to {base_url} failed: {exc}") from exc
