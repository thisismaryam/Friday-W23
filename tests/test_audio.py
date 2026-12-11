"""Audio detector wiring tests without importing models or opening a sound device."""
from contextlib import nullcontext
import threading
import sys
import types

from voice.audio import FRAME, PIECE_MS, RATE, MicFrames, make_detector, play


def test_microphone_discards_only_frames_already_buffered():
    class BufferedStream:
        def __init__(self):
            self.read_available = FRAME * 20
            self.read_counts = []

        def read(self, count):
            self.read_counts.append(count)
            self.read_available -= count

    mic = MicFrames()
    mic.stream = BufferedStream()
    mic.discard_pending()

    assert mic.stream.read_counts == [FRAME * 16, FRAME * 4]
    assert mic.stream.read_available == 0


def test_listener_start_hook_runs_after_audio_output_begins(monkeypatch):
    events = []

    class OutputStream:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def write(self, pcm):
            events.append("write")

        def abort(self):
            events.append("abort")

    sounddevice = types.ModuleType("sounddevice")
    sounddevice.RawOutputStream = lambda **kwargs: OutputStream()
    monkeypatch.setitem(sys.modules, "sounddevice", sounddevice)

    piece = 16000 * PIECE_MS // 1000 * 2
    play(
        b"\0" * (piece + 2),                      # one whole piece and a bit
        16000,
        threading.Event(),
        before_start=lambda: events.append("before"),
        on_started=lambda: events.append("started"),
    )

    assert events == ["before", "write", "started", "write"]



def test_playback_is_cut_within_10_ms_of_audio(monkeypatch):
    written, stop = [], threading.Event()

    class OutputStream:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def write(self, pcm):
            written.append(len(pcm))
            if len(written) == 3:
                stop.set()                        # you talk over FRIDAY during the third piece

        def abort(self):
            written.append("abort")

    sounddevice = types.ModuleType("sounddevice")
    sounddevice.RawOutputStream = lambda **kwargs: OutputStream()
    monkeypatch.setitem(sys.modules, "sounddevice", sounddevice)

    assert play(b"\0" * 22050 * 2, 22050, stop) is False
    assert written == [440, 440, 440, "abort"], "pieces of at most 10 ms (220 samples at 22050 Hz), then stop"


class FakeArray(list):
    def astype(self, dtype):
        return FakeArray(self)

    def __truediv__(self, divisor):
        return FakeArray(value / divisor for value in self)

    def copy(self):
        return FakeArray(self)


def test_silero_detector_uses_a_valid_window_for_each_mic_frame(monkeypatch):
    calls = []

    class Probability:
        def item(self):
            return 0.75

    class Vad:
        def __call__(self, samples, sample_rate):
            calls.append((len(samples), sample_rate))
            return Probability()

    numpy = types.ModuleType("numpy")
    numpy.float32 = "float32"
    numpy.int16 = "int16"
    numpy.zeros = lambda size, dtype: FakeArray([0.0] * size)
    numpy.frombuffer = lambda frame, dtype: FakeArray([0.0] * (len(frame) // 2))
    numpy.concatenate = lambda arrays: FakeArray(value for array in arrays for value in array)

    torch = types.ModuleType("torch")
    torch.inference_mode = nullcontext
    torch.set_num_threads = lambda count: None
    torch.from_numpy = lambda array: array

    silero_vad = types.ModuleType("silero_vad")
    silero_vad.load_silero_vad = Vad

    monkeypatch.setitem(sys.modules, "numpy", numpy)
    monkeypatch.setitem(sys.modules, "torch", torch)
    monkeypatch.setitem(sys.modules, "silero_vad", silero_vad)

    detector = make_detector()

    assert detector(b"\0" * (FRAME * 2)) is True
    assert calls == [(512, RATE)]


def test_barge_in_ignores_a_voice_too_quiet_to_be_you():
    from array import array
    from voice.audio import loudness, make_barge_detector

    quiet = array("h", [300, -300] * (FRAME // 2)).tobytes()    # FRIDAY's voice coming back from the speakers
    loud = array("h", [2000, -2000] * (FRAME // 2)).tobytes()   # you, talking into the mic
    seen = []
    barge = make_barge_detector(lambda f: seen.append(f) or True, min_rms=600)

    assert round(loudness(loud)) == 2000
    assert barge(quiet) is False and barge(loud) is True
    assert len(seen) == 2, "Silero must still see every frame"


def test_barge_in_gate_can_be_turned_off(monkeypatch):
    from array import array
    from voice.audio import make_barge_detector

    monkeypatch.setenv("FRIDAY_BARGE_RMS", "0")
    assert make_barge_detector(lambda f: True)(array("h", [1] * FRAME).tobytes()) is True
