"""List audio devices and record a three-second microphone test to mic-test.wav."""
from array import array
import wave
import math
import sounddevice as sd

RATE = 16000
FRAME = 512
DURATION_SECONDS = 3


def main():
    devices = sd.query_devices()
    default_input, default_output = sd.default.device
    print("Audio devices:")
    for index, device in enumerate(devices):
        labels = []
        if device["max_input_channels"]:
            labels.append("mic")
        if device["max_output_channels"]:
            labels.append("speaker")
        default = []
        if index == default_input:
            default.append("default mic")
        if index == default_output:
            default.append("default speaker")
        print(f"{index}: {device['name']} ({', '.join(labels + default)})")

    print(
        f"\nRecording {DURATION_SECONDS} seconds from the default microphone...")
    chunks = []
    target_bytes = DURATION_SECONDS * RATE * 2
    recorded_bytes = 0
    with sd.RawInputStream(
        samplerate=RATE,
        channels=1,
        dtype="int16",
        blocksize=FRAME,
    ) as microphone:
        while recorded_bytes < target_bytes:
            chunk, overflowed = microphone.read(FRAME)
            if overflowed:
                print("Warning: the microphone reported an input overflow.")
            chunk = bytes(chunk)
            chunks.append(chunk)
            recorded_bytes += len(chunk)

    audio = b"".join(chunks)[:target_bytes]
    samples = array("h")
    samples.frombytes(audio)
    rms = math.sqrt(
        sum(sample * sample for sample in samples) / max(1, len(samples)))

    with wave.open("mic-test.wav", "wb") as recording:
        recording.setnchannels(1)
        recording.setsampwidth(2)
        recording.setframerate(RATE)
        recording.writeframes(audio)
    print(
        f"Recorded mic-test.wav (3 seconds, 16 kHz mono); input RMS: {rms:.1f}.")
    if rms < 20:
        print("Warning: the recording is nearly silent; check the selected microphone and its input level.")


if __name__ == "__main__":
    main()
