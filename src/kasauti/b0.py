import json  # Python's JSON reader

from kasauti.preprocessor import count_tokens, preprocess
from kasauti.llm_client import ask_llm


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


def review_b0(parsed, config):
    info = preprocess(parsed)  # Prepare the code
    settings = config["llm"]  # Read model settings

    instructions = """
Review the change for functional correctness problems.
Return only JSON with a "findings" list, maximum 8 findings.
Each finding must contain these fields:
file, line_start, line_end, category, severity, explanation, evidence.
Use an empty findings list if there are no supported problems.
"""

    prompt = info["text"] + "\n\n" + instructions

    estimated_tokens = count_tokens(prompt)  # Count the full prompt

    # Check whether the prompt and reply allowance fit
    exceeds_context = (
        estimated_tokens + settings["max_output_tokens"] > settings["num_ctx"]
    )

    answer = ask_llm(prompt, config)  # Send one request

    findings = []
    error = answer["error"]

    if not error and answer["cut_off"]:
        error = "output_cut_off"

    if not error:
        findings, error = parse_findings(answer["text"])

    return {
        "status": "failed" if error else "ok",
        "error": error,
        "findings": findings,
        "estimated_tokens": estimated_tokens,
        "prompt_tokens": answer["prompt_tokens"],
        "output_tokens": answer["output_tokens"],
        "seconds": answer["seconds"],
        "cut_off": answer["cut_off"],
        "exceeds_context": exceeds_context,
        "raw_text": answer["text"],
    }