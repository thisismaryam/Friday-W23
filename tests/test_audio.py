"""Audio detector wiring tests without importing models or opening a sound device."""
from contextlib import nullcontext
import sys
import types

from voice.audio import FRAME, RATE, make_detector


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
