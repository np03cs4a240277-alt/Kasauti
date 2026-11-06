import pandas as pd

file_path = "data/defectors/jit_bug_prediction_splits/random/test.parquet.gzip"

df = pd.read_parquet(file_path)


# Check whether a record contains line numbers
def has_bug_lines(value):
    if value is None:
        return False

    try:
        return len(value) > 0
    except TypeError:
        return False


df["is_bug"] = df["lines"].apply(has_bug_lines)


print("=" * 60)
print("1. BASIC DATASET INFORMATION")
print("=" * 60)

print("Total rows:", len(df))
print("Rows with non-empty lines:", int(df["is_bug"].sum()))
print("Rows with empty lines:", int((~df["is_bug"]).sum()))

print("\nActual data types in lines column:")
print(df["lines"].apply(type).value_counts())

print("\nExample lines values:")
for value in df["lines"].head(5):
    print(repr(value))


print("\n" + "=" * 60)
print("2. COMMIT INFORMATION")
print("=" * 60)

per_commit = df.groupby("commit")["is_bug"].any()

print("Total commits:", len(per_commit))
print("Commits with non-empty lines:", int(per_commit.sum()))
print("Commits without non-empty lines:", int((~per_commit).sum()))


print("\n" + "=" * 60)
print("3. REPOSITORY INFORMATION")
print("=" * 60)

print(df["repo"].value_counts())


print("\n" + "=" * 60)
print("4. PYTHON FILE CHECK")
print("=" * 60)

python_files = df["filepath"].str.endswith(".py", na=False)

print("Python files:", int(python_files.sum()), "of", len(df))


print("\n" + "=" * 60)
print("5. DIFF FORMAT CHECK")
print("=" * 60)

diffs = df["content"].fillna("")

print(
    "Diffs starting with @@:",
    int(diffs.str.startswith("@@").sum()),
    "of",
    len(df)
)

print("\nDiff length (characters):")
print(diffs.str.len().describe())


print("\n" + "=" * 60)
print("6. NON-EMPTY LINES EXAMPLE")
print("=" * 60)

bug_rows = df[df["is_bug"]]

if not bug_rows.empty:
    bug = bug_rows.iloc[0]

    print("Repository:", bug["repo"])
    print("File:", bug["filepath"])
    print("Commit:", bug["commit"])
    print("Lines:", list(bug["lines"]))
    print("\nDiff:")
    print(bug["content"][:1500])
else:
    print("No records with non-empty lines found.")


print("\n" + "=" * 60)
print("7. EMPTY LINES EXAMPLE")
print("=" * 60)

empty_rows = df[~df["is_bug"]]

if not empty_rows.empty:
    clean = empty_rows.iloc[0]

    print("Repository:", clean["repo"])
    print("File:", clean["filepath"])
    print("Commit:", clean["commit"])
    print("Lines:", clean["lines"])
    print("\nDiff:")
    print(clean["content"][:1500])
else:
    print("No records with empty lines found.")


print("\n" + "=" * 60)
print("LABEL CHECK COMPLETED")
print("=" * 60)
