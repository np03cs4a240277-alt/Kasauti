"""B0: the baseline. One prompt per change, no chunking, no validation, no recovery."""

import json

from kasauti.llm_client import ask_llm
from kasauti.preprocessor import count_tokens, preprocess

# The instructions come AFTER the diff. If the input is too long, the model
# server cuts off the start of the prompt, so the task must not be at the start.
PROMPT_START = """Below is a change to Python code.
Each line starts with a line number of the NEW file.
Lines marked "+" were added. Lines marked "-" were removed (they have no number).
Other lines are unchanged context.

CHANGE:
"""

PROMPT_END = """

END OF CHANGE.

You are a careful code reviewer. Review the change above.

Look for three kinds of problems:
1. bugs
2. security problems
3. bad error handling

Only report real problems in the added ("+") lines. Do not comment on style.
Report at most 8 findings, the most serious first. Keep each explanation to one sentence.
If you find no real problem, return an empty list.

Answer with JSON only, in exactly this form:
{"findings": [
  {"file": "path/to/file.py", "line_start": 12, "line_end": 14,
   "category": "bug or security or error_handling",
   "severity": "low or medium or high",
   "explanation": "what is wrong and why",
   "evidence": "the code that shows it"}
]}
"""


def build_prompt(diff_text):
    return PROMPT_START + diff_text + PROMPT_END


def parse_findings(text):
    """Return (findings, error). error is None when the answer could be read."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        # remove the ``` lines that some models put around JSON
        lines = [line for line in cleaned.split("\n") if not line.strip().startswith("```")]
        cleaned = "\n".join(lines).strip()
    try:
        data = json.loads(cleaned)
    except ValueError:
        return [], "invalid_json"
    if isinstance(data, dict):
        data = data.get("findings")
    if not isinstance(data, list):
        return [], "bad_format"
    if not all(isinstance(item, dict) for item in data):
        return [], "bad_format"
    return data, None


def review_b0(parsed, config):
    pre = preprocess(parsed)
    result = {
        "version": "B0",
        "status": None,            # "ok", "failed" or "skipped"
        "error": None,
        "findings": [],
        "files": pre["files"],
        "estimated_tokens": pre["tokens"],
        "exceeds_context": False,  # True if prompt + answer probably do not fit in num_ctx
        "prompt_tokens": None,
        "output_tokens": None,
        "seconds": 0.0,
        "cut_off": False,
        "raw_text": "",
    }
    if not pre["text"]:
        result["status"] = "skipped"
        result["error"] = "no_python_changes"
        return result

    prompt = build_prompt(pre["text"])
    settings = config["llm"]
    needed = count_tokens(prompt) + settings["max_output_tokens"]
    result["exceeds_context"] = needed > settings["num_ctx"]

    answer = ask_llm(prompt, config)
    result["prompt_tokens"] = answer["prompt_tokens"]
    result["output_tokens"] = answer["output_tokens"]
    result["seconds"] = answer["seconds"]
    result["cut_off"] = answer["cut_off"]
    result["raw_text"] = answer["text"]

    if answer["error"]:
        result["status"] = "failed"
        result["error"] = answer["error"]
        return result

    findings, error = parse_findings(answer["text"])
    if error:
        result["status"] = "failed"
        result["error"] = error
    else:
        result["status"] = "ok"
        result["findings"] = findings
    return result