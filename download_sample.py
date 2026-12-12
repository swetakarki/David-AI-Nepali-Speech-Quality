from pathlib import Path
import csv
import re
from datasets import load_dataset, Audio

OUT_DIR = Path("data/audio")
TARGET_NUMERAL = 8     # clips whose transcript contains a digit
TARGET_PLAIN = 17      # clips with no digits
MAX_SCAN = 20000       # safety limit so the loop can't run forever
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Matches any Devanagari digit (०-९) or regular digit (0-9)
NUMERAL = re.compile(r"[०-९0-9]")

ds = load_dataset("JeevanDai/OpenSLR54-Nepali-ASR-parquet",
                  split="train", streaming=True)
ds = ds.cast_column("audio", Audio(decode=False))

seen_speakers = set()
rows = []
n_num = n_plain = scanned = 0

for item in ds:
    scanned += 1
    if scanned > MAX_SCAN:
        break

    speaker = item["speaker_id"]
    text = item["transcription"].strip()
    if speaker in seen_speakers or not text:
        continue

    # Decide which group this clip belongs to, and skip it if that group is full.
    has_numeral = bool(NUMERAL.search(text))
    if has_numeral and n_num >= TARGET_NUMERAL:
        continue
    if not has_numeral and n_plain >= TARGET_PLAIN:
        continue

    # Keep this clip.
    seen_speakers.add(speaker)
    clip_id = item["utt_id"]
    file_path = OUT_DIR / f"{clip_id}.flac"
    file_path.write_bytes(item["audio"]["bytes"])
    rows.append({"clip_id": clip_id, "file_path": str(file_path),
                 "speaker_id": speaker, "reference_transcript": text})
    if has_numeral:
        n_num += 1
    else:
        n_plain += 1

    if n_num == TARGET_NUMERAL and n_plain == TARGET_PLAIN:
        break

with open("data/slr54_sample_raw.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print(f"Scanned {scanned} rows. Saved {len(rows)} clips: "
      f"{n_num} with numerals, {n_plain} without.")