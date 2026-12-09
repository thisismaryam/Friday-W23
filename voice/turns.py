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
    # TODO 1 (s6-w23-d2, lab "The case of the rude assistant", case 1): strip the text. Empty text, or text
    #   that ends with "…" or "...", is not finished. Otherwise take the last word with .split()[-1], strip
    #   its punctuation with .strip(".,!?;:"), lower-case it, and say False when it is in UNFINISHED.
    text = text.strip()
    if not text or text.endswith(("…", "...")):
        return False
    last_word = text.split()[-1].strip(".,!?;:").lower()
    return last_word not in UNFINISHED


def may_answer(quiet_ms, last_words, wait_ms=300, backstop_ms=1500):
    """May FRIDAY start answering now? quiet_ms is the unbroken quiet at the end of what you said."""
    # TODO 2 (s6-w23-d2, the "finished" reel and the same lab, case 1): the order matters.
    #   First the backstop: quiet_ms >= backstop_ms means yes, whatever the words.
    #   Then too soon: quiet_ms < wait_ms means no.
    #   Otherwise the words decide: sounds_finished(last_words).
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
        # TODO 3 (s6-w23-d2, spot "cough-cutoff"): a quiet frame must set run back to 0, or short
        #   coughs spread over a long answer add up to "200 ms of speech" and cut FRIDAY off.
        run = run + 1 if voice else run
        if run >= need:
            return i
    return None
