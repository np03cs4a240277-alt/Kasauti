import json  # Display the result as JSON
import sys

sys.path.insert(0, "src")  # Find our project code

from kasauti.loader import load_plan, load_rows, build_parsed_commit
from kasauti.config import load_config
from kasauti.b0 import review_b0

plan = load_plan()
pilots = plan[plan["role"] == "pilot"]
pilot = pilots.sort_values("tokens").iloc[0]  # Smallest pilot

rows = load_rows()
selected = rows[rows["commit"] == pilot["commit"]]
parsed = build_parsed_commit(selected)  # Organise the changes

config = load_config()
result = review_b0(parsed, config)  # Run B0 once

print("Commit:", pilot["commit"])
print(json.dumps(result, indent=2))  # Display the result