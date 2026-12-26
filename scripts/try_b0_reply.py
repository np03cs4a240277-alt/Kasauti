"""
try_b0_reply.py
What it does: builds the B0 prompt for the smallest pilot commit,
sends it to Ollama ONCE, and prints the raw reply and the numbers.
"""
import sys

sys.path.insert(0, "src")  # so Python can find our kasauti folder

from kasauti.loader import load_plan, load_rows, build_parsed_commit
from kasauti.preprocessor import preprocess
from kasauti.config import load_config
from kasauti.llm_client import ask_llm

# 1. Pick the smallest pilot commit and prepare its numbered code
plan = load_plan()
pilots = plan[plan["role"] == "pilot"]
smallest = pilots.sort_values("tokens").iloc[0]
commit_id = smallest["commit"]

rows = load_rows()
commit_rows = rows[rows["commit"] == commit_id]
parsed = build_parsed_commit(commit_rows)
info = preprocess(parsed)

# 2. Build the prompt: code first, instructions last
instructions = """
Review the change for functional correctness problems.
Return only JSON with a "findings" list, maximum 8 findings.
Each finding must contain these fields:
file, line_start, line_end, category, severity, explanation, evidence.
Use an empty findings list if there are no supported problems.
"""
prompt = info["text"] + "\n\n" + instructions

# 3. Send it to Ollama once
config = load_config()
answer = ask_llm(prompt, config)

# 4. Show what came back
print("Commit:", commit_id)
print("Raw reply:", answer["text"])
print("Error:", answer["error"])
print("Seconds:", answer["seconds"])
print("Prompt tokens:", answer["prompt_tokens"])
print("Output tokens:", answer["output_tokens"])
print("Cut off:", answer["cut_off"])