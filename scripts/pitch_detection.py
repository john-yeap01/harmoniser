import numpy as np
import librosa as lib
import matplotlib.pyplot as plt

# ------------------------------------------------------------------
# Parameters
# ------------------------------------------------------------------
sr           = 44_100         # sample rate (Hz)
f0           = 440.0          # hard-coded test-tone frequency
period_flt   = sr / f0        # ideal crest-to-crest distance ≈ 100.227 samples
search_frac  = 0.10           # ±10 % search window for each hop

# ------------------------------------------------------------------
# Load file
# ------------------------------------------------------------------
file, _ = lib.load("my_recording.wav", sr=sr, mono=True)
N = len(file)
print(f"Loaded {N} samples @ {sr} Hz")

t = np.arange(N) / sr  # time axis

# ------------------------------------------------------------------
# 1. Find the very first crest (local maximum)
# ------------------------------------------------------------------
first_crest = None
for i in range(1, N - 1):
    if file[i - 1] < file[i] > file[i + 1]:
        first_crest = i
        break

if first_crest is None:
    raise RuntimeError("No crest found – is the file a clean sine?")

# ------------------------------------------------------------------
# 2. Original crest tracking with local re-syncing
# ------------------------------------------------------------------
pitch_marks_tracked = [first_crest]
prev_guess_f = float(first_crest)

while True:
    next_guess_f = prev_guess_f + period_flt
    guess_int = int(round(next_guess_f))
    if guess_int >= N:
        break

    delta = int(round(search_frac * period_flt))
    s0 = max(0, guess_int - delta)
    s1 = min(N, guess_int + delta + 1)
    crest_local = np.argmax(file[s0:s1])
    m_next = s0 + crest_local

    pitch_marks_tracked.append(m_next)
    prev_guess_f = float(m_next)

# ------------------------------------------------------------------
# 3. Hardcoded pitch marks every fixed interval (ideal case)
# ------------------------------------------------------------------
pitch_marks_fixed = []
m_fixed = first_crest
while m_fixed < N:
    pitch_marks_fixed.append(int(round(m_fixed)))
    m_fixed += period_flt  # move by ideal period

# ------------------------------------------------------------------
# 4. Plot waveform + both sets of pitch marks
# ------------------------------------------------------------------
plt.figure(figsize=(12, 3))
plt.plot(t, file, color='black', alpha=0.7, label="Waveform")
for m in pitch_marks_tracked:
    plt.axvline(m / sr, color='blue', alpha=0.5, linewidth=0.8)
for m in pitch_marks_fixed:
    plt.axvline(m / sr, color='red', alpha=0.5, linestyle='--', linewidth=0.8)

plt.title("Pitch Marks: Blue = Tracked, Red Dashed = Fixed 440 Hz")
plt.xlabel("Time (s)")
plt.ylabel("Amplitude")
plt.legend(["Waveform", "Tracked", "Fixed (440 Hz)"])
plt.tight_layout()
plt.show()

# ------------------------------------------------------------------
# Optional: Drift plot
# ------------------------------------------------------------------
min_len = min(len(pitch_marks_tracked), len(pitch_marks_fixed))
drift = np.array(pitch_marks_tracked[:min_len]) - np.array(pitch_marks_fixed[:min_len])

plt.figure()
plt.plot(drift, marker='o')
plt.title("Drift Between Tracked vs. Fixed Pitch Marks")
plt.xlabel("Index")
plt.ylabel("Drift (samples)")
plt.grid(True)
plt.tight_layout()
plt.show()
