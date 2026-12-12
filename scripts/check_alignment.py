import re
import pandas as pd

file_path = "data/defectors/jit_bug_prediction_splits/random/test.parquet.gzip"
df = pd.read_parquet(file_path)


def has_bug_label(lines):
    return len(lines) > 0


df["has_bug_label"] = df["lines"].apply(has_bug_label)
diffs = df["content"].fillna("")

# Check rows that do not start like a diff
odd_rows = df[~diffs.str.startswith("@@", na=False)]
empty_rows = odd_rows["content"].fillna("").str.len() == 0

print("Odd rows:", len(odd_rows))
print("Empty odd rows:", int(empty_rows.sum()))
print("Labeled odd rows:", int(odd_rows["has_bug_label"].sum()))

# Count files that do not end in .py
not_python = ~df["filepath"].str.endswith(".py", na=False)
print("Non-.py rows:", int(not_python.sum()))

# The first number after + in a hunk header is its new-file starting line
hunk_pattern = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def added_lines(diff):
    added = set()
    line_number = None

    for line in diff.splitlines():
        match = hunk_pattern.match(line)

        if match:
            line_number = int(match.group(1))
            continue

        if line_number is None:
            continue

        if line.startswith("+"):
            added.add(line_number)
            line_number += 1
        elif line.startswith("-") or line.startswith("\\"):
            continue
        else:
            line_number += 1

    return added


bug_rows = df[df["has_bug_label"] & diffs.str.startswith("@@", na=False)]

total_labels = 0
matching_labels = 0
fully_aligned_rows = 0

for _, row in bug_rows.iterrows():
    added = added_lines(row["content"])
    row_matches = 0

    for number in row["lines"]:
        if int(number) in added:
            row_matches += 1

    total_labels += len(row["lines"])
    matching_labels += row_matches

    if row_matches == len(row["lines"]):
        fully_aligned_rows += 1

print("Labeled rows checked:", len(bug_rows))
print("Label numbers on added lines:", matching_labels, "of", total_labels)
print("Rows with all label numbers on added lines:",
      fully_aligned_rows, "of", len(bug_rows))