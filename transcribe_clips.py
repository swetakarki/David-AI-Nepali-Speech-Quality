import pandas as pd
import soundfile as sf
from faster_whisper import WhisperModel

# 1. Load the metadata (everything as text; blanks become empty strings).
df = pd.read_csv("data/audio_metadata.csv", dtype=str, encoding="utf-8-sig").fillna("")

# 2. Load the model (already downloaded). CPU + int8 is the reliable choice on a laptop.
model = WhisperModel("small", device="cpu", compute_type="int8")

predictions = []
for path in df["file_path"]:
    # 3. Read the audio ourselves with soundfile instead of letting faster-whisper do it.
    audio, sample_rate = sf.read(path, dtype="float32")
    if audio.ndim > 1:                 # if stereo, average to a single channel
        audio = audio.mean(axis=1)

    # Whisper expects 16,000 Hz audio. If a clip differs, skip it and say so.
    if sample_rate != 16000:
        print(f"WARNING: {path} is {sample_rate} Hz, expected 16000. Skipping.")
        predictions.append("")
        continue

    # 4. Transcribe. language="ne" tells the model the audio is Nepali.
    segments, info = model.transcribe(audio, language="ne", beam_size=5)
    text = " ".join(seg.text.strip() for seg in segments)
    predictions.append(text)
    print(path, "->", text)

# 5. Save the predictions into the predicted_transcript column.
df["predicted_transcript"] = predictions
df.to_csv("data/audio_metadata.csv", index=False, encoding="utf-8-sig")
print("Done.")