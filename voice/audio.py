"""The real microphone, detector, ear and voice. Nothing here is a TODO: it is the code from the cards,
ready to run. The tests never import it, so they run on GitHub with no sound card and no models.

Install these on your laptop only (the setup guide has the details, including PortAudio on Linux):
    python -m pip install -r requirements-voice.txt
    python -m piper.download_voices en_US-lessac-medium      (the voice, once, into this folder)
Speech to text downloads its model by itself the first time.
Checked 16 Nov 2026 against sounddevice 0.5.6, webrtcvad-wheels 2.0.14.post1, faster-whisper 1.2.1, piper-tts 1.8.0.
"""
RATE, FRAME, FRAME_MS = 16000, 320, 20        # 320 samples at 16 kHz = 20 ms


def mic_frames():
    """The microphone, as 20 ms frames of 16-bit mono audio (640 bytes each). s6-w23-d1, note "Hear and speak in code"."""
    import sounddevice as sd
    with sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=FRAME) as mic:
        while True:
            frame, _ = mic.read(FRAME)        # waits for the next 20 ms
            yield bytes(frame)


def play(pcm, rate, stop):
    """Play 16-bit mono audio in 100 ms pieces, checking stop before each. False when stop cut it off."""
    import sounddevice as sd
    piece = rate // 10 * 2                    # 100 ms of 16-bit audio, in bytes
    with sd.RawOutputStream(samplerate=rate, channels=1, dtype="int16") as out:
        for i in range(0, len(pcm), piece):
            if stop.is_set():
                out.abort()                   # drop what is still queued
                return False
            out.write(pcm[i:i + piece])
    return True


def make_detector(mode=2):
    """WebRTC's voice detector: hears(frame) is True for a voice. s6-w23-d2, note "A real voice detector"."""
    import webrtcvad
    vad = webrtcvad.Vad(mode)                 # 0 lets most sounds count as speech, 3 is the strictest
    return lambda frame: vad.is_speech(frame, RATE)


def make_ear(size="base.en"):
    """Speech to text on the laptop's main chip. s6-w23-d1, note "A free ear and a free voice"."""
    import numpy as np
    from faster_whisper import WhisperModel
    ear = WhisperModel(size, device="cpu", compute_type="int8")

    def transcribe(pcm):
        audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
        segments, _ = ear.transcribe(audio, language="en")
        return " ".join(s.text.strip() for s in segments)
    return transcribe


def make_voice(path="en_US-lessac-medium.onnx"):
    """A small local voice: synth(phrase) gives (pcm, rate) chunks, about a sentence each."""
    from piper import PiperVoice
    voice = PiperVoice.load(path)

    def synth(phrase):
        for chunk in voice.synthesize(phrase):
            yield chunk.audio_int16_bytes, chunk.sample_rate
    return synth
