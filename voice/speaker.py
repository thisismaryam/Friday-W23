"""Speak and listen at the same time. The speaker and the listener share one threading.Event, stop."""
import math

from voice.phrases import phrases


def speak_answer(pieces, synth, play, stop):
    """Say a streamed answer phrase by phrase, until it ends ("done") or stop is set ("stopped").

    pieces: the model's streamed text. synth(phrase) gives (pcm, rate) audio chunks for one phrase.
    play(pcm, rate, stop) plays one chunk in short pieces and returns False when stop cut it off.
    """
    for phrase in phrases(pieces):
        # TODO 8 (s6-w23-d2, note "Two loops at once" and spot "never-checks"): look at stop.is_set()
        #   before each phrase, and after each chunk (play returns False when stop cut it off).
        #   The moment it is set, return "stopped": play nothing more and read no more of pieces,
        #   so the rest of the answer is dropped. Right now FRIDAY talks to the end, whatever you say.
        if stop.is_set():
            return "stopped"
        for pcm, rate in synth(phrase):
            if stop.is_set():
                return "stopped"
            played = play(pcm, rate, stop)
            if not played or stop.is_set():
                return "stopped"
    return "done"


def listen_for_barge_in(frames, hears, stop, frame_ms=20, min_speech_ms=200):
    """Runs in its own thread while FRIDAY speaks. hears(frame) is the voice detector: True for a voice.

    Returns the index of the frame that completes min_speech_ms of unbroken speech, after calling
    stop.set(), or None when stop was set by someone else first (FRIDAY finished) or the frames ran out.
    """
    # TODO 9 (s6-w23-d2, the "barge-in" reel, spot "cough-cutoff" and note "Two loops at once"): this is
    #   barge_in from voice/turns.py, one frame at a time. For each frame: if stop is already set, return None.
    #   Count voice frames in a row (a quiet frame resets the count to 0). When the count reaches
    #   math.ceil(min_speech_ms / frame_ms) frames (add import math at the top), call stop.set() and return
    #   that frame's index.
    need = math.ceil(min_speech_ms / frame_ms)
    run = 0
    for i, frame in enumerate(frames):
        if stop.is_set():
            return None
        run = run + 1 if hears(frame) else 0
        if run >= need:
            stop.set()
            return i
    return None
