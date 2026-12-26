import json  # Python's JSON reader


def parse_findings(text):
    # Reject input that is not text
    if not isinstance(text, str):
        return [], "invalid_text"

    text = text.strip()  # Remove extra spaces at the edges
    lines = text.splitlines()  # Split text into lines

    # Remove Markdown code markers if present
    if (
        len(lines) >= 2
        and lines[0].strip().lower() in ("```", "```json")
        and lines[-1].strip() == "```"
    ):
        text = "\n".join(lines[1:-1])

    # Try to read the JSON
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return [], "invalid_json"

    # Check that findings is a list
    if not isinstance(data, dict) or not isinstance(data.get("findings"), list):
        return [], "invalid_findings"

    # Each finding should be a Python dictionary
    if any(not isinstance(item, dict) for item in data["findings"]):
        return [], "invalid_finding"

    return data["findings"], None  # Findings and no error