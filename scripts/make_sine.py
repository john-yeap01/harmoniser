import numpy as np
from scipy.io.wavfile import write

# Parameters
sample_rate = 44100      # Samples per second
duration = 1.0           # Seconds (adjust as needed)
frequency = 440.0        # A4

# Generate time axis
t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)

# Generate sine wave (amplitude scaled to avoid clipping)
audio = 0.5 * np.sin(2 * np.pi * frequency * t)

# Convert to 16-bit PCM
audio_int16 = np.int16(audio * 32767)

# Write to WAV file
write("my_recording.wav", sample_rate, audio_int16)
