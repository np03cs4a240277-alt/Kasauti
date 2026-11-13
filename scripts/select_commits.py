import yaml
import pandas as pd
from pathlib import Path

SEED = 42
CAP = 8
GROUP_ORDER = ["XL", "L", "M", "S"]
QUOTA = {
    "eval":    {"S": 20, "M": 20, "L": 28, "XL": 12},
    "pilot":   {"S": 1,  "M": 2,  "L": 1,  "XL": 1},
    "reserve": {"S": 5,  "M": 5,  "L": 5,  "XL": 5},
}
Loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

commits = pd.read_parquet("data/commit_pool.parquet")
commits["size_group"] = pd.cut(
    commits["tokens"], bins=[0, 1000, 4000, 16000, 32000], labels=["S", "M", "L", "XL"]
).astype(str)
commits = commits[
    (commits["repo"] != "freqtrade") & (commits["n_files"] <= 30) & (commits["tokens"] <= 32000)
]

fixes = {}
folder = Path("data/bug_inducing_commits/bug_inducing_commits")
for f in sorted(folder.glob("*.yaml")):
    data = yaml.load(f.read_text(encoding="utf-8"), Loader=Loader)
    for fix, inducing_list in data.items():
        for ind in (inducing_list or []):
            fixes.setdefault(str(ind), []).append(str(fix))
inducing_all = set(fixes)

bug_pool = commits[commits["is_bug"] & commits["commit"].isin(fixes)]
clean_pool = commits[~commits["is_bug"] & ~commits["commit"].isin(inducing_all)]
print("Eligible bug commits:", len(bug_pool), " Eligible clean commits:", len(clean_pool))
print("bug:  ", bug_pool["size_group"].value_counts().to_dict())
print("clean:", clean_pool["size_group"].value_counts().to_dict())

rows = []
for label, pool in [("bug", bug_pool), ("clean", clean_pool)]:
    shuffled = pool.sample(frac=1, random_state=SEED)
    used = set()
    repo_count = {}
    for role in ["eval", "pilot", "reserve"]:
        for group in GROUP_ORDER:
            quota = QUOTA[role][group]
            taken = 0
            for r in shuffled[shuffled["size_group"] == group].itertuples():
                if taken >= quota:
                    break
                if r.commit in used:
                    continue
                if role == "eval" and repo_count.get(r.repo, 0) >= CAP:
                    continue
                used.add(r.commit)
                if role == "eval":
                    repo_count[r.repo] = repo_count.get(r.repo, 0) + 1
                taken += 1
                rows.append({
                    "commit": r.commit, "repo": r.repo, "label": label, "role": role,
                    "size_group": group, "tokens": r.tokens, "n_files": r.n_files,
                    "n_added": r.n_added, "fix_commits": ";".join(fixes.get(r.commit, [])),
                })
            if taken < quota:
                print(f"WARNING: {label} {role} {group}: wanted {quota}, got {taken}")

out = pd.DataFrame(rows)
assert out["commit"].is_unique
out.to_csv("docs/commit_list.csv", index=False)

print("\nSelected rows per role and label:")
print(pd.crosstab(out["role"], out["label"]))
ev = out[out["role"] == "eval"]
print("\nEvaluation set per size group:")
print(pd.crosstab(ev["size_group"], ev["label"]))
print("\nEvaluation set token sizes:")
print(ev.groupby("label")["tokens"].describe())
print("\nEvaluation set per repo:")
print(pd.crosstab(ev["repo"], ev["label"]))
print("\nSaved docs/commit_list.csv")
