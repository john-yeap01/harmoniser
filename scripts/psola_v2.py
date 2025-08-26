from pitch_utils import get_pitch_marks
import librosa
import numpy as np 
import matplotlib.pyplot as plt
import soundfile as sf 

# ───────────────
# 1) PARAMETERS
# ───────────────
sr = 44100
fmin = 87.0      # low enough to include 220 Hz and 440 Hz
fmax = 800.0     # well above expected pitch
frame_length = 1024    # ≈ 23 ms window
hop_length   = 256     # ≈ 5.8 ms hop

# frame_ms = 25      
# frame_len = int(sr * frame_ms / 1000)      # ≈1102 samples
# hop_len = frame_len // 2                   # ≈551 samples


n_semitones = 4
alpha =2**(n_semitones/12)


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

# computing the centers of the frames
num_frames = len(f0)
frame_idx = np.arange(num_frames)
frame_starts = librosa.frames_to_samples(frame_idx, hop_length=hop_length)
print(f"frame_starts: {frame_starts}")
half_frame = frame_length//2
frame_centers = frame_starts + half_frame
print(f"frame centers: {frame_centers}")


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



pitch_marks = get_pitch_marks(
    y=y,
    sr=sr,
    f0=f0,
    period_samples=period_samples,
    frame_centers=frame_centers,
    min_f0=fmin,
    max_f0=fmax
)
print(f"Found {len(pitch_marks)} pitch marks.")

# PSOLA GRAIN EXTRACTION

grains = []
centers  = []

for mark in pitch_marks:
    Ti = period_full[mark]
    if np.isnan(Ti):
        continue
    grain_width = max(3, int(round(2*Ti)))
    half_width = grain_width // 2

    start = mark - half_width
    end   = mark + half_width

    if start < 0:
        # pad on the left
        pad_left = -start
        snippet = np.concatenate((np.zeros(pad_left), y[0:end]))
    elif end > N:
        # pad on the right
        pad_right = end - N
        snippet = np.concatenate((y[start:N], np.zeros(pad_right)))
    else:
        snippet = y[start:end]

    w = np.hanning(len(snippet))
    grain = snippet * w

    grains.append(grain)
    centers.append(mark)


# GRAIN ARRANGEMENT
# new periods
T_new = []
for mark in centers:
    T_o = period_full[mark]
    if np.isnan(T_o):
            T_new.append(np.nan)
    else:
        T_new.append(T_o / alpha)

# new centers of the grains
new_centers = [centers[0]]
for i in range(1, len(centers)):
    Ti_new = T_new[i]
    if np.isnan(Ti_new):
        print("break")
        break
    prev = new_centers[-1]
    next_center = int(round(prev+Ti_new))
    new_centers.append(next_center)

last_center = new_centers[-1]
last_grain_length = len(grains[-1])
output_length = last_center + (last_grain_length // 2) + 1
y_out = np.zeros(output_length)

for grain, c in zip(grains, new_centers):
    Nw  = len(grain)
    half = Nw // 2
    start = c - half
    end   = start + Nw

    if start < 0:
        g0 = -start
        y_out[0:end] += grain[g0:]
    elif end > len(y_out):
        g1 = len(y_out) - start
        y_out[start:] += grain[:g1]
    else:
        y_out[start:end] += grain


y_out = y_out / np.max(np.abs(y_out))
# If y_out is longer, trim:
y_out_trimmed = y_out[:N]
# Or, if you prefer to compare full shifted result, pad the original:
y_padded = np.pad(y, (0, max(0, len(y_out) - N)), mode='constant')


# ───────────────
# PLOTTING
# ───────────────
plt.figure(figsize=(10, 4))
t = np.arange(N) / sr
plt.plot(t, y, color='gray', alpha=0.3)

# 1)
for idx in range(min(7, len(grains))):
    grain = grains[idx]
    Nw_i = len(grain)
    half = Nw_i // 2
    mi = centers[idx]
    grain_indices = np.arange(mi - half, mi - half + Nw_i)
    grain_times = grain_indices / sr

    plt.plot(grain_times, grain, '-',
             linewidth=2, label=f'grain {idx}')
plt.legend()
plt.xlabel('Time (s)')
plt.ylabel('Amplitude')
plt.title('First few PSOLA grains over waveform')
plt.grid(alpha=0.2)
plt.show()

# 2) 
plt.figure(figsize=(10, 3))
t_orig = np.arange(len(y)) / sr
t_out  = np.arange(len(y_out_trimmed)) / sr

plt.plot(t_orig, y,     label='original', alpha=0.6)
plt.plot(t_out,  y_out_trimmed, label='pitch-shifted', alpha=0.6)
plt.xlabel('Time (s)')
plt.ylabel('Amplitude')
plt.legend()
plt.title('Waveform Comparison')
plt.tight_layout()
plt.show()


sf.write('shifted.wav', y_out_trimmed, sr)