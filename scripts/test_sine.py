import numpy as np
import matplotlib.pyplot as plt
from scipy.io.wavfile import write

# Parameters
sample_rate = 44100       # Samples per second
duration    = 0.01        # Duration in seconds (shortened for clearer plot)
frequency   = 440.0       # Frequency in Hz (A4)

# Generate time axis
t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)

# Generate sine wave (amplitude scaled to avoid clipping)
audio = 0.5 * np.sin(2 * np.pi * frequency * t)

# Convert to 16-bit PCM and save as WAV
audio_int16 = np.int16(audio * 32767)
write("my_recording.wav", sample_rate, audio_int16)

# Plotting the sine wave with amplitude dots
plt.figure(figsize=(10, 3))
plt.plot(t, audio, label="Sine wave (440 Hz)", color='blue', linewidth=1)
plt.scatter(t, audio, color='red', s=10, label="Sample points")
plt.title("440 Hz Sine Wave — Amplitude Dots")
plt.xlabel("Time (seconds)")
plt.ylabel("Amplitude")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()
