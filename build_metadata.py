import pandas as pd
import soundfile as sf

# 1. Read the raw sample. dtype=str keeps IDs as text, so an ID like "123e4"
#    is never turned into a number by accident.
raw = pd.read_csv("data/slr54_sample_raw.csv", dtype=str, encoding="utf-8-sig")

# 2. Measure each clip's length in seconds.
def get_duration(path):
    try:
        return round(sf.info(path).duration, 2)
    except Exception:
        return None   # a missing or corrupted file leaves this blank; we flag it later

raw["duration"] = raw["file_path"].apply(get_duration)

# 3. Fill in the fixed columns and leave the review columns empty.
raw["language_type"] = "Nepali"
raw["source"] = "OpenSLR SLR54 (via Hugging Face: JeevanDai/OpenSLR54-Nepali-ASR-parquet)"
raw["predicted_transcript"] = ""   # filled in by the ASR step
raw["review_status"] = ""          # Pass / Review / Reject, set by quality_check.py
raw["error_type"] = ""
raw["reviewer_notes"] = ""

# 4. Put the columns in the order from your spec and save.
columns = ["clip_id", "file_path", "language_type", "duration", "speaker_id",
           "source", "reference_transcript", "predicted_transcript",
           "review_status", "error_type", "reviewer_notes"]
raw[columns].to_csv("data/audio_metadata.csv", index=False, encoding="utf-8-sig")

print(raw[columns].head())
print("Total clips:", len(raw), "| Missing durations:", raw["duration"].isna().sum())