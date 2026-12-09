"""FRIDAY's turn rules, with no microphone: unfinished sentences, the backstop, coughs, a real interruption.
Run them from the folder that holds talk.py:   python -m pytest
Each failure names the TODO in voice/turns.py it is waiting for. Add a test for every mistake you find.
"""
from voice.turns import barge_in, may_answer, sounds_finished


def test_finished_and_unfinished_sentences():
    assert sounds_finished("Book it for seven.") is True, "TODO 1 in voice/turns.py: 'Book it for seven.' is a finished sentence."
    assert sounds_finished("Book the cinema for") is False, "TODO 1: 'Book the cinema for' ends with 'for', so it is not finished."
    assert sounds_finished("so I was thinking um") is False, "TODO 1: a sentence that ends with 'um' is not finished."
    assert sounds_finished("what's on tomorrow…") is False, "TODO 1: words that trail off with … are not finished."
    assert sounds_finished("And THE") is False, "TODO 1: check the last word in lower case ('THE' is 'the')."
    assert sounds_finished("   ") is False, "TODO 1: nothing said is not a finished sentence."


def test_wait_through_um():
    assert may_answer(320, "book the cinema for") is False, "TODO 2 in voice/turns.py: quiet long enough, but the words aren't finished: keep listening."
    assert may_answer(320, "book it for seven.") is True, "TODO 2: quiet long enough and the words are finished: answer."
    assert may_answer(150, "book it for seven.") is False, "TODO 2: only 150 ms of quiet is too soon, even for a finished sentence."


def test_the_backstop():
    assert may_answer(1600, "book the cinema for") is True, "TODO 2 in voice/turns.py: after 1.5 s of quiet FRIDAY answers anyway (the backstop)."


def test_a_cough_is_not_an_interruption():
    coughs = [True, True, False, False] * 6
    assert barge_in(coughs) is None, "TODO 3 in voice/turns.py: short coughs never add up to 200 ms of unbroken speech. A quiet frame resets the count."


def test_a_real_interruption_stops_friday():
    frames = [False, True, False, True, True, False] + [True] * 10 + [False]
    got = barge_in(frames)
    assert got == 15, f"TODO 3 in voice/turns.py: the blips at frames 1, 3 and 4 are coughs; frames 6 to 15 are 200 ms of real speech, so stop at 15. Got {got}."
    assert barge_in([True] * 9) is None, "TODO 3: 9 frames is 180 ms, not an interruption yet."
