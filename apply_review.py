import pandas as pd

VALID_STATUS = {"Pass", "Review", "Reject"}
VALID_ERRORS = {"Substitution", "Deletion", "Insertion", "Code-switching",
                "Audio quality", "Speaker attribution", "Metadata",
                "Formatting (numerals)"}

results = pd.read_csv("data/quality_results.csv", dtype=str, encoding="utf-8-sig").fillna("")
queue = pd.read_csv("data/review_queue.csv", dtype=str, encoding="utf-8-sig").fillna("")
reviewed = queue[queue["human_status"].str.strip() != ""]

# 1. Validate: catch typos like "pass" or "Substituion" before they reach the analysis.
problems = []
for _, r in reviewed.iterrows():
    if r["human_status"].strip() not in VALID_STATUS:
        problems.append(f"{r['clip_id']}: bad status '{r['human_status']}'")
    if r["human_status"].strip() == "Pass" and "native" not in r["human_reviewer"].lower():
        problems.append(f"{r['clip_id']}: Pass requires a native-reader reviewer")
    for t in r["human_error_type"].split(";"):
        if t.strip() and t.strip() not in VALID_ERRORS:
            problems.append(f"{r['clip_id']}: bad error type '{t.strip()}'")
if problems:
    print("Fix these in review_queue.csv, then rerun:\n" + "\n".join(problems))
    raise SystemExit

# 2. Merge. The automated status stays in auto_status; the human decision goes in review_status.
results["human_reviewed"] = "False"
results["reviewer"] = ""
for _, r in reviewed.iterrows():
    m = results["clip_id"] == r["clip_id"]
    results.loc[m, "review_status"] = r["human_status"].strip()
    if r["human_error_type"].strip():
        results.loc[m, "error_type"] = r["human_error_type"].strip()
    results.loc[m, "reviewer_notes"] = r["human_notes"]
    results.loc[m, "reviewer"] = r["human_reviewer"]
    results.loc[m, "human_reviewed"] = "True"

results.to_csv("data/reviewed_results.csv", index=False, encoding="utf-8-sig")
print(f"Merged {len(reviewed)} human decisions into data/reviewed_results.csv")
print(results["review_status"].value_counts())
