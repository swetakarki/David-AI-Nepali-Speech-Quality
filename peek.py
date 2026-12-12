import pandas as pd

df = pd.read_csv("data/audio_metadata.csv", dtype=str, encoding="utf-8-sig").fillna("")

# True for any transcript containing a Devanagari digit (०-९) or a regular digit (0-9)
has_num = df["reference_transcript"].str.contains("[०-९0-9]")
print("Clips with numerals:", has_num.sum(), "of", len(df))
print(df.loc[has_num, ["clip_id", "reference_transcript"]])

# Spread of clip lengths in seconds (for the short vs long check)
print(df["duration"].astype(float).describe())