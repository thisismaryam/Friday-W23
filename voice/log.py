"""One JSON line per turn in logs/voice.jsonl: the turn number and every helper's time in ms."""
import json
import os

# the five helpers in GET /api/voice/report (see the contract on the project page)
HELPERS = ["done_ms", "stt_ms", "first_token_ms", "first_audio_ms", "network_ms"]


def normalize_turn(turn):
    """Return one turn with only the required fields and an optional interruption time."""
    if "n" not in turn:
        raise KeyError("turn is missing required field 'n'")
    line = {"n": turn["n"]}
    for name in HELPERS:
        if name not in turn and name != "network_ms":
            raise KeyError(f"turn is missing required field {name!r}")
        line[name] = round(turn.get(name, 0))
    line["total_ms"] = sum(line[name] for name in HELPERS)
    if turn.get("stop_ms") is not None:
        line["stop_ms"] = round(turn["stop_ms"])
    return line


def turn_line(n, times, stop_ms=None):
    """One turn as a dict: {"n": n, every helper in whole ms, "total_ms": their sum}, plus "stop_ms" when
    barge-in stopped FRIDAY during this turn. times holds each helper's time, perhaps with decimals."""
    line = {"n": n, **times}
    if stop_ms is not None:
        line["stop_ms"] = stop_ms
    return normalize_turn(line)


def append_turn(path, line):
    """Add one turn to the end of the log, as one line of JSON."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(normalize_turn(line)) + "\n")


def read_turns(path):
    """Every turn in the log, oldest first. No log yet means no turns."""
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]
