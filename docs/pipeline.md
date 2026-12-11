# Voice pipeline

```mermaid
flowchart LR
    Mic[Microphone] --> VAD[Silero VAD]
    VAD --> STT[Speech to text - Groq Whisper, started during the silence wait]
    STT --> Model[Streaming model - Groq gpt-oss-20b]
    Model --> TTS[Piper text to speech]
    TTS --> Speaker[Speaker]
    VAD -. "200 ms of loud speech: set stop flag" .-> Speaker
```

Silence and transcript wording jointly determine when a user turn ends. From the end of your turn, the listener reads the mic. If you go on talking (100 ms of voice) before FRIDAY makes a sound, FRIDAY says nothing and your turn continues with all its audio. During playback, the VAD listener watches for sustained speech that is also louder than `FRIDAY_BARGE_RMS` (default 600), so FRIDAY's own voice leaking from laptop speakers into the mic does not stop it, and signals the speaker to stop.
