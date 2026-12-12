import hashlib
import os
import re
import unicodedata

import pandas as pd
import soundfile as sf

# ---------- Settings: change these to tighten or loosen the rules ----------
INPUT_CSV = "data/audio_metadata.csv"
OUTPUT_CSV = "data/quality_results.csv"
MIN_SECONDS = 1.0             # clips shorter than this get flagged
MAX_SECONDS = 15.0            # clips longer than this get flagged
WER_REVIEW_THRESHOLD = 0.30   # WER above this goes to a human reviewer
CER_HIGH = 0.60               # above this: High priority for human review
CER_MEDIUM = 0.30             # above this: Medium; at or below: Low
REQUIRED = ["clip_id", "file_path", "language_type", "duration", "speaker_id",
            "source", "reference_transcript", "predicted_transcript"]

# Devanagari digits -> regular digits, so "४" and "4" count as the same thing
DIGIT_MAP = str.maketrans("०१२३४५६७८९", "0123456789")


# ---------- Part 1: text normalization ----------
def normalize_text(text):
    """Make reference and predicted text comparable.
    1. Standardize Unicode form (NFC), so the same letter is always stored the same way.
    2. Turn Devanagari digits into regular digits.
    3. Drop punctuation (including the Nepali danda '।') and invisible characters
       like zero-width joiners, which some transcripts contain.
    4. Collapse extra spaces.
    We keep letters (L), vowel signs/virama (M) and digits (N). Python's \\w would
    wrongly cut Nepali words apart at vowel signs, so we check Unicode categories."""
    text = unicodedata.normalize("NFC", str(text)).lower().translate(DIGIT_MAP)
    kept = []
    for ch in text:
        if ch.isspace():
            kept.append(" ")
        elif unicodedata.category(ch)[0] in ("L", "M", "N"):
            kept.append(ch)
    return " ".join("".join(kept).split())


# ---------- Part 2: counting errors (the heart of WER) ----------
def edit_counts(ref, hyp):
    """Compare two lists (words or characters). Returns (substitutions, deletions, insertions).
    dp[i][j] = fewest edits needed to turn the first i reference items into the first j
    predicted items. Then we walk backwards to see which kind of edit was used."""
    n, m = len(ref), len(hyp)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = i
    for j in range(1, m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j - 1] + cost,   # match or substitution
                           dp[i - 1][j] + 1,           # deletion
                           dp[i][j - 1] + 1)           # insertion
    i, j, subs, dels, ins = n, m, 0, 0, 0
    while i > 0 or j > 0:
        if i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            subs += int(ref[i - 1] != hyp[j - 1])
            i, j = i - 1, j - 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            dels += 1
            i -= 1
        else:
            ins += 1
            j -= 1
    return subs, dels, ins


def hash_file(path):
    """A fingerprint of the file's bytes. Identical audio files have identical fingerprints."""
    try:
        with open(path, "rb") as f:
            return hashlib.md5(f.read()).hexdigest()
    except OSError:
        return ""


# ---------- Part 3: run the checks ----------
df = pd.read_csv(INPUT_CSV, dtype=str, encoding="utf-8-sig").fillna("")
df["duration"] = pd.to_numeric(df["duration"], errors="coerce")

# Optional hand-written spelled-out references for clips whose reference contains digits
if os.path.exists("data/numeral_references.csv"):
    spelled = pd.read_csv("data/numeral_references.csv", dtype=str, encoding="utf-8-sig").fillna("")
    if "number_confirmed" not in spelled.columns:
        spelled["number_confirmed"] = ""     # nobody on this project could confirm by ear
    df = df.merge(spelled[["clip_id", "reference_spelled_out", "number_confirmed"]],
                  on="clip_id", how="left")
    df["reference_spelled_out"] = df["reference_spelled_out"].fillna("")
    df["number_confirmed"] = df["number_confirmed"].fillna("")
else:
    df["reference_spelled_out"] = ""
    df["number_confirmed"] = ""

# Checks that need to see the whole table at once (duplicates)
df["audio_hash"] = df["file_path"].apply(hash_file)
df["duplicate_audio"] = (df["audio_hash"] != "") & df["audio_hash"].duplicated(keep=False)
df["duplicate_clip_id"] = df["clip_id"].duplicated(keep=False)

records = []
for _, row in df.iterrows():
    issues, types, reject = [], [], []

    # Check 1: does the audio file exist, and can it be opened?
    exists = os.path.exists(row["file_path"])
    readable = False
    if exists:
        try:
            readable = sf.info(row["file_path"]).duration > 0
        except Exception:
            readable = False
    if not exists:
        reject.append("audio file missing")
    elif not readable:
        reject.append("audio file unreadable or empty")

    # Check 2: missing metadata fields (and how complete is each row?)
    missing = [c for c in REQUIRED
               if str(row[c]).strip() == "" or pd.isna(row[c])]
    completeness = round(1 - len(missing) / len(REQUIRED), 2)
    if missing:
        issues.append("missing: " + ", ".join(missing))
        types.append("Metadata")
    if row["duplicate_clip_id"]:
        issues.append("duplicate clip_id")
        types.append("Metadata")

    # Check 3: unusually short or long recording
    if pd.notna(row["duration"]) and not (MIN_SECONDS <= row["duration"] <= MAX_SECONDS):
        issues.append(f"duration {row['duration']}s outside {MIN_SECONDS}-{MAX_SECONDS}s")
        types.append("Audio quality")

    # Check 4: duplicate audio
    if row["duplicate_audio"]:
        issues.append("identical audio file appears more than once")
        types.append("Metadata")

    # Check 5: compare predicted vs reference transcript
    ref = normalize_text(row["reference_transcript"])
    hyp = normalize_text(row["predicted_transcript"])
    has_numeral = bool(re.search(r"[0-9]", ref))
    subs = dels = ins = wer = cer = None
    if ref and hyp:
        ref_words, hyp_words = ref.split(), hyp.split()
        subs, dels, ins = edit_counts(ref_words, hyp_words)
        wer = (subs + dels + ins) / len(ref_words)

        # Character error rate: same idea, but per character. It is less harsh when the
        # model just splits or joins words differently (common in Nepali, where endings
        # like -बाट attach to the word).
        ref_chars, hyp_chars = list(ref.replace(" ", "")), list(hyp.replace(" ", ""))
        cs, cd, ci = edit_counts(ref_chars, hyp_chars)
        cer = (cs + cd + ci) / len(ref_chars)

        if wer > WER_REVIEW_THRESHOLD:
            issues.append(f"WER {wer:.2f} above {WER_REVIEW_THRESHOLD}")
            counts = {"Substitution": subs, "Deletion": dels, "Insertion": ins}
            types.append(max(counts, key=counts.get))   # the most common error kind
        if has_numeral and not re.search(r"[0-9]", hyp):
            issues.append("reference has digits, prediction has none (possible number-format mismatch)")
            types.append("Formatting (numerals)")

    # Same scoring, but against the spelled-out reference (numeral clips only)
    wer_spelled = cer_spelled = None
    spelled_ref = normalize_text(row["reference_spelled_out"])
    if spelled_ref and hyp:
        sw = spelled_ref.split()
        a, b, c = edit_counts(sw, hyp.split())
        wer_spelled = round((a + b + c) / len(sw), 3)
        sc = list(spelled_ref.replace(" ", ""))
        a, b, c = edit_counts(sc, list(hyp.replace(" ", "")))
        cer_spelled = round((a + b + c) / len(sc), 3)

    # Decide the status
    if reject:
        status = "Reject"
        issues = reject + issues
    elif issues:
        status = "Review"
    else:
        status = "Pass"

    # Review priority: which flagged clips should a human look at first?
    # For numeral clips we use the better of the two CER scores, so a formatting
    # mismatch alone doesn't push a clip to the top of the queue.
    if status == "Reject":
        priority = "Reject"
    elif status == "Pass":
        priority = "None"
    else:
        scores = [x for x in (cer, cer_spelled) if x is not None]
        c = min(scores) if scores else 1.0
        priority = "High" if c > CER_HIGH else "Medium" if c > CER_MEDIUM else "Low"

    records.append({
        "has_numeral": has_numeral,
        "number_confirmed": row["number_confirmed"],
        "file_exists": exists,
        "audio_readable": readable,
        "metadata_completeness": completeness,
        "substitutions": subs, "deletions": dels, "insertions": ins,
        "wer": None if wer is None else round(wer, 3),
        "cer": None if cer is None else round(cer, 3),
        "wer_spelled": wer_spelled,
        "cer_spelled": cer_spelled,
        "auto_flags": "; ".join(issues),
        "auto_status": status,
        "priority": priority,
        "review_status": status,
        "error_type": "; ".join(dict.fromkeys(types)),   # remove repeats, keep order
    })

# ---------- Part 4: save and summarize ----------
out = df.copy()
results = pd.DataFrame(records, index=df.index)
for col in results.columns:
    out[col] = results[col]
out.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")

print("Saved", OUTPUT_CSV)
print("\nReview status counts:")
print(out["review_status"].value_counts())
print("\nWER by whether the reference contains numerals (descriptive only):")
print(out.groupby("has_numeral")["wer"].agg(["count", "mean", "median"]).round(2))

cmp = out[out["has_numeral"]].copy()
for c in ["wer", "cer", "wer_spelled", "cer_spelled"]:
    cmp[c] = pd.to_numeric(cmp[c], errors="coerce")
print("\nNumeral clips (n=%d). NOTE: spelled-out references are UNVERIFIED drafts." % len(cmp))
print(cmp[["wer", "cer", "wer_spelled", "cer_spelled"]].mean().round(2))
