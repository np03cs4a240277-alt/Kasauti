import yaml
import pandas as pd
from pathlib import Path

Loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

pool = pd.read_parquet("data/commit_pool.parquet", columns=["commit", "is_bug"])
bug_set = set(pool.loc[pool["is_bug"], "commit"])
clean_set = set(pool.loc[~pool["is_bug"], "commit"])

folder = Path("data/bug_inducing_commits/bug_inducing_commits")
keys_all, vals_all = set(), set()
empty_keys = 0
for f in sorted(folder.glob("*.yaml")):
    data = yaml.load(f.read_text(encoding="utf-8"), Loader=Loader)
    for k, lst in data.items():
        keys_all.add(str(k))
        if lst:
            vals_all.update(str(v) for v in lst)
        else:
            empty_keys += 1

def report(name, s):
    n = len(s)
    b = len(s & bug_set)
    c = len(s & clean_set)
    print(f"{name}: {n} unique hashes | in BUG pool: {b} ({100*b/n:.1f}%) | in CLEAN pool: {c} ({100*c/n:.1f}%) | not in pool: {n-b-c} ({100*(n-b-c)/n:.1f}%)")

print("Keys with an empty list:", empty_keys)
report("LEFT side (keys)  ", keys_all)
report("RIGHT side (lists)", vals_all)
print("Hashes on both sides:", len(keys_all & vals_all))
