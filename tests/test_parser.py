from pathlib import Path

import pandas as pd
import pytest

from kasauti.parser import parse_diff

BARE = """@@ -1,3 +1,4 @@
 import os
+import sys
 def main():
-    print("a")
+    print("b")
"""

WITH_HEADERS = """diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1,3 +1,4 @@
 import os
+import sys
 def main():
-    print("a")
+    print("b")
diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -1,1 +1,2 @@
 # Title
+More text
"""


def test_bare_hunk_uses_given_path_and_normalizes_it():
    parsed = parse_diff(BARE, path="pkg\\sub\\app.py")
    assert [f.path for f in parsed.files] == ["pkg/sub/app.py"]
    hunk = parsed.files[0].hunks[0]
    assert hunk.added_lines == [2, 4]
    assert hunk.removed_lines == [3]


def test_non_python_files_are_skipped():
    parsed = parse_diff(WITH_HEADERS)
    assert [f.path for f in parsed.files] == ["app.py"]
    assert parsed.skipped == ["README.md"]


def test_python_only_can_be_switched_off():
    parsed = parse_diff(WITH_HEADERS, python_only=False)
    assert len(parsed.files) == 2


def test_empty_text_gives_empty_result():
    parsed = parse_diff("")
    assert parsed.files == [] and parsed.skipped == []


def test_bare_hunk_without_path_raises():
    with pytest.raises(ValueError):
        parse_diff(BARE)


DATA = Path("data/defectors/jit_bug_prediction_splits/random/test.parquet.gzip")


@pytest.mark.skipif(not DATA.exists(), reason="Defectors data not downloaded")
def test_real_rows_parse_and_bug_lines_match():
    df = pd.read_parquet(DATA).head(500)
    checked = 0
    for row in df.itertuples():
        if not row.filepath.endswith(".py") or not row.content:
            continue
        parsed = parse_diff(row.content, path=row.filepath)
        added = {n for f in parsed.files for h in f.hunks for n in h.added_lines}
        assert {int(x) for x in row.lines} <= added
        checked += 1
    assert checked > 400
