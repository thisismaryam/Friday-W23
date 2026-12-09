# Voice pipeline

```mermaid
flowchart LR
    Mic[Microphone] --> VAD[Silero VAD]
    VAD --> STT[Speech to text - Faster-Whisper]
    STT --> Model[Streaming model - Groq]
    Model --> TTS[Piper text to speech]
    TTS --> Speaker[Speaker]
    VAD -. "sustained speech: set stop flag" .-> Speaker
```

Silence and transcript wording jointly determine when a user turn ends. During playback, the VAD listener watches for sustained speech and signals the speaker to stop.
