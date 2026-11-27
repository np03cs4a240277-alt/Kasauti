import subprocess
from pathlib import Path

import yaml

REPOS_DIR = Path("data/repos")
LINKS_PATH = "data/repo_links.yaml"


def repo_url(repo, links_path=LINKS_PATH):
    """Find the GitHub link for a short repo name like 'core'."""
    with open(links_path, encoding="utf-8") as f:
        items = yaml.safe_load(f)
    for item in items:
        url = item["project"]
        if url.rstrip("/").split("/")[-1].lower() == repo.lower():
            return url
    raise ValueError("no link found for repo: " + repo)


def _git(args, cwd):
    return subprocess.run(
        ["git"] + args, cwd=cwd, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )


def fetch_commit(repo, commit):
    """Make sure this one commit is downloaded into data/repos/<repo>."""
    folder = REPOS_DIR / repo
    if not (folder / ".git").exists():
        folder.mkdir(parents=True, exist_ok=True)
        _git(["init"], folder)
        _git(["remote", "add", "origin", repo_url(repo)], folder)
    if _git(["cat-file", "-e", commit + "^{commit}"], folder).returncode == 0:
        return folder  # already downloaded
    result = _git(["fetch", "--depth", "1", "--filter=blob:none", "origin", commit], folder)
    if result.returncode != 0:
        raise RuntimeError("could not fetch " + commit + ": " + result.stderr)
    return folder


def get_file_at_commit(repo, commit, filepath):
    """Return the full text of a file at a commit, or None if it is not there."""
    folder = fetch_commit(repo, commit)
    path = filepath.replace("\\", "/")
    result = _git(["show", commit + ":" + path], folder)
    if result.returncode != 0:
        return None
    return result.stdout