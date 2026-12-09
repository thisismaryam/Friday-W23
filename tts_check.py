"""Diagnose FRIDAY's Piper synth output, save it, and play it through voice.audio."""
from array import array
import inspect
from pathlib import Path
import threading
import traceback
import warnings
import wave

from voice import audio


def main():
    configured_path = inspect.signature(audio.make_voice).parameters["path"].default
    voice_path = Path(configured_path).expanduser().resolve()
    print(f"Configured Piper voice path: {configured_path}")
    print(f"Resolved Piper voice path:   {voice_path}")
    print(f"Voice file exists:            {voice_path.is_file()}")
    print(f"Voice file size:              {voice_path.stat().st_size if voice_path.is_file() else 'unavailable'} bytes")

    captured_warnings = []
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            synth = audio.make_voice()
            chunks = list(synth("Hello, this is FRIDAY"))
            captured_warnings.extend(caught)
    except Exception as exc:
        captured_warnings.extend(locals().get("caught", []))
        print(f"Exception during synth: {type(exc).__name__}: {exc}")
        traceback.print_exc()
        for warning in captured_warnings:
            print(f"Warning: {warning.category.__name__}: {warning.message}")
        return 1

    for warning in captured_warnings:
        print(f"Warning: {warning.category.__name__}: {warning.message}")
    if not chunks:
        print("Warning: Piper returned no audio chunks.")
        return 1

    rates = {rate for _, rate in chunks}
    pcm = b"".join(data for data, _ in chunks)
    samples = array("h")
    try:
        samples.frombytes(pcm)
    except Exception as exc:
        print(f"Exception decoding Piper PCM as int16: {type(exc).__name__}: {exc}")
        traceback.print_exc()
        return 1

    if len(pcm) % samples.itemsize:
        print(f"Warning: PCM byte count {len(pcm)} is not aligned to int16 samples.")
    if len(rates) != 1:
        print(f"Warning: Piper returned multiple sample rates: {sorted(rates)}")
        return 1

    sample_rate = rates.pop()
    max_amplitude = max((abs(sample) for sample in samples), default=0)
    rms = (sum(sample * sample for sample in samples) / max(1, len(samples))) ** 0.5
    print(f"Sample rate:                  {sample_rate} Hz")
    print(f"PCM data type:                signed int16 ({samples.itemsize * 8}-bit)")
    print(f"Piper chunks returned:        {len(chunks)}")
    print(f"PCM byte count:               {len(pcm)}")
    print(f"Number of samples:            {len(samples)}")
    print(f"Maximum absolute amplitude:   {max_amplitude} / 32768")
    print(f"RMS amplitude:                {rms:.1f} / 32768")
    if max_amplitude == 0:
        print("Warning: synthesized PCM is completely silent.")
    elif rms < 100:
        print("Warning: synthesized PCM is unusually quiet; listen to the saved WAV to confirm.")

    output_path = Path("tts-test.wav")
    with wave.open(str(output_path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(samples.itemsize)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm)
    print(f"Saved: {output_path.resolve()}")

    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            stop = threading.Event()
            played = True
            for chunk, rate in chunks:
                played = audio.play(chunk, rate, stop) and played
        for warning in caught:
            print(f"Warning during playback: {warning.category.__name__}: {warning.message}")
        print(f"audio.play completed: {played}")
    except Exception as exc:
        print(f"Exception during audio.play: {type(exc).__name__}: {exc}")
        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
