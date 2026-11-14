import json
import os
import sys

sys.path.insert(0, "src")

from kasauti.b0 import review_b0
from kasauti.config import load_config
from kasauti.loader import build_parsed_commit, load_plan, load_rows

config = load_config()
plan = load_plan()
rows = load_rows()
pilot = plan[plan["role"] == "pilot"]

results = []
for number, item in enumerate(pilot.itertuples(), start=1):
    parsed = build_parsed_commit(rows[rows["commit"] == item.commit])
    result = review_b0(parsed, config)
    result["commit"] = item.commit
    result["label"] = item.label
    result["repo"] = item.repo
    result["size_group"] = item.size_group
    result["plan_tokens"] = int(item.tokens)
    results.append(result)
    print(
        f"{number:2}. {item.label:5} {item.size_group:2} {item.repo:12} "
        f"tokens={int(item.tokens):6} -> {result['status']:7} {str(result['error'] or ''):15} "
        f"findings={len(result['findings'])} time={result['seconds']}s "
        f"exceeds_context={result['exceeds_context']}",
        flush=True,
    )

os.makedirs("results", exist_ok=True)
with open("results/b0_pilot.jsonl", "w", encoding="utf-8") as f:
    for r in results:
        f.write(json.dumps(r) + "\n")

print("\n=== SUMMARY ===")
ok = [r for r in results if r["status"] == "ok"]
print("Reviews completed:", len(ok), "of", len(results))
for r in results:
    if r["status"] != "ok":
        print("  not completed:", r["label"], r["size_group"], r["error"])
times = [r["seconds"] for r in results]
print("Seconds per review: mean", round(sum(times) / len(times), 1), "| max", max(times))
for label in ["bug", "clean"]:
    group = [r for r in ok if r["label"] == label]
    with_findings = [r for r in group if r["findings"]]
    print(f"{label}: {len(with_findings)} of {len(group)} completed reviews reported at least one finding")
print("Saved results/b0_pilot.jsonl")