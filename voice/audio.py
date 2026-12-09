"""The real microphone, Silero detector, Whisper ear, and Piper voice."""
import os

RATE, FRAME, FRAME_MS = 16000, 512, 32        # Silero accepts 512 samples (32 ms) at 16 kHz


def mic_frames():
    """The microphone, as 32 ms frames of 16-bit mono audio (1024 bytes each)."""
    import sounddevice as sd
    with sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=FRAME) as mic:
        while True:
            frame, _ = mic.read(FRAME)        # waits for the next 20 ms
            yield bytes(frame)


def play(pcm, rate, stop):
    """Play 16-bit mono audio in 50 ms pieces, checking stop before each. False when stop cut it off."""
    import sounddevice as sd
    piece = rate // 20 * 2                    # 50 ms of 16-bit audio, in bytes
    with sd.RawOutputStream(samplerate=rate, channels=1, dtype="int16") as out:
        for i in range(0, len(pcm), piece):
            if stop.is_set():
                out.abort()                   # drop what is still queued
                return False
            out.write(pcm[i:i + piece])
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


def make_ear(size=None):
    """Speech to text on the laptop's main chip. s6-w23-d1, note "A free ear and a free voice"."""
    import numpy as np
    from faster_whisper import WhisperModel
    size = size or os.environ.get("FRIDAY_STT_MODEL", "base.en")
    ear = WhisperModel(size, device="cpu", compute_type="int8", download_root="models/whisper")

    def transcribe(pcm):
        audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
        segments, _ = ear.transcribe(audio, language="en")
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
