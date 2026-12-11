# Latency budget

Target: **800 ms** total for the four measured stages below. These are goals to compare with the real-turn log, not measured claims.

| Stage | Budget | Measurement |
|---|---:|---|
| End-of-turn decision | 200 ms | `done_ms`: silence elapsed from the final detected voice frame until `may_answer` accepts the transcript. The current default word-decision wait is 300 ms, rounded up to the real mic's 32 ms Silero frame boundary, so compare the target with the actual setting and measurements. |
| Speech-to-text | 150 ms | `stt_ms`: with `FRIDAY_STT=groq`, speech to text (Groq Whisper) starts in the background after 64 ms of quiet, during the end-of-turn wait; `stt_ms` is the extra time FRIDAY still waits for the text after `done_ms` is over, so `done_ms + stt_ms` is the real time from the last word to having the text. With local Faster-Whisper it is the whole time of each call, measured with `time.perf_counter()`. |
| Model first words | 250 ms | `first_token_ms`: from the start of the model stream request until the first non-empty text chunk arrives. For Groq, this includes provider/network latency. |
| Voice first audio | 200 ms | `first_audio_ms`: from the model's first word until Piper yields the first PCM chunk, so the wait for the first whole phrase is counted as well as the synthesis. A phrase ends at `, . ? !` or after 12 words; the first phrase of an answer may also end sooner at a natural pause: after a word ending in `: ; . ! ?` (also inside quotes), or after 4 or more words just before a word such as "and", "with", "to" or "is" (never after "a", "the" or "your"), because Piper's synthesis time grows with phrase length. |

`total_ms` is the sum of the rounded stage values. `network_ms` is retained in the report schema and is zero here because network wait is included in `first_token_ms`; counting it separately would double-count the first response. The report calculates median and nearest-rank p95 from `total_ms`.
