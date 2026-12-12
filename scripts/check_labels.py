import pandas as pd

file_path = "data/defectors/jit_bug_prediction_splits/random/test.parquet.gzip"
df = pd.read_parquet(file_path)


def has_bug_label(lines):
    if lines is None:
        return False
    return len(lines) > 0


df["has_bug_label"] = df["lines"].apply(has_bug_label)

# Count file rows
total_rows = len(df)
labeled_rows = int(df["has_bug_label"].sum())
unlabeled_rows = total_rows - labeled_rows

print("File rows:", total_rows)
print("Rows with a bug label:", labeled_rows)
print("Rows without a bug label:", unlabeled_rows)

# Combine rows that belong to the same commit
commit_labels = df.groupby("commit")["has_bug_label"].any()

total_commits = len(commit_labels)
labeled_commits = int(commit_labels.sum())
unlabeled_commits = total_commits - labeled_commits

print("\nCommits:", total_commits)
print("Commits with a bug label:", labeled_commits)
print("Commits without a bug label:", unlabeled_commits)

# Show one example
examples = df[df["has_bug_label"]]

if len(examples) > 0:
    row = examples.iloc[0]
    print("\nExample:")
    print("Repository:", row["repo"])
    print("File:", row["filepath"])
    print("Commit:", row["commit"])
    print("Label line numbers:", list(row["lines"]))