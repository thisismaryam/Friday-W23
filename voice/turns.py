"""When may FRIDAY talk, and when must it stop? The same three rules as this week's lab.

These work on plain text and on lists of True/False flags (one per 20 ms slice: True = a voice), so the
tests in tests/test_turns.py check them with no microphone at all. The real detector in voice/audio.py
gives exactly these flags.
"""
import math

# words that mean a sentence isn't finished yet when they come last
UNFINISHED = {"um", "uh", "er", "and", "but", "for", "to", "the", "a", "of", "with", "so"}


def sounds_finished(text):
    """False if the words trail off ("…" or "...") or end with a word from UNFINISHED."""
    text = text.strip()
    if not text or text.endswith(("…", "...")):
        return False
    last_word = text.split()[-1].strip(".,!?;:").lower()
    return last_word not in UNFINISHED


def may_answer(quiet_ms, last_words, wait_ms=300, backstop_ms=1500):
    """May FRIDAY start answering now? quiet_ms is the unbroken quiet at the end of what you said."""
    if quiet_ms >= backstop_ms:
        return True
    if quiet_ms < wait_ms:
        return False
    return sounds_finished(last_words)


def barge_in(frames, frame_ms=20, min_speech_ms=200):
    """The index of the frame that completes min_speech_ms of unbroken speech, or None."""
    need = math.ceil(min_speech_ms / frame_ms)
    run = 0
    for i, voice in enumerate(frames):
        run = run + 1 if voice else 0
        if run >= need:
            return i
    return None
