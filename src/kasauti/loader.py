"""Loader: reads the selected commits and builds one parsed diff per commit."""

import pandas as pd

from kasauti.parser import ParsedDiff, parse_diff


def load_plan(path="docs/commit_list.csv"):
    return pd.read_csv(path)


def load_rows(path="data/selected_rows.parquet"):
    return pd.read_parquet(path)


def build_parsed_commit(commit_rows):
    """Combine all file rows of one commit into one ParsedDiff."""
    merged = ParsedDiff()
    for row in commit_rows.itertuples():
        if not row.content:
            continue
        parsed = parse_diff(row.content, path=row.filepath)
        merged.files.extend(parsed.files)
        merged.skipped.extend(parsed.skipped)
    return merged