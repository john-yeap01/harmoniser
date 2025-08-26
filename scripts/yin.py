import soundfile as sf
import sounddevice as sd
import librosa
y, sr = sf.read('my_recording.wav')        # y: 1-D NumPy array, sr: sample rate
frame_ms = 20
frame_len = int(sr * frame_ms / 1000)
hop_len = frame_len // 2
frames = librosa.util.frame(y, frame_length=frame_len, hop_length=hop_len)
# → shape = (frame_len, n_frames)

fmin = 80
min_lag = int(sr / fmin)