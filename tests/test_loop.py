"""A whole spoken turn through talk.py, with pretend helpers: you speak, pause, FRIDAY answers, it is logged."""
import talk
from voice.log import HELPERS, turn_line


def test_a_whole_turn():
    voice, quiet = b"v" * 640, b"\0" * 640            # pretend 20 ms frames
    hears = lambda frame: frame == voice
    mic = iter([quiet] * 5 + [voice] * 30 + [quiet] * 220)   # 600 ms of speech, then quiet
    heard = []
    text, done_ms, stt_ms = talk.hear_turn(mic, hears, lambda pcm: heard.append(len(pcm)) or "what's on tomorrow?")
    assert text == "what's on tomorrow?" and done_ms == 300, f"TODOs 1 and 2 in voice/turns.py: a finished question after 300 ms of quiet is answered. Got {text!r} after {done_ms} ms."

    history = []
    ask = lambda messages: iter(["Football", " at four", "."])
    assert heard and heard[0] == 45 * 640, f"hear_turn keeps the turn's audio from the first voice frame: got {heard}."
    times, stop_ms = talk.answer(text, history, mic, hears, ask, lambda p: iter([(p.encode(), 16000)]), lambda pcm, r, s: True)
    line = turn_line(1, dict(times, done_ms=done_ms, stt_ms=stt_ms), stop_ms)
    assert all(k in line for k in HELPERS) and line.get("total_ms") == sum(line[k] for k in HELPERS), f"TODOs 4, 5, 8 and 9: one turn gives one line with every helper and total_ms. Got {line}."
    assert stop_ms is None and history[-1] == {"role": "assistant", "content": "Football at four."}, f"TODOs 4 and 8: FRIDAY said its answer, with nobody interrupting. Got {history[-1]}."
