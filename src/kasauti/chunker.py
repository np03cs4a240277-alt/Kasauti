
import ast

from kasauti.source_fetch import get_file_at_commit
from kasauti.preprocessor import count_tokens


MAX_CHUNK_TOKENS = 3000   # bigger units are cut into windows
WINDOW_CONTEXT = 25       # lines kept before and after a changed line
WINDOW_MAX_LINES = 120    # no window is longer than this


def find_units(source):
    """Find top-level functions and classes in the source code.

    Returns a list. Each item has a name, a start line and an end line.
    Returns None if the code cannot be parsed.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None

    units = []

    for node in tree.body:
        is_function = isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef)
        )
        is_class = isinstance(node, ast.ClassDef)

        if not (is_function or is_class):
            continue

        start = node.lineno

        if node.decorator_list:
            start = node.decorator_list[0].lineno

        unit = {
            "name": node.name,
            "start": start,
            "end": node.end_lineno
        }

        units.append(unit)

    return units


def units_touched(units, changed_lines):
    """Return the units that contain at least one changed line."""
    touched = []

    for unit in units:
        for line in changed_lines:
            if unit["start"] <= line <= unit["end"]:
                touched.append(unit)
                break

    return touched


def number_lines(source_lines, start, added):
    """Put line numbers in front of each line. Added lines get a + mark."""
    out = []

    for i, text in enumerate(source_lines):
        n = start + i
        mark = "+" if n in added else " "

        out.append(f"{n:>5} {mark} {text}")

    return "\n".join(out)


def chunks_for_file(changed_file, source):
    """Make the chunks for one changed file.

    source is the full text of the file (or None if we could not get it).
    """

    # 1. collect every added line number of this file
    added = set()

    for hunk in changed_file.hunks:
        added.update(hunk.added_lines)

    # 2. if we have no usable source, fall back to the plain diff text
    units = None

    if source is not None:
        units = find_units(source)

    if units is None:
        text = "\n".join(h.text for h in changed_file.hunks)

        return [
            {
                "file": changed_file.path,
                "name": "(diff only)",
                "kind": "diff_only",
                "start": None,
                "end": None,
                "text": text
            }
        ]

    lines = source.splitlines()
    chunks = []
    covered = set()

    # 3. one chunk for each function or class that has a changed line
    for unit in units_touched(units, added):
        part = lines[unit["start"] - 1 : unit["end"]]
        text = number_lines(part, unit["start"], added)

        if count_tokens(text) > MAX_CHUNK_TOKENS:
            chunks.extend(
                window_chunks(changed_file.path, unit, lines, added)
            )
        else:
            chunks.append({
                "file": changed_file.path,
                "name": unit["name"],
                "kind": "unit",
                "start": unit["start"],
                "end": unit["end"],
                "text": text
            })

        covered.update(
            range(unit["start"], unit["end"] + 1)
        )

    # 4. changed lines outside any function or class (imports, constants...)
    leftover = sorted(
        n for n in added
        if n not in covered and n <= len(lines)
    )

    if leftover:
        text = "\n".join(
            number_lines([lines[n - 1]], n, added)
            for n in leftover
        )

        chunks.append(
            {
                "file": changed_file.path,
                "name": "(module level)",
                "kind": "module_level",
                "start": leftover[0],
                "end": leftover[-1],
                "text": text
            }
        )

    return chunks


def build_chunks(parsed, repo, commit):
    """Make the chunks for a whole commit (all changed files)."""
    chunks = []

    for changed_file in parsed.files:
        source = get_file_at_commit(
            repo, commit, changed_file.path
        )

        chunks.extend(
            chunks_for_file(changed_file, source)
        )

    return chunks


def window_chunks(path, unit, lines, added):
    """Cut a big unit into windows around its changed lines."""
    changed = sorted(
        n for n in added
        if unit["start"] <= n <= unit["end"]
    )

    # a window around each changed line; windows that touch are merged
    windows = []

    for n in changed:
        start = max(unit["start"], n - WINDOW_CONTEXT)
        end = min(unit["end"], n + WINDOW_CONTEXT)

        if windows and start <= windows[-1][1] + 1:
            windows[-1][1] = max(windows[-1][1], end)
        else:
            windows.append([start, end])

    # cut windows that are too long into pieces
    chunks = []

    for start, end in windows:
        piece_start = start

        while piece_start <= end:
            piece_end = min(
                end, piece_start + WINDOW_MAX_LINES - 1
            )

            part = lines[piece_start - 1 : piece_end]

            header = (
                f"# partial view of {unit['name']} "
                f"(lines {unit['start']}-{unit['end']})"
            )

            text = header + "\n" + number_lines(
                part, piece_start, added
            )

            chunks.append({
                "file": path,
                "name": unit["name"],
                "kind": "window",
                "start": piece_start,
                "end": piece_end,
                "text": text
            })

            piece_start = piece_end + 1

    return chunks
