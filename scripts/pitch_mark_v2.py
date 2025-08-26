import librosa
import numpy as np
import matplotlib.pyplot as plt

# ───────────────
# 1) PARAMETERS
# ───────────────
sr = 44100
fmin = 87.0      # low enough to include 220 Hz and 440 Hz
fmax = 800.0     # well above expected pitch
frame_length = 1024    # ≈ 23 ms window
hop_length   = 256     # ≈ 5.8 ms hop
# Given your sampling rate and pitch bounds:
min_period = int(np.floor(sr / fmax))   # smallest cycle (highest pitch)
max_period = int(np.ceil( sr / fmin))   # largest cycle (lowest pitch)

# frame_ms = 25      
# frame_len = int(sr * frame_ms / 1000)      # ≈1102 samples
# hop_len = frame_len // 2                   # ≈551 samples

# ───────────────
# 2) LOAD AUDIO
# ───────────────
y, _ = librosa.load('my_recording.wav', sr=sr)
print(f"audio file shape: {y.shape}")
N  = len(y)
all_samples = np.arange(N)

# ───────────────
# 3) RUN pYIN
# ───────────────
f0, voiced_flag, voiced_probs = librosa.pyin(
    y,
    fmin=fmin,
    fmax=fmax,
    sr=sr,
    frame_length=frame_length,
    hop_length=hop_length
)

print(f0)

# list of frames which are voiced and not 
is_voiced = ~np.isnan(f0)

# computing the centers of the frames
num_frames = len(f0)
frame_idx = np.arange(num_frames)
frame_starts = librosa.frames_to_samples(frame_idx, hop_length=hop_length)
half_frame = frame_length//2
# or frame_length // 4 ?? 
frame_centers = frame_starts + half_frame

# to deal with unvoiced and voiced frames
runs = []
current_run = []

for i in range(num_frames):
    if is_voiced[i]:
        current_run.append(i)
    else:
        if current_run:
            runs.append(current_run)
            current_run = []
# after the loop, catch any run that goes to the very last frame
if current_run:
    runs.append(current_run)
print(runs)


# 3a) Only compute period where f0 is non‐NaN; otherwise set period to NaN:
period_samples = np.full_like(f0, np.nan)
nonnan = ~np.isnan(f0)
period_samples[nonnan] = sr / f0[nonnan]

# change NANs to zero for the interpolation stage
period_for_interp = period_samples.copy()
nonnan_mask = ~np.isnan(period_samples)
period_for_interp[~nonnan_mask] = 0.0


period_full = np.interp(
    all_samples,
    frame_centers,
    period_for_interp
)

# extra mask for exliminiating NAN framed periods
# If frame i was unvoiced (period_samples[i] == NaN), 
# we don’t want to trust any interpolated value near that frame.
# (1) ‘nonnan’ is True exactly where f0[i] was not NaN:
nonnan = ~np.isnan(f0)

# (2) Build a float array “voiced_frames” from that:
voiced_frames = nonnan.astype(float)  # 1.0 where voiced, 0.0 where f0 was NaN

# (3) Interpolate that into every sample:
voiced_interp = np.interp(
    all_samples, 
    frame_centers, 
    voiced_frames
)

# (4) Build a boolean mask of “voiced” samples:
voiced_mask = (voiced_interp >= 0.5)

# (5) Finally, set period_total to NaN wherever voiced_mask is False:
period_full[~voiced_mask] = np.nan


# ─────────────────────────────────────────────────────────────
# 5) FIND AND PLOT PITCH MOTIFS
# ─────────────────────────────────────────────────────────────
pitch_marks = []
for run in runs:
    # --- 5.2.1) First crest in this run ---
    i0 = run[0]
    center0 = frame_centers[i0]
    P0      = period_samples[i0]
    half0   = max(3, int(0.1 * P0))          # ±10% safety
    lo0     = max(0, center0 - half0)
    hi0     = min(N, center0 + half0)
    seg0    = y[lo0:hi0]
    rel0    = np.argmax(seg0)
    m0      = lo0 + rel0

    # start this run’s list
    marks = [m0]
    m_prev = m0

    # --- 5.2.2) March forward within this run ---
    while True:
        # map m_prev back to a frame index j inside this run
        j = int((m_prev - half_frame) // hop_length)
        j = min(max(j, run[0]), run[-1])

        Pj = period_samples[j]
        if np.isnan(Pj):
            break  # safety check

        # predict next position
        m_est = int(round(m_prev + Pj))
        if m_est >= N:
            break

        # search ±25% of Pj
        delta = max(3, int(0.25 * Pj))
        lo    = max(0, m_est - delta)
        hi    = min(N, m_est + delta)
        if hi <= lo:
            break

        seg = y[lo:hi]
        rel = np.argmax((seg))
        m_next = lo + rel

        # ensure spacing stays in voiced‐period bounds
        interval = m_next - m_prev
        if not (min_period <= interval <= max_period):
            break

        marks.append(m_next)
        m_prev = m_next

    # --- 5.2.3) Add this run’s marks to the global list ---
    pitch_marks.extend(marks)


# 5.3) Plot waveform (tiny gray dots) + pitch marks (red)
t = np.arange(N) / sr  # time‐axis for each sample

plt.figure(figsize=(10, 3))
plt.scatter(t, y, s=1, color='gray', alpha=0.6, label='waveform (samples)')

pm_times = np.array(pitch_marks) / sr
pm_vals  = y[pitch_marks]
plt.scatter(pm_times, pm_vals, s=10, color='red', label='pitch marks')

plt.xlabel('Time (s)')
plt.ylabel('Amplitude')
plt.title('Waveform with Pitch Marks')
plt.legend(loc='upper right')
plt.grid(alpha=0.2)
plt.tight_layout()
plt.show()
