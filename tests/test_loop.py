"""A whole spoken turn through talk.py, with pretend helpers: you speak, pause, FRIDAY answers, it is logged."""
import threading
import time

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
    def play(pcm, rate, stop, before_start=None, on_started=None):
        if before_start is not None:
            before_start()
        if on_started is not None:
            on_started()
        return True

    times, stop_ms = talk.answer(text, history, mic, hears, ask, lambda p: iter([(p.encode(), 16000)]), play)
    line = turn_line(1, dict(times, done_ms=done_ms, stt_ms=stt_ms), stop_ms)
    assert all(k in line for k in HELPERS) and line.get("total_ms") == sum(line[k] for k in HELPERS), f"TODOs 4, 5, 8 and 9: one turn gives one line with every helper and total_ms. Got {line}."
    assert stop_ms is None and history[-1] == {"role": "assistant", "content": "Football at four."}, f"TODOs 4 and 8: FRIDAY said its answer, with nobody interrupting. Got {history[-1]}."


def test_stt_time_accumulates_across_thinking_pauses(monkeypatch):
    voice, quiet = b"v" * 640, b"\0" * 640
    frames = [voice] * 30 + [quiet] * 15 + [voice] * 3 + [quiet] * 20
    transcripts = iter(["book the cinema for", "book it for seven."])
    elapsed = iter([10, 20])
    monkeypatch.setattr(talk, "ms_since", lambda started: next(elapsed))

    text, done_ms, stt_ms = talk.hear_turn(
        iter(frames),
        lambda frame: frame == voice,
        lambda pcm: next(transcripts),
    )

    assert text == "book it for seven." and done_ms == 300 and stt_ms == 30


def test_real_audio_frame_duration_scales_barge_in_timing():
    history = []
    started = threading.Event()

    def mic_frames():
        started.wait(1)
        yield from [b"voice"] * 20

    def synth(phrase):
        yield from [(phrase.encode(), 16000)] * 100

    def play(pcm, rate, stop, before_start=None, on_started=None):
        if before_start is not None:
            before_start()
        started.set()
        if on_started is not None:
            on_started()
        time.sleep(0.01)
        return not stop.is_set()

    times, stop_ms = talk.answer(
        "answer this",
        history,
        mic_frames(),
        lambda frame: True,
        lambda messages: iter(["A long answer."]),
        synth,
        play,
        frame_ms=32,
    )

    assert stop_ms is not None and stop_ms >= 224


def test_stale_mic_frames_are_discarded_before_barge_in_listener_starts():
    class BufferedMic:
        def __init__(self):
            self.pending = [b"stale"] * 10
            self.discarded = 0
            self.playback_started = threading.Event()

        def discard_pending(self):
            self.discarded += len(self.pending)
            self.pending.clear()

        def __iter__(self):
            assert self.playback_started.is_set()
            while self.pending:
                yield self.pending.pop(0)
            yield from [b"quiet"] * 12

    mic = BufferedMic()

    def play(pcm, rate, stop, before_start=None, on_started=None):
        before_start()
        assert mic.discarded == 10
        mic.playback_started.set()
        on_started()
        time.sleep(0.01)
        return not stop.is_set()

    _, stop_ms = talk.answer(
        "answer this",
        [],
        mic,
        lambda frame: frame == b"stale",
        lambda messages: iter(["An answer."]),
        lambda phrase: iter([(phrase.encode(), 16000)]),
        play,
    )

    assert stop_ms is None


def test_barge_in_between_phrases_counts_only_detection_time():
    """Nothing is playing while the next phrase is synthesized, so a slow synth must not inflate stop_ms."""
    interrupted = threading.Event()

    class Mic:
        def __iter__(self):
            for _ in range(10):
                yield b"voice"
            interrupted.set()
            yield b"voice"

    def synth(phrase):
        if phrase == "Two.":
            interrupted.wait(1)
            time.sleep(0.3)
        yield (phrase.encode(), 16000)

    def play(pcm, rate, stop, before_start=None, on_started=None):
        before_start()
        on_started()
        return True

    _, stop_ms = talk.answer(
        "go", [], Mic(), lambda frame: True,
        lambda messages: iter(["One.", " Two."]), synth, play,
    )

    assert stop_ms == 200


def test_speech_to_text_starts_during_the_wait():
    voice, quiet = b"v" * 640, b"\0" * 640
    started = threading.Event()
    seen = []

    def transcribe(pcm):
        seen.append(len(pcm))
        started.set()
        return "what time is it?"

    def mic():
        yield from [voice] * 10 + [quiet] * 4
        assert started.wait(1), "speech to text should already be running before the wait is over"
        yield from [quiet] * 20

    text, done_ms, _ = talk.hear_turn(mic(), lambda f: f == voice, transcribe, early_ms=64)

    assert text == "what time is it?" and done_ms == 300 and seen == [14 * 640]


def test_talking_again_during_the_wait_throws_away_the_early_transcript():
    voice, quiet = b"v" * 640, b"\0" * 640
    first_done = threading.Event()
    calls = []

    def transcribe(pcm):
        calls.append(len(pcm))
        if len(calls) == 1:
            first_done.set()
            return "what time"
        return "what time is it?"

    def mic():
        yield from [voice] * 5 + [quiet] * 4          # a pause: the early transcript starts
        assert first_done.wait(1)
        yield from [voice] * 5 + [quiet] * 20         # talking again, then the real end

    text, done_ms, _ = talk.hear_turn(mic(), lambda f: f == voice, transcribe, early_ms=64)

    assert text == "what time is it?" and done_ms == 300 and len(calls) == 2


def test_first_audio_counts_the_wait_for_a_whole_phrase():
    def ask(messages):
        yield "Hello"
        time.sleep(0.1)                               # the rest of the phrase comes 100 ms later
        yield ", there."

    def play(pcm, rate, stop, before_start=None, on_started=None):
        return True

    times, _ = talk.answer("hi", [], iter([]), lambda f: False, ask, lambda p: iter([(p.encode(), 16000)]), play)

    assert times["first_audio_ms"] >= 100, f"waiting for the phrase must be counted: {times}"
