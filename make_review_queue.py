import pandas as pd

df = pd.read_csv("data/quality_results.csv", dtype=str, encoding="utf-8-sig").fillna("")
order = {"Reject": 0, "High": 1, "Medium": 2, "Low": 3}

queue = df[df["priority"].isin(order)].copy()
queue["_order"] = queue["priority"].map(order)
queue["_cer"] = pd.to_numeric(queue["cer"], errors="coerce")
queue = queue.sort_values(["_order", "_cer"], ascending=[True, False])

queue = queue[["clip_id", "priority", "auto_flags", "reference_transcript",
               "predicted_transcript", "wer", "cer", "file_path"]]
# Four empty columns for the human reviewer to fill in
queue["human_reviewer"] = ""      # e.g. "operator (listening only)" or "native reader"
queue["human_status"] = ""        # Pass / Review / Reject
queue["human_error_type"] = ""    # Substitution, Deletion, Insertion, Code-switching, Audio quality, Speaker attribution, Metadata, Formatting (numerals)
queue["human_notes"] = ""         # free-text observations (e.g. "needs native reader")

queue.to_csv("data/review_queue.csv", index=False, encoding="utf-8-sig")
print(queue["priority"].value_counts())
