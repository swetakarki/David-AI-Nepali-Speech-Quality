import pandas as pd

df = pd.read_csv("data/quality_results.csv", dtype=str, encoding="utf-8-sig").fillna("")
for col in ["wer", "cer", "substitutions", "deletions", "insertions"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")
df["has_numeral"] = df["has_numeral"] == "True"

print("WER and CER by numeral group:")
print(df.groupby("has_numeral")[["wer", "cer"]].agg(["mean", "median"]).round(2))

print("\nTotal errors across all clips:")
print(df[["substitutions", "deletions", "insertions"]].sum())

num = df[df["has_numeral"]]
no_digit = num["auto_flags"].str.contains("number-format mismatch")
print(f"\nNumeral clips where the prediction had no digits: {no_digit.sum()} of {len(num)}")

print("\nSpot check of the 8 numeral clips:")
for _, r in num.iterrows():
    print(r["clip_id"], "| WER", r["wer"], "| CER", r["cer"])
    print("  ref:", r["reference_transcript"])
    print("  hyp:", r["predicted_transcript"])