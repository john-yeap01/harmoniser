import numpy as np
import librosa
import matplotlib.pyplot as plt

# ------------------------------------------------------------------
# Parameters
# ------------------------------------------------------------------
sr           = 44_100              # Sample rate
f0           = 440.0               # Target frequency (Hz)
period       = int(sr / f0)        # Hardcoded samples per period (~100)
margin       = 3                   # Search ±margin samples for peak

# ------------------------------------------------------------------
# Load WAV file
# ------------------------------------------------------------------
file, _ = librosa.load("my_recording.wav", sr=sr, mono=True)
N = len(file)
print(f"Loaded {N} samples")

# Create time axis for scatter plot
t = np.arange(N) / sr

# ------------------------------------------------------------------
# Peak tracking from first peak
# ------------------------------------------------------------------
# Step 1: Find first peak in first period
first_margin = 2 * margin  # allow wider search initially
first_peak = np.argmax(file[0 : period + first_margin])
pitch_marks = [first_peak]

# Step 2: March forward based on last peak, not fixed index
while True:
    prev = pitch_marks[-1]
    next_guess = prev + period
    if next_guess + margin >= N:
        break
    s0 = next_guess - margin
    s1 = next_guess + margin + 1
    s0 = max(0, s0)
    s1 = min(N, s1)
    local_peak = s0 + np.argmax(file[s0:s1])
    pitch_marks.append(local_peak)

# ------------------------------------------------------------------
# Print results
# ------------------------------------------------------------------
print("Pitch marks (samples):", pitch_marks)
intervals = np.diff(pitch_marks)
print("First 20 intervals:", intervals[:20])
print("Mean interval:", np.mean(intervals))

# ------------------------------------------------------------------
# Plot as red dot scatter with vertical lines at pitch marks
# ------------------------------------------------------------------
plt.figure(figsize=(10, 3))
plt.plot(t, file, linestyle=':', color='gray', linewidth=1)
for m in pitch_marks:
    plt.axvline(m / sr, color='blue', alpha=0.5)
plt.title("Dotted Waveform with Stable Pitch Marks (440 Hz)")
plt.xlabel("Time (s)")
plt.ylabel("Amplitude")
plt.grid(True)
plt.tight_layout()
plt.show()
