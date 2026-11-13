import time
import pandas as pd
import tiktoken

BASE = "data/defectors/jit_bug_prediction_splits/random/"
COLS = ["commit", "repo", "filepath", "content", "lines"]
enc = tiktoken.get_encoding("cl100k_base")

parts = []
for name in ["test", "val", "train"]:
    start = time.time()
    df = pd.read_parquet(BASE + name + ".parquet.gzip", columns=COLS)
    n_before = len(df)
    df["content"] = df["content"].fillna("")
    df = df[df["filepath"].str.endswith(".py") & (df["content"].str.len() > 0)].copy()
    df["tokens"] = df["content"].apply(lambda t: len(enc.encode(t, disallowed_special=())))
    df["n_added"] = df["content"].apply(lambda t: t.count("\n+"))
    df["n_buggy"] = df["lines"].apply(len)
    df["is_bug"] = df["n_buggy"] > 0
    df["split"] = name
    parts.append(df[["commit", "repo", "filepath", "tokens", "n_added", "n_buggy", "is_bug", "split"]])
    print(f"{name}: {n_before} rows read, {len(df)} kept, {time.time()-start:.0f} s", flush=True)
    del df

rows = pd.concat(parts, ignore_index=True)
print("\nTotal rows kept:", len(rows))
print("Duplicate (commit, filepath) rows:", int(rows.duplicated(["commit", "filepath"]).sum()))

commits = rows.groupby("commit").agg(
    repo=("repo", "first"),
    n_files=("filepath", "count"),
    tokens=("tokens", "sum"),
    n_added=("n_added", "sum"),
    n_buggy=("n_buggy", "sum"),
    is_bug=("is_bug", "any"),
).reset_index()

rows.to_parquet("data/row_pool.parquet")
commits.to_parquet("data/commit_pool.parquet")

print("\n=== COMMITS ===")
print("Total commits:", len(commits))
print("Bug-inducing:", int(commits["is_bug"].sum()), " Clean:", int((~commits["is_bug"]).sum()))

print("\nFiles per commit:")
print(commits["n_files"].describe())

bins = [0, 500, 2000, 8000, 32000, float("inf")]
labels = ["1-500", "501-2000", "2001-8000", "8001-32000", ">32000"]
commits["size_group"] = pd.cut(commits["tokens"], bins=bins, labels=labels)
print("\nCommits per size group (commit total tokens):")
print(pd.crosstab(commits["size_group"], commits["is_bug"]))

print("\nCommits per repo:")
print(pd.crosstab(commits["repo"], commits["is_bug"]))

bug = commits[commits["is_bug"]]
print("\nShare of added lines marked buggy, bug commits only:")
print((bug["n_buggy"] / bug["n_added"]).describe())
