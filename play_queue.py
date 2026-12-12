import subprocess
import pandas as pd

q = pd.read_csv("data/review_queue.csv", dtype=str, encoding="utf-8-sig")
for _, r in q.head(10).iterrows():
    print(r["clip_id"], r["priority"])
    subprocess.run(["afplay", r["file_path"]])
