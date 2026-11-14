"""Preprocessor: turns a parsed diff into numbered text for the model and counts tokens."""

import tiktoken

_ENCODER = tiktoken.get_encoding("cl100k_base")


def count_tokens(text):
    # cl100k_base is an estimate; the Qwen model counts a little differently
    return len(_ENCODER.encode(text, disallowed_special=()))


def number_hunk(hunk):
    """Return the lines of one hunk with new-file line numbers in front."""
    out = []
    new_no = hunk.target_start
    lines = hunk.text.rstrip("\n").split("\n")
    for line in lines[1:]:                      # lines[0] is the @@ header
        if line.startswith("+"):
            out.append(f"{new_no:>5} + {line[1:]}")
            new_no += 1
        elif line.startswith("-"):
            out.append(f"      - {line[1:]}")   # removed line: no number
        elif line.startswith("\\"):
            continue                            # "\ No newline at end of file"
        else:
            out.append(f"{new_no:>5}   {line[1:]}")
            new_no += 1
    return out


def render_file(changed_file):
    parts = ["FILE: " + changed_file.path]
    for hunk in changed_file.hunks:
        parts.append(hunk.header)
        parts.extend(number_hunk(hunk))
    return "\n".join(parts)


def preprocess(parsed):
    """Return the text for the model plus its size and file names."""
    text = "\n\n".join(render_file(f) for f in parsed.files)
    return {
        "text": text,
        "tokens": count_tokens(text),
        "files": [f.path for f in parsed.files],
        "skipped": parsed.skipped,
    }