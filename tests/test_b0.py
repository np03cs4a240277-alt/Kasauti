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