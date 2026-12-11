# FRIDAY's voice

FRIDAY listens across pauses, transcribes speech, streams model replies into short spoken phrases, and stops speaking when it hears sustained speech. Microphone input, Silero VAD, and Piper run locally. Speech to text runs on Groq Whisper (`FRIDAY_STT=groq`, started during the silence wait; leave it unset to use local Faster-Whisper), and the default language model in `.env.example` is Groq's streaming `openai/gpt-oss-20b` at low reasoning effort. (`allam-2-7b` answered about 280 ms sooner but replied in Arabic to greetings such as "Assalamu alaikum", which the English Piper voice cannot read.)

barge-in: [add link to your barge-in recording]

## Project pieces

* `voice/turns.py`: finished-sentence, wait/backstop, and continuous-speech rules
* `voice/phrases.py`: splits streamed text into phrases ready for TTS, at `, . ? !` or 12 words; the first phrase may end sooner, after 4 or more words at a natural pause, so FRIDAY starts talking sooner
* `voice/log.py` and `voice/report.py`: per-turn timings and median/p95 reporting
* `voice/speaker.py`: speaker output and barge-in listener sharing a stop flag
* `voice/model.py`: one configurable OpenAI-compatible streaming call
* `voice/audio.py`: Silero VAD, Faster-Whisper STT, Piper TTS, and sounddevice I/O
* `talk.py`: interactive voice conversation loop
* `server.py`: report API at `/api/voice/report` and health endpoint at `/health`

## Tests

```powershell
python -m pip install -r requirements.txt
python -m pytest

```

These tests do not require a microphone, audio models, or network access.

## Windows setup and first microphone check

Run the setup script once from this folder. It prints estimated package and model sizes and prompts before downloading. Pass `-SlowLaptop` to use Faster-Whisper `tiny.en` instead of `base.en`.

```powershell
.\setup.ps1
# or: .\setup.ps1 -SlowLaptop

```

Setup creates `.env` from `.env.example` only if `.env` does not already exist. Edit `.env` to add your own `GROQ_API_KEY`. Keep `.env` out of Git—it is gitignored. `-SlowLaptop` selects and configures `tiny.en`; `base.en` is the default. Next, check audio devices and record a three-second mic test:

```powershell
.\.venv\Scripts\python.exe check_audio.py

```

The recording saves to `mic-test.wav`. Put on headphones, then launch FRIDAY:

```powershell
.\.venv\Scripts\python.exe talk.py

```

To switch to Ollama later, update `FRIDAY_BASE_URL` and `FRIDAY_MODEL` in `.env` with your Ollama OpenAI-compatible endpoint and model, and leave `GROQ_API_KEY` empty. The same `model_pieces` helper supports both providers.

## Manual voice run

Run FRIDAY after completing setup and the microphone check. Start a phone recorder if you want a separate interruption capture. Record 20 turns covering pauses, incomplete thoughts, and at least two barge-ins:

1. Ask a brief question, such as “What's on tomorrow?”
2. Say “Book the cinema for…” and pause for about 1.2 seconds; FRIDAY should stay in listening mode. Complete the thought with “seven.”
3. Pause briefly with “um…”, then finish speaking.
4. Ask a longer question, such as “Explain how rainbows form in a few short sentences.” While FRIDAY speaks, say “Stop, I have another question” for roughly 250 ms. Do this once more for a second barge-in, then state your next full question clearly after FRIDAY stops.
5. Keep going with brief everyday questions until `logs/voice.jsonl` has 20 turns, then press Ctrl+C to exit.

The session logs each turn to `logs/voice.jsonl`; keep and commit this file if you want your measurements included in the hosted report. Treat the 800 ms target as a benchmark to compare against actual timings rather than a guaranteed result.

## Latency and pipeline notes

Read [docs/latency_budget.md](https://www.google.com/search?q=docs/latency_budget.md) and [docs/pipeline.md](https://www.google.com/search?q=docs/pipeline.md). Complete [WRITEUP.md](WRITEUP.md) once you have recorded real turns.

## Report API and Vercel

`server.py` is the FastAPI entrypoint that Vercel detects directly. The lightweight `requirements.txt` holds server packages; local audio and model packages live in `requirements-voice.txt` and are not required for the report deployment.

Once `logs/voice.jsonl` is generated and committed, deploy manually from this directory:

```powershell
npx vercel@latest login
npx vercel@latest link
npx vercel@latest deploy
npx vercel@latest deploy --prod

```

No deployment has been run yet. Choose Python 3.12 in Vercel project settings if prompted. Preview and production deployments expose `/health` and `/api/voice/report`, and the report service does not need a model API key.

See [Vercel's FastAPI deployment guide](https://vercel.com/docs/frameworks/backend/fastapi) for current CLI steps.
