import json
import sys
from pathlib import Path

sys.path.insert(0, "src")  # Find our project code

from kasauti.loader import load_plan, load_rows, build_parsed_commit
from kasauti.config import load_config
from kasauti.b0 import review_b0

plan = load_plan()
pilots = plan[plan["role"] == "pilot"]

if len(pilots) != 10:
    raise ValueError("Expected exactly 10 pilot commits")

rows = load_rows()
config = load_config()

output = Path("results/b0_pilot.jsonl")
output.parent.mkdir(exist_ok=True)  # Make the results folder if needed

with output.open("x", encoding="utf-8") as file:
    for pilot in pilots.itertuples(index=False):
        print("Running:", pilot.commit, flush=True)

        selected = rows[rows["commit"] == pilot.commit]
        parsed = build_parsed_commit(selected)

        result = review_b0(parsed, config)  # One request

        # Save the commit information alongside the result
        result.update({
            "commit": pilot.commit,
            "label": pilot.label,
            "repo": pilot.repo,
            "size_group": pilot.size_group,
        })

        file.write(json.dumps(result, ensure_ascii=False) + "\n")
        file.flush()  # Write this result immediately

        print("Status:", result["status"], "Error:", result["error"])

print("Saved:", output)