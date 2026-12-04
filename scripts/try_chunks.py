import sys

sys.path.insert(0, "src")

from kasauti.chunker import build_chunks
from kasauti.loader import build_parsed_commit, load_plan, load_rows
from kasauti.preprocessor import count_tokens

plan = load_plan()
rows = load_rows()
pilot = plan[plan["role"] == "pilot"]

for number, item in enumerate(pilot.itertuples(), start=1):
    parsed = build_parsed_commit(rows[rows["commit"] == item.commit])

    try:
        chunks = build_chunks(parsed, item.repo, item.commit)
    except Exception as error:
        print(f"{number:2}. {item.repo:12} FAILED: {error}")
        continue

    sizes = [count_tokens(c["text"]) for c in chunks]
    kinds = {}
    for c in chunks:
        kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1

    print(
        f"{number:2}. {item.label:5} {item.size_group:2} {item.repo:12} "
        f"diff_tokens={int(item.tokens):6} chunks={len(chunks):3} "
        f"biggest={max(sizes):6} total={sum(sizes):6} kinds={kinds}",
        flush=True,
    )