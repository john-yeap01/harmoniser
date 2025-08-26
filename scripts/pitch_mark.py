import numpy as np
import librosa as lib
import matplotlib.pyplot as plt

# ------------------------------------------------------------------
# Parameters
# ------------------------------------------------------------------
sr = 44100
frame_ms = 25                              # frame length in milliseconds
frame_len = int(sr * frame_ms / 1000)      # ≈1102 samples
hop_len = frame_len // 2                   # ≈551 samples

fmin = 85
fmax = 800
min_period = int(sr / fmax)                # ≈55 samples
max_period = int(sr / fmin)                # ≈735 samples

period_contour = []
f0_contour = []
frame_start_sample = []
frame_time = []

# ------------------------------------------------------------------
# Load audio
# ------------------------------------------------------------------
file, loaded_sr = lib.load('my_recording.wav', sr=sr)
N = len(file)
print(f"Loaded {N} samples at {loaded_sr} Hz")

# ------------------------------------------------------------------
# YIN pitch estimation per frame
# ------------------------------------------------------------------
num_hops = (N - frame_len) // hop_len
num_frames = num_hops + 1

for i in range(num_frames):
    start_sample = i * hop_len
    end_sample = start_sample + frame_len
    frame = file[start_sample:end_sample]

    windowed = frame * np.hanning(frame_len)
    
    f0 = lib.yin(
        windowed,
        fmin=fmin,
        fmax=fmax,
        sr=sr,
        frame_length=frame_len,
        win_length=frame_len,
        hop_length=frame_len,
    )[0]

    f0_contour.append(f0)

    if not np.isnan(f0) and f0 > 0:
        period = sr / f0
    else:
        period = 0

    period_contour.append(period)
    frame_start_sample.append(start_sample)
    frame_time.append((start_sample + frame_len // 2) / sr)

print("First 10 f₀ estimates (Hz):", f0_contour[:10])
print("First 10 periods (samples):", period_contour[:10])

# ------------------------------------------------------------------
# Pitch mark tracking
# ------------------------------------------------------------------
pitch_marks = []

# Find first voiced frame
i0 = next((i for i, p in enumerate(period_contour)
           if min_period <= p <= max_period and p > 0), None)

if i0 is None:
    print("No voiced frames found.")
else:
    center0 = frame_start_sample[i0] + (frame_len // 2)
    period0 = period_contour[i0]
    delta0 = int(0.1 * period0)

    search_start = max(0, center0 - delta0)
    search_end = min(N, center0 + delta0)
    segment = file[search_start:search_end]

    offset = np.argmax(segment)
    m0 = search_start + offset
    pitch_marks.append(m0)

    m_prev = m0

    while True:
        # Determine which frame owns m_prev
        j = int((m_prev - (frame_len // 2)) // hop_len)
        j = max(0, min(j, len(period_contour) - 1))
        Pj = period_contour[j]

        if not (min_period <= Pj <= max_period):
            break

        # Use actual previous crest as reference, not floating guess
        guess_f = m_prev + Pj
        guess = int(round(guess_f))

        delta = int(0.1 * Pj)
        s_start = max(0, guess - delta)
        s_end = min(N, guess + delta)

        segment_next = file[s_start:s_end]
        if len(segment_next) == 0:
            break

        offset = np.argmax(segment_next)
        m_next = s_start + offset

        interval = m_next - m_prev
        if not (min_period <= interval <= max_period):
            break

        pitch_marks.append(m_next)
        m_prev = m_next

# ------------------------------------------------------------------
# Plot waveform and pitch marks
# ------------------------------------------------------------------
pitch_times = [m / sr for m in pitch_marks]
t = np.arange(len(file)) / sr

plt.figure(figsize=(10, 3))
plt.plot(t, file, linestyle=':', color='blue', linewidth=1)

for m in pitch_marks:
    plt.axvline(x=m / sr, color='r', alpha=0.5)

plt.xlim(0, 1.0)
plt.title("Waveform with Stable Pitch Marks (No Drift)")
plt.xlabel("Time (s)")
plt.ylabel("Amplitude")
plt.tight_layout()
plt.show()

# ------------------------------------------------------------------
# Optional: Plot drift (debug)
# ------------------------------------------------------------------
expected = np.arange(len(pitch_marks)) * (sr / 440.0) + pitch_marks[0]
drift = np.array(pitch_marks) - expected
plt.figure()
plt.plot(drift)
plt.title("Cumulative Drift (samples)")
plt.xlabel("Pitch Mark Index")
plt.ylabel("Drift (samples)")
plt.grid(True)
plt.tight_layout()
plt.show()

intervals = np.diff(pitch_marks)    # length = len(pitch_marks) - 1
pitch_hz = sr / intervals           # each pitch_hz[i] = 44100 / intervals[i]
times = [(pitch_marks[i] + pitch_marks[i+1]) / 2 / sr
         for i in range(len(intervals))]
plt.figure(figsize=(8, 2))
plt.plot(times, pitch_hz, '.', markersize=4)
plt.xlabel("Time (s)")
plt.ylabel("Frequency (Hz)")
plt.title("Raw Instantaneous Pitch Contour")
plt.ylim(fmin - 20, fmax + 20)  # e.g. 65–820 Hz
plt.tight_layout()
plt.show()
