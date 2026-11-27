import json

from kasauti import b0
from kasauti.b0 import build_prompt, parse_findings, review_b0
from kasauti.parser import parse_diff

BARE = """@@ -1,3 +1,4 @@
 import os
+import sys
 def main():
-    print("a")
+    print("b")
"""

CONFIG = {
    "llm": {
        "provider": "ollama",
        "model": "m",
        "base_url": "http://x",
        "temperature": 0,
        "timeout_seconds": 5,
        "num_ctx": 8192,
        "max_output_tokens": 500,
    }
}

GOOD = {
    "findings": [
        {
            "file": "pkg/app.py",
            "line_start": 4,
            "line_end": 4,
            "category": "bug",
            "severity": "low",
            "explanation": "e",
            "evidence": "x",
        }
    ]
}


def fake_answer(text="", error=None):
    return {
        "text": text,
        "error": error,
        "seconds": 1.0,
        "prompt_tokens": 50,
        "output_tokens": 20,
        "cut_off": False,
    }


def test_parse_plain_object():
    findings, error = parse_findings(json.dumps(GOOD))
    assert error is None
    assert len(findings) == 1


def test_parse_plain_list():
    findings, error = parse_findings(json.dumps(GOOD["findings"]))
    assert error is None
    assert len(findings) == 1


def test_parse_json_inside_code_fence():
    text = "```json\n" + json.dumps(GOOD) + "\n```"
    findings, error = parse_findings(text)
    assert error is None
    assert len(findings) == 1


def test_parse_empty_findings_is_fine():
    assert parse_findings('{"findings": []}') == ([], None)


def test_parse_invalid_json():
    assert parse_findings("Sure! Here is my review: ...") == ([], "invalid_json")


def test_parse_wrong_shape():
    assert parse_findings('{"oops": 1}') == ([], "bad_format")
    assert parse_findings('"hello"') == ([], "bad_format")


def test_instructions_come_after_the_diff():
    prompt = build_prompt("DIFF TEXT HERE")
    assert "DIFF TEXT HERE" in prompt
    assert prompt.index("DIFF TEXT HERE") < prompt.index("Answer with JSON only")
    assert prompt.rstrip().endswith("]}")


def test_review_ok(monkeypatch):
    monkeypatch.setattr(b0, "ask_llm", lambda prompt, config: fake_answer(json.dumps(GOOD)))
    result = review_b0(parse_diff(BARE, path="pkg/app.py"), CONFIG)
    assert result["version"] == "B0"
    assert result["status"] == "ok"
    assert len(result["findings"]) == 1
    assert result["files"] == ["pkg/app.py"]


def test_review_timeout_is_recorded(monkeypatch):
    monkeypatch.setattr(b0, "ask_llm", lambda prompt, config: fake_answer(error="timeout"))
    result = review_b0(parse_diff(BARE, path="pkg/app.py"), CONFIG)
    assert result["status"] == "failed"
    assert result["error"] == "timeout"


def test_review_invalid_output_is_recorded(monkeypatch):
    monkeypatch.setattr(b0, "ask_llm", lambda prompt, config: fake_answer("not json at all"))
    result = review_b0(parse_diff(BARE, path="pkg/app.py"), CONFIG)
    assert result["status"] == "failed"
    assert result["error"] == "invalid_json"
    assert result["raw_text"] == "not json at all"


def test_review_skipped_when_no_python_changes(monkeypatch):
    def must_not_be_called(prompt, config):
        raise AssertionError("the model must not be called")

    monkeypatch.setattr(b0, "ask_llm", must_not_be_called)
    result = review_b0(parse_diff(""), CONFIG)
    assert result["status"] == "skipped"
    assert result["error"] == "no_python_changes"


def test_review_flags_input_that_does_not_fit(monkeypatch):
    monkeypatch.setattr(b0, "ask_llm", lambda prompt, config: fake_answer('{"findings": []}'))
    small = {"llm": {**CONFIG["llm"], "num_ctx": 10}}
    result = review_b0(parse_diff(BARE, path="pkg/app.py"), small)
    assert result["exceeds_context"] is True