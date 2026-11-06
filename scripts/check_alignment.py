import re
import pandas as pd

df = pd.read_parquet("data/defectors/jit_bug_prediction_splits/random/test.parquet.gzip")
df["is_bug"] = df["lines"].apply(len) > 0
diffs = df["content"].fillna("")

print("=== PART 1: ODD ROWS ===")
odd = df[~diffs.str.startswith("@@")]
empty = odd["content"].fillna("").str.len() == 0
print("Diffs not starting with @@:", len(odd))
print("  of which empty:", int(empty.sum()))
print("  of which non-empty:", int((~empty).sum()))
print("  odd rows that are bug rows:", int(odd["is_bug"].sum()))
print("\nFirst 80 characters of 5 non-empty odd diffs:")
for text in odd[~empty]["content"].head(5):
    print(repr(text[:80]))
print("\nNon-.py files:")
print(df[~df["filepath"].str.endswith(".py")][["filepath", "is_bug"]])

print("\n=== PART 2: DO THE BUGGY LINES POINT AT ADDED (+) LINES? ===")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")

def added_line_numbers(diff):
    added = set()
    new_no = None
    for line in diff.split("\n"):
        m = HUNK.match(line)
        if m:
            new_no = int(m.group(1))
            continue
        if new_no is None:
            continue
        if line.startswith("+"):
            added.add(new_no)
            new_no += 1
        elif line.startswith("-") or line.startswith("\\"):
            pass
        else:
            new_no += 1
    return added

bug = df[df["is_bug"] & diffs.str.startswith("@@")]
hits = total = rows_ok = 0
for _, row in bug.iterrows():
    added = added_line_numbers(row["content"])
    nums = [int(x) for x in row["lines"]]
    h = sum(1 for x in nums if x in added)
    hits += h
    total += len(nums)
    if h == len(nums):
        rows_ok += 1
print("Bug rows checked:", len(bug))
print("Buggy line numbers that are added lines:", hits, "of", total, f"({100*hits/total:.1f}%)")
print("Rows where ALL buggy lines are added lines:", rows_ok, "of", len(bug))
