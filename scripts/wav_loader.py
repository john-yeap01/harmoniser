import numpy as np
import sounddevice as sd
import soundfile as sf
import librosa as lib
import matplotlib.pyplot as plt

# ------------------------------------------------------------------
# Parameters
# ------------------------------------------------------------------
sr = 44100
record_duration = 1.5   # total recording length (seconds)
save_duration   = 1.0   # only save the last 1 second
channels = 1

# ------------------------------------------------------------------
# 1. Record for 1.5 seconds
# ------------------------------------------------------------------
print("Recording for 1.5 seconds...")
samples = sd.rec(int(record_duration * sr), samplerate=sr, channels=channels, dtype='float32')
sd.wait()
print("Recording complete.")

# ------------------------------------------------------------------
# 2. Keep only the final 1 second
# ------------------------------------------------------------------
# Calculate how many samples correspond to (record_duration - save_duration)
offset_samples = int((record_duration - save_duration) * sr)
last_one_second = samples[offset_samples:]

# ------------------------------------------------------------------
# 3. Write that 1-second slice to WAV
# ------------------------------------------------------------------
sf.write('my_recording.wav', last_one_second, sr)
print(f"Saved last {save_duration} second(s) to 'my_recording.wav'.")

# ------------------------------------------------------------------
# 4. Load and plot the saved 1-second file
# ------------------------------------------------------------------
file, loaded_sr = lib.load('my_recording.wav', sr=sr, mono=True)
print(f"Loaded {len(file)} samples @ {loaded_sr} Hz")

plt.figure(figsize=(10, 3))
lib.display.waveshow(file, sr=loaded_sr)
plt.title('Recorded Waveform (Last 1 Second)')
plt.xlabel('Time (s)')
plt.ylabel('Amplitude')
plt.tight_layout()
plt.show()
