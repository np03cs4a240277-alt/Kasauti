import json
import sys

sys.path.insert(0, "src")

from kasauti.loader import build_parsed_commit, load_rows

rows = load_rows()

with open("results/b0_pilot.jsonl", encoding="utf-8") as f:
    results = [json.loads(line) for line in f]

total = ok = file_missing = lines_missing = bad_numbers = 0
print("review  label size  exceeds  findings  ok  file_not_in_diff  lines_not_added  unreadable")
for number, r in enumerate(results, start=1):
    parsed = build_parsed_commit(rows[rows["commit"] == r["commit"]])
    added = {}
    for changed in parsed.files:
        added[changed.path] = {n for h in changed.hunks for n in h.added_lines}

    counts = {"ok": 0, "file": 0, "lines": 0, "bad": 0}
    for finding in r["findings"]:
        path = str(finding.get("file", "")).replace("\\", "/")
        try:
            start = int(finding["line_start"])
            end = int(finding["line_end"])
        except (KeyError, TypeError, ValueError):
            counts["bad"] += 1
            continue
        if path not in added:
            counts["file"] += 1
        elif any(n in added[path] for n in range(start, end + 1)):
            counts["ok"] += 1
        else:
            counts["lines"] += 1

    total += len(r["findings"])
    ok += counts["ok"]
    file_missing += counts["file"]
    lines_missing += counts["lines"]
    bad_numbers += counts["bad"]
    print(f"{number:6}  {r['label']:5} {r['size_group']:2}  {str(r['exceeds_context']):7}  "
          f"{len(r['findings']):8}  {counts['ok']:2}  {counts['file']:16}  {counts['lines']:15}  {counts['bad']:10}")

print("\nTotal findings:", total)
print("Finding touches an added line in a file of the diff:", ok)
print("File not in the diff:", file_missing)
print("File is in the diff but the lines are not added lines:", lines_missing)
print("Line numbers missing or unreadable:", bad_numbers)