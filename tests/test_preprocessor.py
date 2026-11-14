from pathlib import Path

import pandas as pd
import pytest

from kasauti.parser import parse_diff
from kasauti.preprocessor import count_tokens, preprocess

BARE = """@@ -1,3 +1,4 @@
 import os
+import sys
 def main():
-    print("a")
+    print("b")
"""


def test_added_and_context_lines_get_new_file_numbers():
    out = preprocess(parse_diff(BARE, path="pkg/app.py"))
    lines = out["text"].split("\n")
    assert lines[0] == "FILE: pkg/app.py"
    assert "    1   import os" in lines
    assert "    2 + import sys" in lines
    assert "    3   def main():" in lines
    assert '    4 +     print("b")' in lines


def test_removed_lines_have_no_number():
    out = preprocess(parse_diff(BARE, path="pkg/app.py"))
    assert '      -     print("a")' in out["text"].split("\n")


def test_files_and_skipped_are_reported():
    out = preprocess(parse_diff(BARE, path="pkg/app.py"))
    assert out["files"] == ["pkg/app.py"]
    assert out["skipped"] == []


def test_count_tokens_grows_with_text():
    assert count_tokens("hello") > 0
    assert count_tokens("hello world " * 50) > count_tokens("hello world")


def test_empty_diff_gives_empty_text():
    out = preprocess(parse_diff(""))
    assert out["text"] == ""
    assert out["tokens"] == 0


DATA = Path("data/defectors/jit_bug_prediction_splits/random/test.parquet.gzip")


@pytest.mark.skipif(not DATA.exists(), reason="Defectors data not downloaded")
def test_labelled_lines_appear_as_numbered_added_lines():
    df = pd.read_parquet(DATA).head(1000)
    checked = 0
    for row in df.itertuples():
        if not row.filepath.endswith(".py") or not row.content or len(row.lines) == 0:
            continue
        text = "\n" + preprocess(parse_diff(row.content, path=row.filepath))["text"]
        for number in row.lines:
            assert "\n" + f"{int(number):>5} + " in text
        checked += 1
    assert checked > 50