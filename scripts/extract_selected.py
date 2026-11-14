import pandas as pd

BASE = "data/defectors/jit_bug_prediction_splits/random/"
plan = pd.read_csv("docs/commit_list.csv")
hashes = plan["commit"].tolist()
print("Commits wanted:", len(hashes))

parts = []
for name in ["test", "val", "train"]:
    df = pd.read_parquet(
        BASE + name + ".parquet.gzip",
        columns=["commit", "repo", "filepath", "content", "lines"],
        filters=[("commit", "in", hashes)],
    )
    print(name, "rows found:", len(df), flush=True)
    parts.append(df)

rows = pd.concat(parts, ignore_index=True)
rows["lines"] = rows["lines"].apply(lambda x: [int(n) for n in x])
rows.to_parquet("data/selected_rows.parquet")

print("\nTotal rows saved:", len(rows))
found = set(rows["commit"])
missing = [h for h in hashes if h not in found]
print("Commits found:", len(found), "| missing:", len(missing))

usable = rows[rows["filepath"].str.endswith(".py") & (rows["content"].str.len() > 0)]
counts = usable.groupby("commit").size()
plan_files = plan.set_index("commit")["n_files"]
mismatch = [h for h in hashes if counts.get(h, 0) != plan_files[h]]
print("Commits whose usable .py file count differs from the plan:", len(mismatch))

label = plan.set_index("commit")["label"]
has_lines = rows.groupby("commit")["lines"].apply(lambda s: any(len(x) > 0 for x in s))
wrong = [h for h in found if has_lines[h] != (label[h] == "bug")]
print("Commits whose bug/clean label disagrees with the rows:", len(wrong))
print("\nCommits per role and label:")
print(pd.crosstab(plan["role"], plan["label"]))