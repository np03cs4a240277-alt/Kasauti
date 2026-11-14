from pathlib import Path

import pytest

from kasauti.loader import build_parsed_commit, load_plan, load_rows

ROWS = Path("data/selected_rows.parquet")


@pytest.mark.skipif(not ROWS.exists(), reason="run scripts/extract_selected.py first")
def test_every_selected_commit_gives_the_planned_python_files():
    plan = load_plan()
    rows = load_rows()
    expected = plan.set_index("commit")["n_files"]
    for commit in plan["commit"]:
        parsed = build_parsed_commit(rows[rows["commit"] == commit])
        assert len(parsed.files) == expected[commit]
        assert all(f.path.endswith(".py") for f in parsed.files)