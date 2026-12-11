"""The real microphone, Silero detector, Whisper ear, and Piper voice."""
import array
import math
import os

RATE, FRAME, FRAME_MS = 16000, 512, 32        # Silero accepts 512 samples (32 ms) at 16 kHz
PIECE_MS = 10                                  # playback is written in pieces this long; barge-in can cut
                                               # after any piece (measured: cut in 20-46 ms, 19-81 ms at 50)


class MicFrames:
    def __init__(self):
        self.stream = None

    def __enter__(self):
        import sounddevice as sd
        self.stream = sd.RawInputStream(
            samplerate=RATE,
            channels=1,
            dtype="int16",
            blocksize=FRAME,
        )
        self.stream.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None

    def __iter__(self):
        return self

    def __next__(self):
        if self.stream is None:
            raise RuntimeError("Microphone stream must be opened with a context manager.")
        frame, _ = self.stream.read(FRAME)
        return bytes(frame)

    def discard_pending(self):
        if self.stream is None:
            raise RuntimeError("Microphone stream must be opened before discarding buffered frames.")
        available = self.stream.read_available
        while available:
            self.stream.read(min(available, FRAME * 16))
            available = self.stream.read_available


def mic_frames():
    """Create the single 32 ms-frame microphone stream used by the turn loop."""
    return MicFrames()


def play(pcm, rate, stop, before_start=None, on_started=None):
    """Play int16 mono PCM, calling hooks around the first output write."""
    import sounddevice as sd
    piece = rate * PIECE_MS // 1000 * 2       # PIECE_MS of 16-bit audio, in bytes: stop is checked after each
    prepared = False
    started = False
    with sd.RawOutputStream(samplerate=rate, channels=1, dtype="int16", latency="low") as out:
        for i in range(0, len(pcm), piece):
            if stop.is_set():
                out.abort()                   # drop what is still queued
                return False
            if not prepared:
                if before_start is not None:
                    before_start()
                prepared = True
                if stop.is_set():             # stopped just before the first sound: say nothing
                    out.abort()
                    return False
            out.write(pcm[i:i + piece])
            if not started:
                if on_started is not None:
                    on_started()
                started = True
    return True


def make_detector():
    """Silero VAD: hears(frame) is True for a voice in a 20 ms input frame."""
    import numpy as np
    import torch
    from silero_vad import load_silero_vad

    torch.set_num_threads(1)
    vad = load_silero_vad()

    def hears(frame):
        samples = np.frombuffer(frame, dtype=np.int16).astype(np.float32) / 32768.0
        with torch.inference_mode():
            return vad(torch.from_numpy(samples), RATE).item() >= 0.5

    return hears


def loudness(frame):
    """Root-mean-square level of one int16 frame (0 for silence, about 32767 at the loudest)."""
    samples = array.array("h")                 # int16 in the machine's byte order, as sounddevice gives it
    samples.frombytes(frame[: len(frame) - len(frame) % 2])
    return math.sqrt(sum(x * x for x in samples) / len(samples)) if samples else 0.0


def make_barge_detector(hears, min_rms=None):
    """hears() for barge-in only: a voice that is also loud enough to be you, not FRIDAY in the speakers.

    Without headphones the mic picks up FRIDAY's own voice and Silero calls it speech. Measured on this
    laptop: FRIDAY's echo peaked at RMS 386-468, a voice into the mic reached 775-2100. FRIDAY_BARGE_RMS sets
    the gate (0 turns it off, for headphones)."""
    gate = float(os.environ.get("FRIDAY_BARGE_RMS", "600") if min_rms is None else min_rms)

    def barge_hears(frame):
        voice = hears(frame)                   # always run Silero, so its state follows the audio
        return voice and loudness(frame) >= gate

    return barge_hears


def make_ear(size=None):
    """Speech to text on the laptop's main chip. s6-w23-d1, note "A free ear and a free voice"."""
    import numpy as np
    from faster_whisper import WhisperModel
    size = size or os.environ.get("FRIDAY_STT_MODEL", "base.en")
    ear = WhisperModel(size, device="cpu", compute_type="int8", download_root="models/whisper")

    def transcribe(pcm):
        audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
        segments, _ = ear.transcribe(
            audio,
            language="en",
            beam_size=1,                       # the default of 5 is much slower on a laptop CPU
            without_timestamps=True,
            condition_on_previous_text=False,
        )
        return " ".join(s.text.strip() for s in segments)
    return transcribe


def make_voice(path="models/piper/en_US-lessac-medium.onnx"):
    """A small local voice: synth(phrase) gives (pcm, rate) chunks, about a sentence each."""
    from piper import PiperVoice
    voice = PiperVoice.load(path)

    def synth(phrase):
        for chunk in voice.synthesize(phrase):
            yield chunk.audio_int16_bytes, chunk.sample_rate
    return synth
