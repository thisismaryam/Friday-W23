# Latency budget

Target: **800 ms** total for the four measured stages below. These are goals to compare with the real-turn log, not measured claims.

| Stage | Budget | Measurement |
|---|---:|---|
| End-of-turn decision | 200 ms | `done_ms`: silence elapsed from the final detected voice frame until `may_answer` accepts the transcript. The current default word-decision wait is 300 ms, rounded up to the real mic's 32 ms Silero frame boundary, so compare the target with the actual setting and measurements. |
| Speech-to-text | 150 ms | `stt_ms`: sum of the durations measured with `time.perf_counter()` immediately before and after each Faster-Whisper call in a user turn. |
| Model first words | 250 ms | `first_token_ms`: from the start of the model stream request until the first non-empty text chunk arrives. For Groq, this includes provider/network latency. |
| Voice first audio | 200 ms | `first_audio_ms`: from the start of Piper synthesis for the first phrase until its first PCM chunk is yielded. |

`total_ms` is the sum of the rounded stage values. `network_ms` is retained in the report schema and is zero here because network wait is included in `first_token_ms`; counting it separately would double-count the first response. The report calculates median and nearest-rank p95 from `total_ms`.
