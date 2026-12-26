"""
try_b0_prompt.py
What it does: builds the B0 prompt for the smallest pilot commit
(the code with line numbers, then our instructions) and prints it.
It does NOT call the model.
"""
import sys

sys.path.insert(0, "src")  # so Python can find our kasauti folder

from kasauti.loader import load_plan, load_rows, build_parsed_commit
from kasauti.preprocessor import preprocess

# 1. Pick the smallest pilot commit
plan = load_plan()
pilots = plan[plan["role"] == "pilot"]
smallest = pilots.sort_values("tokens").iloc[0]
commit_id = smallest["commit"]

# 2. Load its changes and turn them into numbered code text
rows = load_rows()
commit_rows = rows[rows["commit"] == commit_id]
parsed = build_parsed_commit(commit_rows)
info = preprocess(parsed)

# 3. What we want the model to do
instructions = """
Review the change for functional correctness problems.
Return only JSON with a "findings" list, maximum 8 findings.
Each finding must contain these fields:
file, line_start, line_end, category, severity, explanation, evidence.
Use an empty findings list if there are no supported problems.
"""

# 4. Join: code first, instructions LAST
prompt = info["text"] + "\n\n" + instructions

# 5. Show it
print("Commit:", commit_id)
print(prompt)