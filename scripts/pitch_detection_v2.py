import librosa
import numpy as np
import matplotlib.pyplot as plt
import scipy.signal

# ───────────────
# 1) PARAMETERS
# ───────────────
sr = 44100
fmin = 87.0      # low enough to include 220 Hz and 440 Hz
fmax = 800.0     # well above expected pitch
frame_length = 1024    # ≈ 23 ms window
hop_length   = 256     # ≈ 5.8 ms hop

# ───────────────
# 2) LOAD AUDIO
# ───────────────
y, _ = librosa.load('my_recording.wav', sr=sr)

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

# ───────────────
# 4) TIME AXIS FOR FRAMES
# ───────────────
times = librosa.frames_to_time(np.arange(len(f0)), sr=sr, hop_length=hop_length)

# ───────────────
# 5) OPTIONAL SMOOTHING
# ───────────────
# Replace NaN with 0 for median‐filter to work, then restore NaNs afterward
f0_nonan = np.nan_to_num(f0, nan=0.0)
f0_smooth = scipy.signal.medfilt(f0_nonan, kernel_size=3)
f0_smooth[f0 == 0] = np.nan  # put back NaNs

# ───────────────
# 6) PLOT ONLY “VOICED” FRAMES
# ───────────────
plt.figure(figsize=(10, 4))

# Plot raw pYIN results (with NaNs dropped automatically)
plt.plot(times, f0, '.', label='raw pYIN', color='C0', alpha=0.6, markersize=4)

# Plot smoothed (optional)
plt.plot(times, f0_smooth, '-', label='smoothed (medfilt)', color='C1', linewidth=1)

# Overlay only frames that pYIN is confident are voiced
plt.scatter(times[voiced_flag], f0[voiced_flag],
            c='k', s=10, label='voiced_flag=True', alpha=0.7)

plt.xlabel('Time (s)')
plt.ylabel('Pitch (Hz)')
plt.title('Pitch Contour (pYIN) – looking for 440 Hz')
plt.ylim([fmin - 20, fmax + 20])
plt.grid(alpha=0.3)
plt.legend(loc='upper right')
plt.tight_layout()
plt.show()
