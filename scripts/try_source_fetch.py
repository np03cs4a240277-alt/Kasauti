import sys
sys.path.insert(0, "src")

from kasauti.source_fetch import get_file_at_commit

COMMIT = "e55702d63528f52d5324cf24d233399b47607c2b"

text = get_file_at_commit("core", COMMIT, "homeassistant\\__main__.py")
print("lines:", len(text.splitlines()))

missing = get_file_at_commit("core", COMMIT, "no/such/file.py")
print("missing file gives:", missing)