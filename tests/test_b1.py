import kasauti.b1 as b1
from kasauti.parser import ParsedDiff

CONFIG = {"llm": {"num_ctx": 8192, "max_output_tokens": 1500}}

CHUNKS = [
    {"file": "a.py", "name": "one", "kind": "unit", "start": 1, "end": 2,
     "text": "    1 +     x = 1"},
    {"file": "a.py", "name": "two", "kind": "unit", "start": 5, "end": 6,
     "text": "    5 +     y = 2"},
]

ONE_FINDING = (
    '{"findings": [{"file": "a.py", "line_start": 1, "line_end": 1, '
    '"category": "bug", "severity": "low", "explanation": "x", "evidence": "y"}]}'
)


def answer(text, error=None):
    return {"text": text, "error": error, "seconds": 1.0,
            "prompt_tokens": 50, "output_tokens": 20, "cut_off": False}


def test_prompt_has_file_name_and_instructions_after_code():
    prompt = b1.build_chunk_prompt(CHUNKS[0])
    assert "FILE: a.py" in prompt
    assert "PART: one" in prompt
    assert prompt.index("x = 1") < prompt.index("careful code reviewer")


def test_findings_from_all_chunks_are_merged(monkeypatch):
    monkeypatch.setattr(b1, "build_chunks", lambda p, r, c: CHUNKS)
    monkeypatch.setattr(b1, "ask_llm", lambda prompt, config: answer(ONE_FINDING))
    result = b1.review_b1(ParsedDiff(), "core", "abc", CONFIG)
    assert result["status"] == "ok"
    assert result["chunks"] == 2
    assert len(result["findings"]) == 2
    assert result["findings"][0]["chunk"] == "one"
    assert result["seconds"] == 2.0


def test_one_failed_chunk_gives_partial(monkeypatch):
    replies = [answer(ONE_FINDING), answer("not json at all")]
    monkeypatch.setattr(b1, "build_chunks", lambda p, r, c: CHUNKS)
    monkeypatch.setattr(b1, "ask_llm", lambda prompt, config: replies.pop(0))
    result = b1.review_b1(ParsedDiff(), "core", "abc", CONFIG)
    assert result["status"] == "partial"
    assert result["chunks_failed"] == 1
    assert len(result["findings"]) == 1


def test_no_chunks_is_skipped(monkeypatch):
    monkeypatch.setattr(b1, "build_chunks", lambda p, r, c: [])
    result = b1.review_b1(ParsedDiff(), "core", "abc", CONFIG)
    assert result["status"] == "skipped"