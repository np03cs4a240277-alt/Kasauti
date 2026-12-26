"""
try_b0_input.py
What it does: picks the smallest pilot commit, loads its changes,
and prints the commit ID, number of files and estimated tokens.
It does NOT call the model.
"""
import sys

sys.path.insert(0, "src")  # so Python can find our kasauti folder

from kasauti.loader import load_plan, load_rows, build_parsed_commit
from kasauti.preprocessor import preprocess

# 1. Read the commit list and keep only the pilot commits
plan = load_plan()
pilots = plan[plan["role"] == "pilot"]

# 2. Take the pilot with the fewest tokens (the smallest one)
smallest = pilots.sort_values("tokens").iloc[0]
commit_id = smallest["commit"]

# 3. Load the saved diffs and keep only the rows of this commit
rows = load_rows()
commit_rows = rows[rows["commit"] == commit_id]

# 4. Organise the changes, then prepare the text and count tokens
parsed = build_parsed_commit(commit_rows)
info = preprocess(parsed)

# 5. Show the result
print("Commit:", commit_id)
print("Files:", len(info["files"]))
print("Estimated tokens:", info["tokens"])