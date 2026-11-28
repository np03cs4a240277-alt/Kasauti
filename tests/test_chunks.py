import kasauti.chunker as chunker
from kasauti.chunker import build_chunks, chunks_for_file
from kasauti.parser import ChangedFile, Hunk, ParsedDiff

SAMPLE = """import os

def first():
    return 1

@decorator
def second():
    return 2

class Box:
    def size(self):
        return 3
"""


def make_file(added):
    hunk = Hunk("@@ -1 +1 @@", "@@ -1 +1 @@\n+x", 1, 1, added, [])
    return ChangedFile("a.py", [hunk])


def test_chunk_for_touched_unit():
    chunks = chunks_for_file(make_file([8]), SAMPLE)
    assert len(chunks) == 1
    assert chunks[0]["name"] == "second"
    assert chunks[0]["kind"] == "unit"
    assert chunks[0]["start"] == 6
    assert chunks[0]["end"] == 8
    assert "    8 +     return 2" in chunks[0]["text"]


def test_untouched_units_are_left_out():
    chunks = chunks_for_file(make_file([8]), SAMPLE)
    names = [c["name"] for c in chunks]
    assert names == ["second"]


def test_module_level_chunk():
    chunks = chunks_for_file(make_file([1]), SAMPLE)
    assert len(chunks) == 1
    assert chunks[0]["kind"] == "module_level"
    assert chunks[0]["text"] == "    1 + import os"


def test_no_source_falls_back_to_diff():
    chunks = chunks_for_file(make_file([1]), None)
    assert chunks[0]["kind"] == "diff_only"
    assert "+x" in chunks[0]["text"]


def test_build_chunks_fetches_each_file(monkeypatch):
    monkeypatch.setattr(chunker, "get_file_at_commit",
                        lambda repo, commit, path: SAMPLE)
    parsed = ParsedDiff(files=[make_file([8])])
    chunks = build_chunks(parsed, "core", "abc123")
    assert len(chunks) == 1
BIG = "def big():\n" + "    x = 1\n" * 300   # lines 1 to 301


def test_big_unit_becomes_a_window(monkeypatch):
    monkeypatch.setattr(chunker, "MAX_CHUNK_TOKENS", 100)
    chunks = chunks_for_file(make_file([150]), BIG)
    assert len(chunks) == 1
    assert chunks[0]["kind"] == "window"
    assert chunks[0]["start"] == 125
    assert chunks[0]["end"] == 175
    assert "  150 +     x = 1" in chunks[0]["text"]


def test_far_apart_changes_give_two_windows(monkeypatch):
    monkeypatch.setattr(chunker, "MAX_CHUNK_TOKENS", 100)
    chunks = chunks_for_file(make_file([100, 300]), BIG)
    assert len(chunks) == 2


def test_long_window_is_cut_into_pieces(monkeypatch):
    monkeypatch.setattr(chunker, "MAX_CHUNK_TOKENS", 100)
    chunks = chunks_for_file(make_file(list(range(2, 302))), BIG)
    assert len(chunks) == 3