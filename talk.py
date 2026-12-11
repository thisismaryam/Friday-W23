"""Talk to FRIDAY out loud:   python talk.py      (on a Mac or Linux: python3 talk.py)

Wear headphones: on laptop speakers the microphone hears FRIDAY's own voice and it interrupts itself.
Press Ctrl+C to stop. Every turn adds one line to logs/voice.jsonl; commit that file for the report.

This file joins the pieces and is ready to run once the TODOs in voice/ are filled in (the tests show
which are left) and your laptop has the voice packages (see README.md). hear_turn() and answer() take
every helper as an argument, so tests/test_loop.py runs a whole turn with pretend ones.
"""
import math
import os
import threading
import time
from concurrent.futures import Future

from voice.log import append_turn, read_turns, turn_line
from voice.speaker import listen_for_barge_in, speak_answer
from voice.turns import may_answer

LOG = "logs/voice.jsonl"
FRAME_MS = 20                                  # default for synthetic/test frames
WAIT_MS = 300                                  # quiet wait before the words decide
EARLY_MS = 64                                  # quiet after which speech to text starts in the background
RESUME_MS = 100                                # your voice this long before FRIDAY makes a sound: you were still talking
SYSTEM = {"role": "system", "content": "You are FRIDAY. Always reply in English only, even if the user's name or words are from another language. Reply in 1–2 short spoken sentences. Use no markdown or lists."}


def ms_since(t0):
    return (time.perf_counter() - t0) * 1000


def in_background(fn, arg):
    """Run fn(arg) on a thread of its own and return a Future for the result.

    Each early transcript gets its own thread: in a pool, the one for the real end of the turn could wait in
    line behind stale ones started at earlier pauses (measured: about 200 ms extra). A stale one simply
    finishes unread, and its errors are ignored."""
    job = Future()

    def run():
        try:
            job.set_result(fn(arg))
        except BaseException as exc:          # handed to whoever reads the result, if anyone does
            job.set_exception(exc)

    threading.Thread(target=run, daemon=True).start()
    return job


def hear_turn(mic, hears, transcribe, frame_ms=FRAME_MS, wait_ms=WAIT_MS, early_ms=None, turn=None):
    """Listen until may_answer() says the turn is over. Returns (text, done_ms, stt_ms).

    turn: a list that collects the turn's audio frames. Frames already in it are a turn you are still in the
    middle of (you went on talking after FRIDAY thought you were done), so its audio is kept.

    With early_ms, speech to text starts in the background after early_ms of quiet, while the quiet wait
    goes on. stt_ms is then only the extra time FRIDAY still had to wait for the words after the quiet
    wait was over, so done_ms + stt_ms is still the real time from your last word to having the text."""
    turn = [] if turn is None else turn
    quiet_ms, text, stt_ms, job = 0, None, 0.0, None
    for frame in mic:
        voice = hears(frame)
        if voice or turn:
            turn.append(frame)                 # keep the turn's audio for speech to text
        quiet_ms = 0 if voice else quiet_ms + frame_ms
        if voice:
            text, job = None, None             # new words: the old transcript is stale
        if early_ms is not None and turn and text is None and job is None and quiet_ms >= early_ms:
            job = in_background(transcribe, b"".join(turn))
        if turn and quiet_ms >= wait_ms:       # quiet enough: now the words decide
            if text is None:
                t0 = time.perf_counter()
                text = job.result() if job else transcribe(b"".join(turn))
                stt_ms += ms_since(t0)
            if may_answer(quiet_ms, text, wait_ms):
                return text, quiet_ms, stt_ms  # done_ms: the quiet FRIDAY waited through
    return "", 0, 0.0


def answer(text, history, mic, hears, ask, synth, play, frame_ms=FRAME_MS, resume_hears=None, resumed=None):
    """Stream FRIDAY's answer out loud while listening for barge-in.

    Returns (times, stop_ms): the model's and the voice's times in ms, and stop_ms when you barged in.

    The listener reads the mic from the start, so nothing you say is lost. Your voice before FRIDAY makes a
    sound (resume_hears, RESUME_MS long) is not a barge-in: you were still talking. FRIDAY then says nothing,
    the frames go into the list resumed, and the caller goes on with your turn."""
    history.append({"role": "user", "content": text})
    stop, heard, first, said, shown = threading.Event(), {}, {}, [], []
    speaking = threading.Event()                # set just before FRIDAY's first sound
    resume_hears = resume_hears or hears
    resumed = [] if resumed is None else resumed
    t_ask = time.perf_counter()

    def ear():                                  # the second loop: listen while FRIDAY thinks, then speaks
        frames, run, need = iter(mic), 0, math.ceil(RESUME_MS / frame_ms)
        for frame in frames:
            if stop.is_set():
                return
            if speaking.is_set():
                break                           # from FRIDAY's first sound on, only a barge-in stops it
            resumed.append(frame)
            run = run + 1 if resume_hears(frame) else 0
            if run >= need:
                stop.set()                      # you are still talking: FRIDAY must not start
                return
        else:
            return
        resumed.clear()                         # you were not still talking: those frames were quiet
        if listen_for_barge_in(frames, hears, stop, frame_ms) is not None:
            heard["at"] = time.perf_counter()

    def timed_synth(phrase):
        said.append(phrase)
        for pcm, rate in synth(phrase):
            if "audio" not in first:
                # from the model's first word to the first sound: waiting for a whole phrase counts too
                first["audio"] = ms_since(first.get("token_at", t_ask))
            yield pcm, rate

    def timed_pieces():
        for piece in ask([SYSTEM] + history):
            if "token" not in first:
                first["token_at"] = time.perf_counter()
                first["token"] = (first["token_at"] - t_ask) * 1000
            yield piece

    def timed_play(pcm, rate, play_stop):
        for phrase in said[len(shown):]:       # printed once it is about to be heard
            shown.append(phrase)
            print("FRIDAY:", phrase, flush=True)
        played = play(pcm, rate, play_stop, before_start=speaking.set)
        if not played:
            heard["cut"] = time.perf_counter()  # the sound was cut off here
        return played

    listener = threading.Thread(target=ear, daemon=True)
    listener.start()
    result = speak_answer(timed_pieces(), timed_synth, timed_play, stop)
    stop.set()                                  # FRIDAY is done: the listener stops at its next frame
    listener.join()
    if not speaking.is_set() and resumed and result == "stopped":
        history.pop()                           # FRIDAY never answered: the turn goes on
        return {}, None
    resumed.clear()
    history.append({"role": "assistant", "content": " ".join(said)})
    stop_ms = None
    if result == "stopped" and "at" in heard:
        threshold_ms = math.ceil(200 / frame_ms) * frame_ms
        # If nothing was playing (FRIDAY was between phrases), it was already quiet: only the detection time counts.
        stop_ms = threshold_ms + max(0, heard.get("cut", heard["at"]) - heard["at"]) * 1000
        print("(stopped after", round(stop_ms), "ms)", flush=True)
    times = {"done_ms": 0, "stt_ms": 0, "first_token_ms": first.get("token", 0),
             "first_audio_ms": first.get("audio", 0), "network_ms": 0}   # a local model: no network
    return times, stop_ms


def main():
    from voice import audio
    from voice.model import groq_transcribe, model_pieces
    hears = audio.make_detector()
    barge_hears = audio.make_barge_detector(hears)   # FRIDAY's own voice in the mic must not stop FRIDAY
    cloud_ear = os.environ.get("FRIDAY_STT") == "groq"        # your audio is sent to Groq's Whisper
    transcribe = groq_transcribe if cloud_ear else audio.make_ear()
    synth = audio.make_voice()
    wait_ms = int(os.environ.get("FRIDAY_WAIT_MS", "200"))   # the 200 ms in docs/latency_budget.md
    transcribe(bytes(32000))                    # warm up: the first run of each model is much slower
    list(synth("Ready."))
    list(model_pieces([{"role": "user", "content": "Say hi."}]))   # open the connection before the first turn
    history, n, turn = [], len(read_turns(LOG)), []
    print("FRIDAY is listening. Wear headphones. Ctrl+C stops.", flush=True)
    with audio.mic_frames() as mic:
        while True:
            try:
                text, done_ms, stt_ms = hear_turn(mic, hears, transcribe, audio.FRAME_MS, wait_ms,
                                                  EARLY_MS if cloud_ear else None, turn)
            except Exception as exc:            # e.g. Groq's rate limit (429): this turn is lost, not the run
                print("(speech to text failed, please say that again:", str(exc)[:120] + ")", flush=True)
                turn = []
                continue
            if not text:
                turn = []
                continue
            print("You:", text, flush=True)
            # every helper timed with time.perf_counter(), as in s6-w23-d1's fill "time-each"
            resumed = []
            times, stop_ms = answer(text, history, mic, barge_hears, model_pieces, synth, audio.play,
                                    audio.FRAME_MS, resume_hears=hears, resumed=resumed)
            if resumed:                         # you were still talking: the same turn goes on, nothing logged
                print("(still listening...)", flush=True)
                turn = turn + resumed
                continue
            turn = []
            times.update(done_ms=done_ms, stt_ms=stt_ms)
            n += 1
            append_turn(LOG, turn_line(n, times, stop_ms))


if __name__ == "__main__":
    main()
