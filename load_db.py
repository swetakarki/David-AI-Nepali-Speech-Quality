import sqlite3
import pandas as pd

df = pd.read_csv("data/reviewed_results.csv", dtype=str, encoding="utf-8-sig").fillna("")

# CSVs store everything as text. Convert number columns so SQL can average and sort them.
# errors="coerce" turns blanks into NULL ("no value"), which SQL's AVG() skips.
for c in ["duration", "metadata_completeness", "substitutions", "deletions",
          "insertions", "wer", "cer", "wer_spelled", "cer_spelled"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")

# Turn "True"/"False" text into 1/0, which SQL handles easily.
for c in ["has_numeral", "human_reviewed"]:
    df[c] = (df[c] == "True").astype(int)

conn = sqlite3.connect("data/speech_quality.db")
df.to_sql("clips", conn, if_exists="replace", index=False)   # one table named "clips"
print(pd.read_sql("SELECT COUNT(*) AS rows_loaded FROM clips", conn))
conn.close()