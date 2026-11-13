# Dataset confirmed - Kasauti (Task 1)

Date: 13 November 2026

## 1. Source
- Dataset: Defectors (Mahbub, Shuvo and Rahman, 2023), Zenodo record 7708984, downloaded 6 November 2026.
- Files used: defectors.zip (JIT random split, train + val + test pooled), filtered_bug_inducing_commits.yaml, repo_links.yaml, bug_inducing_commits.zip.
- 24 open-source Python projects. The JIT random split has 213,420 rows (one row = one file changed in one commit); `content` holds the diff for that file.

## 2. What was checked
| Check | Result |
|---|---|
| Diff present and readable | Yes. Only empty rows (about 2.6%) and 7 .pyi stub files were dropped |
| Diff format | Hunks only, no ---/+++ headers, paths use backslashes |
| Parser recipe | Replace \ with /, add "--- a/path" and "+++ b/path", parse with unidiff: 9,735 of 9,735 test-file rows parsed, 0 failures |
| Labels | Empty `lines` = no known bug; non-empty `lines` = bug-inducing |
| Bug-fix mapping | In bug_inducing_commits.zip the left side is the fix commit and the right side the bug-inducing commit. 29,581 of 29,582 bug commits in the pool appear on the right side |
| Pool after filters | 209,964 rows, 88,390 commits: 29,582 bug-inducing and 58,808 clean |

Filters: file ends in .py, diff not empty, at most 30 files per commit, at most 32,000 tokens per commit, repo "freqtrade" excluded (1 commit only).
Eligible commits: 29,325 bug-inducing (with at least one linked fix commit) and 58,566 clean (not inducing any bug; 7 clean-labelled commits that appear as bug-inducing were removed).

## 3. Selection (scripts/select_commits.py, seed 42)
Size groups by total diff tokens of the commit: S 1-1,000; M 1,001-4,000; L 4,001-16,000; XL 16,001-32,000.
Tokens counted with tiktoken cl100k_base (an estimate; the Qwen model uses its own tokenizer).

| Role | Bug | Clean | Notes |
|---|---|---|---|
| Evaluation | 80 | 80 | Per class: S 20, M 20, L 28, XL 12; at most 8 commits per repo per class |
| Pilot | 5 | 5 | Not in the evaluation set; used to tune prompts, timeouts and chunk size |
| Reserve | 20 | 20 | Replacements if a commit cannot be processed |

Both classes were given the same size mix, so size is not linked to the label. Evaluation token size: bug mean 5,626, median 3,867; clean mean 6,000, median 3,722.
The full list is in docs/commit_list.csv (the column fix_commits holds the linked fix commits for bug commits).

## 4. Important finding about the labels
In every one of the 29,582 bug-inducing commits, ALL added lines are labelled as buggy (the share of added lines marked buggy is 1.0 everywhere). So the dataset gives reliable labels at commit and file level, but NOT at line level.

## 5. Planned scoring (to confirm with supervisor)
- Main measure: a bug-inducing commit counts as detected if the review reports at least one validated finding in it. Applied the same way to every version B0 to B5.
- False alarms: validated findings on clean commits, estimated from a manually checked sample (a "clean" commit only means no known bug was traced to it).
- Optional stronger measure: for bug commits, use the fix commit(s) in `fix_commits` and count a finding if it lies in the same function or hunk that the fix changed. This needs the project history for the selected repos (partial clone) and is done only if time allows.

## 6. Limits
- Bug labels come from the SZZ algorithm and contain errors (Rosa et al., 2021); "clean" means only that no known bug was traced to the commit.
- Very large bug-inducing commits are rare (only 26 eligible commits above 16,000 tokens in the whole dataset, because the authors removed huge bug-inducing commits), so XL results rest on 12 bug and 12 clean commits.
- Repo mix differs slightly between bug and clean commits (for example jax only among bug, celery only among clean).
- Token counts are estimates.
- The pool is about one third bug-inducing, which is not the natural rate; this does not matter because a fixed 80/80 set is used.

## 7. Backup plan
Not needed: Defectors downloaded, diffs are usable and the labels are consistent with the bug-fix mapping.
