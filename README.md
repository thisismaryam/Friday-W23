# FRIDAY's voice

FRIDAY listens through pauses, transcribes speech locally, streams a model reply into short spoken phrases, and stops speaking when sustained speech is heard. The microphone, Silero VAD, Faster-Whisper, and Piper run locally; the default language model is Groq's streaming `openai/gpt-oss-120b`.

barge-in: [add link to your barge-in recording]

## Project pieces

- `voice/turns.py`: finished-sentence, wait/backstop, and continuous-speech rules
- `voice/phrases.py`: splits streamed text into TTS-ready phrases
- `voice/log.py` and `voice/report.py`: per-turn timings and median/p95 report
- `voice/speaker.py`: speaker and barge-in listener share a stop flag
- `voice/model.py`: one configurable OpenAI-compatible streaming call
- `voice/audio.py`: Silero VAD, Faster-Whisper STT, Piper TTS, and sounddevice I/O
- `talk.py`: the interactive voice loop
- `server.py`: the report API at `/api/voice/report` and health route at `/health`

## Tests

```powershell
python -m pip install -r requirements.txt
python -m pytest
```

These tests need no microphone, audio models, or network access.

## Windows setup and first microphone check

Run the setup once from this folder. It shows estimated package/model sizes and asks before downloading. Use `-SlowLaptop` to select Faster-Whisper `tiny.en` instead of `base.en`.

```powershell
.\setup.ps1
# or: .\setup.ps1 -SlowLaptop
```

Setup creates `.env` from `.env.example` only when it does not already exist. Open `.env` and set `GROQ_API_KEY` to your own Groq key. Never commit `.env`; it is ignored by Git. `-SlowLaptop` selects and configures `tiny.en`; the default is `base.en`. Then list devices and record a three-second microphone sample:

```powershell
.\.venv\Scripts\python.exe check_audio.py
```

The sample is saved as `mic-test.wav`. Put on headphones, then start FRIDAY:

```powershell
.\.venv\Scripts\python.exe talk.py
```

To switch to Ollama later, change `FRIDAY_BASE_URL` and `FRIDAY_MODEL` in `.env` to the Ollama OpenAI-compatible URL and model; leave `GROQ_API_KEY` blank. The same `model_pieces` function handles either provider.

## Manual voice run

Run FRIDAY after setup and the microphone check. Start a phone recorder if you need a separate interruption recording. Complete 20 turns, including pauses and incomplete thoughts, and at least two interruptions:

1. Ask a short question such as “What's on tomorrow?”
2. Say “Book the cinema for…” and pause for about 1.2 seconds; FRIDAY should keep listening. Finish with “seven.”
3. Use a short “um…” pause, then complete the thought.
4. Ask a longer question such as “Explain how rainbows form in a few short sentences.” While FRIDAY is speaking, say “Stop, I have another question” for about 250 ms. Repeat once for a second interruption; after FRIDAY stops, say your next full question clearly.
5. Continue with ordinary short questions until the log has 20 turns. Press Ctrl+C to stop.

The loop writes each turn to `logs/voice.jsonl`; retain/commit that file if you want the online report to include your measurements. Do not expect the 800 ms target to be achieved until you compare it with real timings.

## Latency and pipeline notes

See [docs/latency_budget.md](docs/latency_budget.md) and [docs/pipeline.md](docs/pipeline.md). Fill in [WRITEUP.md](WRITEUP.md) after the real-turn recording.

## Report API and Vercel

The existing FastAPI entrypoint is `server.py`, which Vercel recognizes directly. The lightweight `requirements.txt` contains the server dependencies; the local audio/model dependencies stay in `requirements-voice.txt` and are not needed by the report deployment.

After you have generated and committed `logs/voice.jsonl`, deploy manually from this folder:

```powershell
npx vercel@latest login
npx vercel@latest link
npx vercel@latest deploy
npx vercel@latest deploy --prod
```

No deployment has been run. In the Vercel project settings, select Python 3.12 if prompted. The preview and production URLs expose `/health` and `/api/voice/report`. No model API key is needed by the report service.

See [Vercel's FastAPI deployment guide](https://vercel.com/docs/frameworks/backend/fastapi) for the current CLI workflow.
