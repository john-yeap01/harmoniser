import numpy as np
import soundfile as sf
from pitch_utils import extract_pitch_marks

# ----------------------------
#  PSOLA: pitch shift up a perfect fifth (× 1.5)
# ----------------------------

# 1) Load the original WAV and convert to mono if needed
waveform, sr = sf.read('my_recording.wav')
if waveform.ndim > 1:
    # average stereo to mono
    waveform = waveform.mean(axis=1)
N = len(waveform)

# 2) PSOLA parameters
target_pitch_ratio = 1.5  # perfect fifth up
frame_ms = 25
fmin = 85
fmax = 800
frame_len = int(sr * frame_ms / 1000)  # e.g. 1102 samples at 44.1 kHz
hop_len = frame_len // 2              # e.g. 551 samples

# 3) Call extract_pitch_marks to get pitch crests + period contour
pm, period_cont, f0_cont, frame_starts, frame_times = extract_pitch_marks(
    'my_recording.wav',
    sr=sr,
    frame_ms=frame_ms,
    fmin=fmin,
    fmax=fmax
)

if not pm:
    print("No voiced crests detected. Exiting.")
    exit(0)

# 4) Precompute each frame's center (integer sample index)
num_frames = len(period_cont)
frame_centers = [fs + (frame_len // 2) for fs in frame_starts]

# 5) Match each crest to its period: build matched_periods = [(k, m_k, best_j, P_k), ...]
matched_periods = []

for k, m_k in enumerate(pm):
    # 5a) Floor formula to guess frame index
    raw = (m_k - (frame_len // 2)) / hop_len
    j_guess = int(np.floor(raw))

    # 5b) Clamp to [0 .. num_frames-1]
    if j_guess < 0:
        j_guess = 0
    elif j_guess >= num_frames:
        j_guess = num_frames - 1

    # 5c) Check nearest center: forward/back neighbors
    best_j = j_guess
    dist_to_guess = abs(m_k - frame_centers[j_guess])

    if j_guess + 1 < num_frames:
        dist_next = abs(m_k - frame_centers[j_guess + 1])
        if dist_next < dist_to_guess:
            best_j = j_guess + 1
            dist_to_guess = dist_next

    if j_guess - 1 >= 0:
        dist_prev = abs(m_k - frame_centers[j_guess - 1])
        if dist_prev < dist_to_guess:
            best_j = j_guess - 1

    # 5d) Get local period P_k
    P_k = period_cont[best_j]
    if P_k <= 0:
        # skip unvoiced or invalid
        continue

    matched_periods.append((k, m_k, best_j, P_k))

#  (Optional) Inspect a few matches
print("First few pitch‐mark matches (crest#, sample, frame#, period):")
for tup in matched_periods[:10]:
    print(f"  crest #{tup[0]} at {tup[1]} → frame {tup[2]}, P = {tup[3]:.2f}")

# 6) Extract & window each PSOLA grain
grains = []
grain_centers = []
grain_half_lengths = []

for (k, m_k, best_j, P_k) in matched_periods:
    # 6.1) Window length = 2× period (rounded)
    L_k = int(round(2 * P_k))
    half_k = L_k // 2

    # 6.2) Raw slice indices
    start = m_k - half_k
    end = m_k + half_k

    # 6.3) Clamp left
    if start < 0:
        shift = -start
        start = 0
        end += shift

    # 6.4) Clamp right
    if end > N:
        overflow = end - N
        end = N
        start -= overflow
        if start < 0:
            start = 0

    # 6.5) Extract segment (length = L_k or slightly smaller at edges)
    segment = waveform[start:end]

    # 6.6) Apply Hann window
    L_actual = len(segment)
    hann_win = np.hanning(L_actual)
    grain = segment * hann_win

    # 6.7) Store
    grains.append(grain)
    grain_centers.append(m_k)
    grain_half_lengths.append(half_k)

# 7) Compute synthesis centers (s_k) using target_pitch_ratio
synth_marks = []
# 7.1) Seed with first crest unchanged
_, m0, _, P0 = matched_periods[0]
synth_marks.append(m0)

# 7.2) Step through the rest
for i in range(1, len(matched_periods)):
    _, mi, _, P_old = matched_periods[i]
    P_new = P_old / target_pitch_ratio
    step = int(round(P_new))
    s_prev = synth_marks[i - 1]
    s_i = s_prev + step
    synth_marks.append(s_i)

# 8) Allocate output buffer
max_half = max(grain_half_lengths)
out_len = synth_marks[-1] + max_half + 1
out = np.zeros(out_len, dtype=np.float32)

# 9) Overlap‐add each windowed grain into output
for i in range(len(grains)):
    grain_i = grains[i]
    half_i = grain_half_lengths[i]
    center = synth_marks[i]

    o_start = center - half_i
    o_end = o_start + len(grain_i)

    # 9.1) Clamp left
    if o_start < 0:
        trim = -o_start
        grain_i = grain_i[trim:]
        o_start = 0

    # 9.2) Clamp right
    o_end = o_start + len(grain_i)
    if o_end > out_len:
        excess = o_end - out_len
        grain_i = grain_i[: -excess]
        o_end = out_len

    # 9.3) Add into buffer
    out[o_start:o_end] += grain_i

# 10) Normalize and write to disk
peak = np.max(np.abs(out))
if peak > 0:
    out = out / peak * 0.99

sf.write('psola_output.wav', out, sr)
print("Wrote pitch‐shifted file: psola_output.wav (perfect fifth up)")
