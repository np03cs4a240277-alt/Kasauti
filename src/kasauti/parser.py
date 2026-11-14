"""Parser: turns diff text into structured objects (files, hunks, changed lines)."""

from dataclasses import dataclass, field

from unidiff import PatchSet


@dataclass
class Hunk:
    header: str            # the "@@ -a,b +c,d @@" line
    text: str              # the whole hunk as text (header + lines)
    source_start: int
    target_start: int
    added_lines: list      # line numbers in the NEW file
    removed_lines: list    # line numbers in the OLD file


@dataclass
class ChangedFile:
    path: str
    hunks: list = field(default_factory=list)

    @property
    def added_count(self):
        return sum(len(h.added_lines) for h in self.hunks)

    @property
    def removed_count(self):
        return sum(len(h.removed_lines) for h in self.hunks)


@dataclass
class ParsedDiff:
    files: list = field(default_factory=list)
    skipped: list = field(default_factory=list)   # paths of files that were not kept


def normalize_path(path):
    """Use forward slashes so paths look the same on every computer."""
    return path.replace("\\", "/")


def _with_headers(text, path):
    """Defectors diffs start directly with '@@'. unidiff needs ---/+++ lines first."""
    if not text.endswith("\n"):
        text += "\n"
    return f"--- a/{path}\n+++ b/{path}\n{text}"


def parse_diff(text, path=None, python_only=True):
    """Parse diff text. If the text has no file headers, 'path' must be given."""
    if not text or not text.strip():
        return ParsedDiff()
    if text.startswith("@@"):
        if not path:
            raise ValueError("The diff has no file headers, so a file path is required.")
        text = _with_headers(text, normalize_path(path))

    patch = PatchSet(text)
    result = ParsedDiff()
    for patched_file in patch:
        file_path = normalize_path(patched_file.path)
        if python_only and not file_path.endswith(".py"):
            result.skipped.append(file_path)
            continue
        changed = ChangedFile(path=file_path)
        for h in patched_file:
            added = [line.target_line_no for line in h if line.is_added]
            removed = [line.source_line_no for line in h if line.is_removed]
            hunk_text = str(h)
            changed.hunks.append(
                Hunk(
                    header=hunk_text.split("\n", 1)[0].rstrip(),
                    text=hunk_text,
                    source_start=h.source_start,
                    target_start=h.target_start,
                    added_lines=added,
                    removed_lines=removed,
                )
            )
        result.files.append(changed)
    return result
