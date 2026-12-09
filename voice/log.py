"""One JSON line per turn in logs/voice.jsonl: the turn number and every helper's time in ms."""
import json
import os

# the five helpers in GET /api/voice/report (see the contract on the project page)
HELPERS = ["done_ms", "stt_ms", "first_token_ms", "first_audio_ms", "network_ms"]


def turn_line(n, times, stop_ms=None):
    """One turn as a dict: {"n": n, every helper in whole ms, "total_ms": their sum}, plus "stop_ms" when
    barge-in stopped FRIDAY during this turn. times holds each helper's time, perhaps with decimals."""
    # TODO 5 (s6-w23-d1, fill "time-each"): start with {"n": n}. For every name in HELPERS, add
    #   round(times[name]). Then total_ms is the sum of those rounded helpers, worked out, never typed.
    #   Add "stop_ms" (rounded) only when stop_ms is not None.
    line = {"n": n}
    for name in HELPERS:
        line[name] = round(times[name])
    line["total_ms"] = sum(line[name] for name in HELPERS)
    if stop_ms is not None:
        line["stop_ms"] = round(stop_ms)
    return line


def append_turn(path, line):
    """Add one turn to the end of the log, as one line of JSON."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(line) + "\n")


def read_turns(path):
    """Every turn in the log, oldest first. No log yet means no turns."""
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]
