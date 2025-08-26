import librosa
import numpy as np
import matplotlib.pyplot as plt


def get_pitch_marks(
    y,
    sr,
    f0,
    period_samples,
    frame_centers,
    min_f0=None,
    max_f0=None,
    hop_length = 256
):
    """
    Detect pitch-mark sample indices for an entire waveform, even if it has
    multiple unvoiced/voiced segments.

    Args:
      y               : 1D NumPy array of audio samples
      sr              : sampling rate (Hz)
      f0              : frame-wise pitch in Hz (shape = n_frames; NaN if unvoiced)
      period_samples  : period per frame in samples (shape = n_frames; NaN if unvoiced)
      frame_centers   : center-sample index of each frame (shape = n_frames)
      min_f0, max_f0  : optional pitch bounds in Hz (unvoiced outside)

    Returns:
      pitch_marks     : sorted list of sample indices marking each glottal crest
    """

    N = len(y)
    n_frames = len(f0)

    # 1) Compute min_period and max_period from f0 bounds if provided
    if min_f0 is not None and max_f0 is not None:
        min_period = int(np.floor(sr / max_f0))
        max_period = int(np.ceil( sr / min_f0))
    else:
        # fallback to the extremes present in period_samples
        valid = ~np.isnan(period_samples)
        if not np.any(valid):
            return []
        min_period = int(np.floor(np.nanmin(period_samples)))
        max_period = int(np.ceil( np.nanmax(period_samples)))

    # 2) Identify voiced-frame runs
    is_voiced = ~np.isnan(f0)
    runs = []
    current = []
    for i, voiced in enumerate(is_voiced):
        if voiced:
            current.append(i)
        elif current:
            runs.append(current)
            current = []
    if current:
        runs.append(current)

    pitch_marks = []

    # 3) Process each run independently
    for run in runs:
        # 3.1) Find the first crest m0 in this run
        i0 = run[0]
        center0 = frame_centers[i0]
        P0 = period_samples[i0]
        if np.isnan(P0) or P0 <= 0:
            continue

        delta0 = max(3, int(0.1 * P0))  # ±10%
        lo0 = max(0, center0 - delta0)
        hi0 = min(N, center0 + delta0)
        seg0 = y[lo0:hi0]
        if len(seg0) == 0:
            continue

        m0_rel = np.argmax(np.abs(seg0))
        m0 = lo0 + m0_rel
        marks = [m0]
        m_prev = m0

        # 3.2) March forward within this run
        while True:
            # map m_prev → frame index j, clipped to this run
            j = int((m_prev - (frame_centers[0] - frame_centers[0])) // (frame_centers[1]-frame_centers[0] if len(frame_centers)>1 else hop_length))
            # simpler: find nearest frame center
            j = np.argmin(np.abs(frame_centers[run] - m_prev))
            j = run[j]

            Pj = period_samples[j]
            if np.isnan(Pj) or Pj <= 0:
                break

            m_est = int(round(m_prev + Pj))
            if m_est >= N:
                break

            rad = max(3, int(0.25 * Pj))
            lo = max(0, m_est - rad)
            hi = min(N, m_est + rad)
            if hi <= lo:
                break

            seg = y[lo:hi]
            rel = np.argmax(np.abs(seg))
            m_next = lo + rel

            interval = m_next - m_prev
            if not (min_period <= interval <= max_period):
                break

            marks.append(m_next)
            m_prev = m_next

        # 3.3) Append this run’s marks
        pitch_marks.extend(marks)

    # 4) Return sorted, unique marks
    return sorted(set(pitch_marks))



# worse than get_pitch_marks()
def extract_pitch_marks(
    filepath,
    sr=44100,
    frame_ms=25,
    fmin=85,
    fmax=800
):
    """
    Load an audio file (mono) and compute pitch‐marks using YIN + crest detection.

    Parameters
    ----------
    filepath : str
        Path to the input WAV (or other format readable by librosa).
    sr : int, optional
        Target sample rate (Hz). Default = 44100.
    frame_ms : float, optional
        Frame length in milliseconds. Default = 25 ms.
    fmin : float, optional
        Minimum frequency for YIN (Hz). Default = 85 Hz.
    fmax : float, optional
        Maximum frequency for YIN (Hz). Default = 800 Hz.

    Returns
    -------
    pitch_marks : List[int]
        Sample indices of each detected glottal crest.
    period_contour : List[float]
        Estimated pitch period (in samples) for each analysis frame.
    f0_contour : List[float]
        Raw f₀ estimates (Hz) from librosa.yin, one per frame.
    frame_starts : List[int]
        Starting sample index of each analysis frame.
    frame_times : List[float]
        Time (in seconds) at the center of each analysis frame.
    """
    # Convert frame length (ms) to samples:
    frame_len = int(sr * frame_ms / 1000)
    hop_len = frame_len // 2

    # Convert frequency bounds → period bounds (in samples):
    min_period = int(sr / fmax)
    max_period = int(sr / fmin)

    # Load audio (force mono)
    file, loaded_sr = librosa.load(filepath, sr=sr, mono=True)
    N = len(file)

    period_contour = []
    f0_contour = []
    frame_starts = []
    frame_times = []

    # 1) Compute YIN pitch per frame
    num_hops = (N - frame_len) // hop_len
    num_frames = num_hops + 1

    for i in range(num_frames):
        start_sample = i * hop_len
        end_sample = start_sample + frame_len
        frame = file[start_sample:end_sample]

        # Window before YIN
        windowed = frame * np.hanning(frame_len)

        # librosa.yin returns a 1-element array if frame_length=hop_length=win_length=frame_len
        f0 = librosa.yin(
            windowed,
            fmin=fmin,
            fmax=fmax,
            sr=sr,
            frame_length=frame_len,
            win_length=frame_len,
            hop_length=frame_len
        )[0]

        f0_contour.append(f0)

        if not np.isnan(f0) and f0 > 0:
            period = sr / f0
        else:
            period = 0.0

        period_contour.append(period)
        frame_starts.append(start_sample)
        frame_times.append((start_sample + frame_len // 2) / sr)

    # 2) Crest‐based pitch‐mark tracking
    pitch_marks = []

    # Find first voiced frame index i0
    i0 = next(
        (i for i, p in enumerate(period_contour) if (min_period <= p <= max_period and p > 0)),
        None
    )

    if i0 is None:
        # No voiced frames found
        return [], period_contour, f0_contour, frame_starts, frame_times

    # Center of that first voiced frame
    center0 = frame_starts[i0] + (frame_len // 2)
    period0 = period_contour[i0]
    delta0 = int(0.1 * period0)

    search_start = max(0, center0 - delta0)
    search_end = min(N, center0 + delta0)
    segment = file[search_start:search_end]

    # First crest
    offset = np.argmax(segment)
    m0 = search_start + offset
    pitch_marks.append(m0)
    m_prev = m0

    while True:
        # Determine the frame index j owning m_prev
        j = int((m_prev - (frame_len // 2)) // hop_len)
        j = max(0, min(j, len(period_contour) - 1))
        Pj = period_contour[j]

        if not (min_period <= Pj <= max_period and Pj > 0):
            break

        # Guess next crest at m_prev + Pj
        guess = int(round(m_prev + Pj))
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

    return pitch_marks, period_contour, f0_contour, frame_starts, frame_times
