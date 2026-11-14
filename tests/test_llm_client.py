import pytest
import requests

from kasauti.config import load_config
from kasauti.llm_client import ask_llm

CONFIG = {
    "llm": {
        "provider": "ollama",
        "model": "test-model",
        "base_url": "http://localhost:11434",
        "temperature": 0,
        "timeout_seconds": 5,
        "num_ctx": 4096,
        "max_output_tokens": 100,
    }
}


class FakeResponse:
    """A stand-in for the answer Ollama would send back."""

    def __init__(self, data, status=200):
        self._data = data
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError("bad status")

    def json(self):
        return self._data


def test_good_answer(monkeypatch):
    def fake_post(url, json, timeout):
        assert url.endswith("/api/chat")
        assert json["options"]["num_ctx"] == 4096
        assert json["options"]["temperature"] == 0
        return FakeResponse({
            "message": {"content": "hello"},
            "prompt_eval_count": 12,
            "eval_count": 3,
            "done_reason": "stop",
        })

    monkeypatch.setattr(requests, "post", fake_post)
    answer = ask_llm("hi", CONFIG)
    assert answer["text"] == "hello"
    assert answer["error"] is None
    assert answer["prompt_tokens"] == 12
    assert answer["output_tokens"] == 3
    assert answer["cut_off"] is False


def test_answer_cut_off_is_reported(monkeypatch):
    def fake_post(url, json, timeout):
        return FakeResponse({"message": {"content": "abc"}, "done_reason": "length"})

    monkeypatch.setattr(requests, "post", fake_post)
    assert ask_llm("hi", CONFIG)["cut_off"] is True


def test_timeout_gives_error_label(monkeypatch):
    def fake_post(url, json, timeout):
        raise requests.exceptions.Timeout()

    monkeypatch.setattr(requests, "post", fake_post)
    answer = ask_llm("hi", CONFIG)
    assert answer["error"] == "timeout"
    assert answer["text"] == ""


def test_server_not_running_gives_error_label(monkeypatch):
    def fake_post(url, json, timeout):
        raise requests.exceptions.ConnectionError()

    monkeypatch.setattr(requests, "post", fake_post)
    assert ask_llm("hi", CONFIG)["error"] == "connection_error"


def test_bad_status_gives_api_error(monkeypatch):
    def fake_post(url, json, timeout):
        return FakeResponse({}, status=500)

    monkeypatch.setattr(requests, "post", fake_post)
    assert ask_llm("hi", CONFIG)["error"].startswith("api_error")


def test_unexpected_reply_shape_gives_bad_response(monkeypatch):
    def fake_post(url, json, timeout):
        return FakeResponse({"oops": 1})

    monkeypatch.setattr(requests, "post", fake_post)
    assert ask_llm("hi", CONFIG)["error"].startswith("bad_response")


def test_other_providers_are_not_built_yet():
    config = {"llm": {**CONFIG["llm"], "provider": "gemini"}}
    with pytest.raises(NotImplementedError):
        ask_llm("hi", config)


def test_real_config_has_the_needed_keys():
    llm = load_config()["llm"]
    for key in ["provider", "model", "base_url", "temperature",
                "timeout_seconds", "num_ctx", "max_output_tokens"]:
        assert key in llm