import pandas as pd
import tiktoken
from unidiff import PatchSet

PATH = "data/defectors/jit_bug_prediction_splits/random/test.parquet.gzip"
df = pd.read_parquet(PATH)
df["content"] = df["content"].fillna("")
df["is_bug"] = df["lines"].apply(len) > 0

total = len(df)
df = df[df["filepath"].str.endswith(".py") & (df["content"].str.len() > 0)].copy()
print("Rows kept after filter:", len(df), "of", total)
df["path"] = df["filepath"].str.replace("\\", "/", regex=False)

def build_patch(path, content):
    if not content.endswith("\n"):
        content += "\n"
    return f"--- a/{path}\n+++ b/{path}\n{content}"

print("\n=== PART 1: PARSER TEST ===")
ok = fail = 0
bug_checked = bug_match = 0
errors = []
for _, r in df.iterrows():
    try:
        ps = PatchSet(build_patch(r["path"], r["content"]))
        pf = ps[0]
        added = {l.target_line_no for h in pf for l in h if l.is_added}
        ok += 1
        if r["is_bug"]:
            bug_checked += 1
            if all(int(x) in added for x in r["lines"]):
                bug_match += 1
    except Exception as e:
        fail += 1
        errors.append((r["commit"][:8], r["path"], str(e)[:100]))
print("Parsed OK:", ok, " Failed:", fail)
print("Bug rows where unidiff line numbers match the labels:", bug_match, "of", bug_checked)
for e in errors[:5]:
    print("  error:", e)

print("\n=== PART 2: TOKEN SIZES ===")
enc = tiktoken.get_encoding("cl100k_base")
df["tokens"] = df["content"].apply(lambda t: len(enc.encode(t, disallowed_special=())))
print(df["tokens"].describe(percentiles=[0.5, 0.75, 0.9, 0.95, 0.99]))

bins = [0, 500, 2000, 8000, 32000, float("inf")]
labels = ["1-500", "501-2000", "2001-8000", "8001-32000", ">32000"]
df["size_group"] = pd.cut(df["tokens"], bins=bins, labels=labels)
print("\nRows per size group (bug vs clean):")
print(pd.crosstab(df["size_group"], df["is_bug"]))
