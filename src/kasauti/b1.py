"""B1: B0 plus chunking. One model call per chunk instead of one per commit."""

from kasauti.b0 import PROMPT_END, parse_findings
from kasauti.chunker import build_chunks
from kasauti.llm_client import ask_llm
from kasauti.preprocessor import count_tokens

# Same instructions as B0 (PROMPT_END), placed after the code.
CHUNK_START = """Below is part of a Python file, after a change.
Each line starts with a line number of the NEW file.
Lines marked "+" were added by the change.
Other lines are unchanged code, shown for context.
If the part is a raw diff, lines marked "-" were removed.

"""


def build_chunk_prompt(chunk):
    label = f"FILE: {chunk['file']}\nPART: {chunk['name']}\n\nCHANGE:\n"
    return CHUNK_START + label + chunk["text"] + PROMPT_END


def review_b1(parsed, repo, commit, config):
    chunks = build_chunks(parsed, repo, commit)
    result = {
        "version": "B1",
        "status": None,           # "ok", "partial", "failed" or "skipped"
        "error": None,
        "findings": [],
        "chunks": len(chunks),
        "chunks_failed": 0,
        "chunks_over_context": 0,
        "chunk_log": [],
        "prompt_tokens": 0,
        "output_tokens": 0,
        "seconds": 0.0,
    }
    if not chunks:
        result["status"] = "skipped"
        result["error"] = "no_python_changes"
        return result

    settings = config["llm"]
    for chunk in chunks:
        prompt = build_chunk_prompt(chunk)
        prompt_size = count_tokens(prompt)
        if prompt_size + settings["max_output_tokens"] > settings["num_ctx"]:
            result["chunks_over_context"] += 1

        answer = ask_llm(prompt, config)
        result["seconds"] += answer["seconds"]
        result["prompt_tokens"] += answer["prompt_tokens"] or 0
        result["output_tokens"] += answer["output_tokens"] or 0

        error = answer["error"]
        findings = []
        if not error:
            findings, error = parse_findings(answer["text"])

        log = {"name": chunk["name"], "kind": chunk["kind"],
               "tokens": prompt_size, "error": error,
               "findings": len(findings)}
        if error:
            log["raw_text"] = answer["text"]
            result["chunks_failed"] += 1
        result["chunk_log"].append(log)

        for finding in findings:
            finding["chunk"] = chunk["name"]
            result["findings"].append(finding)

    result["seconds"] = round(result["seconds"], 1)
    if result["chunks_failed"] == 0:
        result["status"] = "ok"
    elif result["chunks_failed"] == len(chunks):
        result["status"] = "failed"
        result["error"] = "all_chunks_failed"
    else:
        result["status"] = "partial"
        result["error"] = "some_chunks_failed"
    return result