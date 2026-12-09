# FRIDAY's voice

I talk to FRIDAY out loud. It answers in under a second for most turns, waits while I think, and stops the moment I talk over it.

(Rewrite these lines in your own words: what FRIDAY's voice does, which free pieces it uses, and how fast it is. Link your barge-in recording here, on a line that says barge-in.)

## What's in here

- `voice/turns.py`: when FRIDAY may answer, and when you have barged in (TODOs 1 to 3)
- `voice/phrases.py`: cuts the streamed answer into phrases (TODO 4)
- `voice/log.py`: one JSON line per turn in `logs/voice.jsonl` (TODO 5)
- `voice/report.py`: the body of `GET /api/voice/report`, worked out from the log (TODOs 6 and 7)
- `voice/speaker.py`: speak and listen at the same time, with one stop flag (TODOs 8 and 9)
- `voice/model.py`: FRIDAY's brain, streamed (TODO 10: point it at yours). Its default, `qwen3:4b-instruct`, answers without thinking first
- `voice/audio.py`: the real microphone, voice detector, speech to text and voice, ready to run
- `talk.py`: the loop that joins them
- `server.py`: `GET /api/voice/report` online, for the checker

Every TODO names the card that teaches it. Run the tests after each one: a red test names the TODO it is waiting for.

## Run the tests

```
python -m pip install -r requirements.txt
python -m pytest
```

They need no microphone and no models, so GitHub runs them too, with the network off (`.github/workflows/tests.yml`).

## Talk to FRIDAY

On your laptop only, once (the project page links a setup guide, including PortAudio on Linux):

```
python -m pip install -r requirements-voice.txt
python -m piper.download_voices en_US-lessac-medium
```

Start week 20's runner. The starter uses week 20's model, `qwen3:4b-instruct`, which doesn't think before it speaks; if it
isn't on this laptop yet, pull it once: `ollama pull qwen3:4b-instruct` (about 2.5 GB). A thinking build such as `qwen3:4b`
always thinks first, which adds seconds to every turn. (Or set `FRIDAY_BASE_URL`, `FRIDAY_MODEL` and
`FRIDAY_API_KEY` for a free cloud model; a model that can switch thinking off takes `FRIDAY_REASONING_EFFORT=none`.)
Put your headphones on, then:

```
python talk.py
```

Each turn prints what you said and what FRIDAY says, and adds a line to `logs/voice.jsonl`. After at least 20 real turns, with two or more interruptions, commit the log.

## The report

Add this to your FRIDAY server (FastAPI) and deploy it with the committed log:

```python
from voice.report import report_from_file

@app.get("/api/voice/report")
def voice_report():
    return report_from_file("logs/voice.jsonl")
```

Or deploy this repo as it is: `server.py` is that route in a server of its own. Start it with
`uvicorn server:app --host 0.0.0.0 --port $PORT` on your host from week 8 (on your laptop: `--port 8000`).
