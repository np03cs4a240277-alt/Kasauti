import pytest
import kasauti.b0 as b0
from kasauti.b0 import parse_findings  # Import our function


def test_plain_json():
    text = '{"findings": [{"file": "a.py"}]}'
    assert parse_findings(text) == ([{"file": "a.py"}], None)


def test_fenced_json():
    text = '```json\n{"findings": []}\n```'
    assert parse_findings(text) == ([], None)


def test_invalid_json():
    assert parse_findings("{bad json") == ([], "invalid_json")


def test_invalid_findings():
    assert parse_findings('{"findings": "oops"}') == ([], "invalid_findings")


def test_invalid_finding():
    assert parse_findings('{"findings": [1]}') == ([], "invalid_finding")


def test_invalid_text():
    assert parse_findings(None) == ([], "invalid_text")


@pytest.fixture
def setup_review(monkeypatch):
    reply = {
        "text": '{"findings": [{"file": "a.py"}]}',
        "error": None,
        "seconds": 1.0,
        "prompt_tokens": 10,
        "output_tokens": 5,
        "cut_off": False,
    }

    calls = []

    def fake_ask(prompt, config):
        calls.append(prompt)  # Record the request
        return reply          # Return our pretend reply

    # Temporarily replace real functions during tests
    monkeypatch.setattr(b0, "ask_llm", fake_ask)
    monkeypatch.setattr(b0, "preprocess", lambda parsed: {"text": "code"})
    monkeypatch.setattr(b0, "count_tokens", lambda text: 10)

    config = {"llm": {"num_ctx": 100, "max_output_tokens": 20}}
    return config, reply, calls


def test_review_ok(setup_review):
    config, reply, calls = setup_review
    result = b0.review_b0(None, config)
    assert result["status"] == "ok"
    assert result["findings"] == [{"file": "a.py"}]
    assert len(calls) == 1


def test_review_timeout(setup_review):
    config, reply, calls = setup_review
    reply["error"] = "timeout"
    result = b0.review_b0(None, config)
    assert result["status"] == "failed"
    assert result["error"] == "timeout"


def test_review_bad_json(setup_review):
    config, reply, calls = setup_review
    reply["text"] = "{bad json"
    result = b0.review_b0(None, config)
    assert result["error"] == "invalid_json"


def test_review_cut_off(setup_review):
    config, reply, calls = setup_review
    reply["cut_off"] = True
    result = b0.review_b0(None, config)
    assert result["error"] == "output_cut_off"


def test_review_context_limit(setup_review):
    config, reply, calls = setup_review
    config["llm"]["num_ctx"] = 25
    result = b0.review_b0(None, config)
    assert result["exceeds_context"] is True
    assert len(calls) == 1