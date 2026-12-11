"""FRIDAY's voice report, online (milestone m4): GET /api/voice/report, worked out from the committed log.

The voice loop (talk.py) runs on your laptop. This small server only reads logs/voice.jsonl, so after your 20 turns,
commit the log and deploy this repo to your host from week 8, with this start command:

    uvicorn server:app --host 0.0.0.0 --port $PORT      (your host sets PORT; on your laptop use --port 8000)

requirements.txt already lists fastapi and uvicorn, so the host installs them. Or run it on your laptop behind a
tunnel, as in week 22, and keep the laptop awake while the check runs.
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse

from voice.report import report_from_file

ROOT = Path(__file__).parent
LOG = str(ROOT / "logs" / "voice.jsonl")
app = FastAPI(title="FRIDAY's voice report")


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/api/voice/report")
def voice_report():
    return report_from_file(LOG)


@app.get("/.well-known/converge", response_class=PlainTextResponse)
def converge():
    return (ROOT / ".converge").read_text(encoding="utf-8-sig").strip().strip('"')
