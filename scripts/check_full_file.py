import ast
import subprocess
import pandas as pd

COMMIT = "e55702d63528f52d5324cf24d233399b47607c2b"
REPO_DIR = "data/repos/core"

rows = pd.read_parquet("data/selected_rows.parquet")
rows = rows[rows["commit"] == COMMIT]

# take the first changed .py file of this commit
path = None
for p in rows["filepath"]:
    if p.endswith(".py"):
        path = p.replace("\\", "/")
        break
print("file:", path)

# read the full file as it was at that commit
result = subprocess.run(
    ["git", "show", "FETCH_HEAD:" + path],
    cwd=REPO_DIR, capture_output=True, text=True,
    encoding="utf-8", errors="replace",
)
source = result.stdout
print("lines in full file:", len(source.splitlines()))

# find functions and classes with ast
tree = ast.parse(source)
for node in tree.body:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        print(type(node).__name__, node.name, node.lineno, "to", node.end_lineno)