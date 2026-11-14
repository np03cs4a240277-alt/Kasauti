import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

with open("results/b0_pilot.jsonl", encoding="utf-8") as f:
    results = [json.loads(line) for line in f]

print("All reviews (estimated = our count of the diff text; prompt = what Ollama counted):")
for i, r in enumerate(results, start=1):
    print(f"{i:2}. {r['label']:5} {r['size_group']:2} status={r['status']:6} "
          f"estimated={r['estimated_tokens']:6} prompt={r['prompt_tokens']} "
          f"output={r['output_tokens']} cut_off={r['cut_off']} exceeds={r['exceeds_context']}")

print("\n=== FAILED REVIEWS: WHAT THE MODEL SAID ===")
for i, r in enumerate(results, start=1):
    if r["status"] == "ok":
        continue
    text = r["raw_text"]
    print(f"\n--- Review {i}: {r['label']} {r['size_group']} error={r['error']} ---")
    print("Answer length (characters):", len(text))
    print("START:", text[:500])
    if len(text) > 800:
        print("END:", text[-300:])