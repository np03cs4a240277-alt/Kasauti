import json
import os
import sys

sys.path.insert(0, "src")

from kasauti.b1 import review_b1
from kasauti.config import load_config
from kasauti.loader import build_parsed_commit, load_plan, load_rows


def added_lines_by_file(parsed):
    table = {}
    for changed_file in parsed.files:
        lines = set()
        for hunk in changed_file.hunks:
            lines.update(hunk.added_lines)
        table[changed_file.path] = lines
    return table


def location_ok(finding, table):
    """True if the finding points at lines that were really added."""
    path = str(finding.get("file", "")).replace("\\", "/")
    try:
        start = int(finding["line_start"])
        end = int(finding.get("line_end", start))
    except (KeyError, TypeError, ValueError):
        return False
    added = table.get(path, set())
    return any(n in added for n in range(start, end + 1))


def count_ok(findings, table):
    return sum(1 for f in findings if location_ok(f, table))


config = load_config()
plan = load_plan()
rows = load_rows()
pilot = plan[plan["role"] == "pilot"]

# the saved B0 results, by commit
b0_by_commit = {}
with open("results/b0_pilot.jsonl", encoding="utf-8") as f:
    for line in f:
        r = json.loads(line)
        b0_by_commit[r["commit"]] = r

os.makedirs("results", exist_ok=True)
out = open("results/b1_pilot.jsonl", "w", encoding="utf-8")

results = []
for number, item in enumerate(pilot.itertuples(), start=1):
    parsed = build_parsed_commit(rows[rows["commit"] == item.commit])
    table = added_lines_by_file(parsed)

    b1 = review_b1(parsed, item.repo, item.commit, config)
    b0 = b0_by_commit[item.commit]

    b1["commit"] = item.commit
    b1["label"] = item.label
    b1["repo"] = item.repo
    b1["size_group"] = item.size_group
    b1["valid_location"] = count_ok(b1["findings"], table)
    b0_valid = count_ok(b0["findings"], table)
    results.append((b1, b0, b0_valid))
    out.write(json.dumps(b1) + "\n")
    out.flush()

    print(
        f"{number:2}. {item.label:5} {item.size_group:2} {item.repo:8} "
        f"B1 {b1['status']:7} chunks={b1['chunks']:3} failed={b1['chunks_failed']} "
        f"findings={len(b1['findings']):3} valid={b1['valid_location']:3} "
        f"time={b1['seconds']:6}s | "
        f"B0 {b0['status']:6} findings={len(b0['findings']):2} valid={b0_valid:2} "
        f"time={b0['seconds']}s",
        flush=True,
    )
out.close()

print("\n=== SUMMARY ===")
for name, index in [("B1", 0), ("B0", 1)]:
    runs = [r[index] for r in results]
    done = [r for r in runs if r["status"] in ("ok", "partial")]
    total = sum(len(r["findings"]) for r in runs)
    if index == 0:
        valid = sum(r["valid_location"] for r in runs)
    else:
        valid = sum(r[2] for r in results)
    seconds = sum(r["seconds"] for r in runs)
    print(f"{name}: reviews finished {len(done)} of {len(runs)}, "
          f"findings {total}, on added lines {valid}, total seconds {round(seconds)}")
    for label in ["bug", "clean"]:
        group = [r for r in done if r["label"] == label]
        hit = [r for r in group if r["findings"]]
        print(f"   {label}: {len(hit)} of {len(group)} reviews reported at least one finding")
print("Saved results/b1_pilot.jsonl")