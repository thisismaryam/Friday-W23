"""Streaming and stopping, with pretend audio: phrases, a speaker that stops, and a listener that hears you."""
import threading
import time

from voice.phrases import phrases
from voice.speaker import listen_for_barge_in, speak_answer


def test_phrases_start_before_the_answer_ends():
    pieces = ["Football", " at four", ".", " Bring", " your boots", ",", " and", " a drink", "."]
    got = list(phrases(pieces))
    assert got == ["Football at four.", "Bring your boots,", "and a drink."], f"TODO 4 in voice/phrases.py: hand over a phrase at every . ? ! or , so FRIDAY can start speaking early. Got {got}."


def test_a_long_phrase_is_cut_and_the_rest_is_kept():
    pieces = [w + " " for w in "one two three four five six seven eight nine ten eleven twelve thirteen".split()]
    got = list(phrases(pieces, max_words=12))
    assert len(got) == 2 and got[0].split()[-1] == "twelve", f"TODO 4 in voice/phrases.py: 12 words with no full stop still make a phrase. Got {got}."
    assert got[-1] == "thirteen", f"TODO 4: whatever is left at the end is said too. Got {got}."


def pretend_answer(n_phrases, read):
    for i in range(n_phrases):
        read.append(i)
        yield f"Item {i}."


def test_the_speaker_stops_and_drops_the_rest():
    stop, played, read = threading.Event(), [], []

    def synth(phrase):
        for k in range(3):
            yield (phrase + str(k)).encode(), 16000

    def play(pcm, rate, stop_flag):
        played.append(pcm)
        if len(played) == 2:
            stop_flag.set()              # you talk over FRIDAY during the second chunk
            return False
        return True

    got = speak_answer(pretend_answer(10, read), synth, play, stop)
    assert got == "stopped", f"TODO 8 in voice/speaker.py: once stop is set, speak_answer returns 'stopped'. Got {got!r}."
    assert len(played) == 2, f"TODO 8: after the stop, nothing more is played. {len(played)} chunks were played."
    assert len(read) < 10, "TODO 8: after the stop, stop reading the model's answer too, so the rest is dropped."


def test_the_speaker_finishes_when_nobody_interrupts():
    stop, played = threading.Event(), []
    got = speak_answer(pretend_answer(3, []), lambda p: iter([(p.encode(), 16000)]), lambda pcm, r, s: played.append(pcm) or True, stop)
    assert got == "done" and len(played) == 3, f"TODOs 4 and 8 in voice/phrases.py and voice/speaker.py: with no interruption every phrase is said and it returns 'done'. Got {got!r}, {len(played)} chunks."


def test_the_listener_hears_real_speech_and_sets_stop():
    stop = threading.Event()
    frames = [False, True, False] + [True] * 10 + [False] * 5
    got = listen_for_barge_in(frames, lambda f: f, stop)
    assert got == 12, f"TODO 9 in voice/speaker.py: 10 voice frames in a row (3 to 12) are 200 ms of speech: return 12. Got {got}."
    assert stop.is_set(), "TODO 9: the listener must call stop.set(), or the speaker never knows."


def test_the_listener_ignores_coughs():
    stop = threading.Event()
    got = listen_for_barge_in([True, True, False, False] * 6, lambda f: f, stop)
    assert got is None and not stop.is_set(), f"TODO 9 in voice/speaker.py: coughs are not barge-in: a quiet frame resets the count. Got {got}."


def test_two_loops_at_once():
    stop, started, played = threading.Event(), threading.Event(), []

    def mic():                           # silence until FRIDAY speaks, then you talk over it
        started.wait(2)
        for _ in range(40):
            time.sleep(0.002)
            yield True

    def synth(phrase):
        for k in range(50):
            yield b"x", 16000

    def play(pcm, rate, stop_flag):
        started.set()
        played.append(pcm)
        time.sleep(0.005)
        return not stop_flag.is_set()

    ear = threading.Thread(target=listen_for_barge_in, args=(mic(), lambda f: f, stop), daemon=True)
    ear.start()
    got = speak_answer(iter(["A long answer."]), synth, play, stop)
    ear.join(2)
    assert got == "stopped" and len(played) < 50, f"TODOs 8 and 9 in voice/speaker.py: the listener sets stop while the speaker plays, and the speaker stops early. Got {got!r} after {len(played)} of 50 chunks."
