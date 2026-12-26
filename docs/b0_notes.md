# B0 Step 1
I ran Get-Content on parser.py, preprocessor.py, llm_client.py and loader.py.
I wrote docs/b0_notes.md.
I learned how the loader, parser, preprocessor and model client connect.
No B0 code was written in this step.

1. parser.py — Understands changes
A diff is a record of changes to code. + means added and - means removed.
1. parse_diff() reads the diff. Turning text into structured data is called parsing.
2. Hunk stores one section of changed code.
3. ChangedFile stores a file's path and its hunks.
4. ParsedDiff holds the files that were kept and paths that were skipped.
5. The parser gives structured changes to the preprocessor.

2. preprocessor.py — Prepares text for the model
1. number_hunk() adds line numbers to the changed code.
2. render_file() combines the sections of one file into text.
3. count_tokens() estimates the number of tokens. Tokens are small pieces of text the model reads.
4. preprocess() combines the files and returns text, token count, file names and skipped paths.
5. B0 can use this text to prepare its model request.

3. llm_client.py — Talks to Ollama
1. ask_llm(prompt, config) accepts a prompt, which is the text we send to the model.
2. It reads the model settings from your configuration.
3. It sends the prompt to Ollama and receives a response.
4. Ollama's response uses JSON, a text format with named fields, such as {"error": null}.
5. It returns the answer text, time taken, token counts, error and cut_off flag.
cut_off means the model reported that its answer reached the output limit. Cutting text short is called truncation.

The context window is the model's working space for tokens. Your configured window is 8,192 tokens.

4. loader.py — Loads your dataset
1. load_plan() reads docs/commit_list.csv.
2. load_rows() reads data/selected_rows.parquet.
3. build_parsed_commit() takes the rows belonging to one commit.
4. It calls parse_diff() for each file's changes.
5. It combines those files into one ParsedDiff.


How they connect
loader.py
    ↓
parser.py
    ↓
preprocessor.py
    ↓
B0 prepares the prompt (later)
    ↓
llm_client.py
    ↓
Ollama response



## B0 Step 2
I ran python scripts/try_b0_input.py using my venv.
I wrote scripts/try_b0_input.py.
I loaded one pilot commit and counted its files and estimated tokens.
No model request was made.


## B0 Step 3
I wrote scripts/try_b0_prompt.py.
I ran python scripts/try_b0_prompt.py.
The script printed the code changes followed by the instructions.

## B0 Step 4
I wrote scripts/try_b0_reply.py.
I ran python scripts/try_b0_reply.py.
I sent one prompt to Ollama and inspected the raw reply and request information.

## result of step 4
The B0 pipeline works. The request succeeded in 19.47 s with no error: 695 prompt tokens, 790 output tokens, and not cut off. But the answer is poor. The model wrapped the JSON in markdown fences, returned the maximum 8 findings with four of them duplicates, labelled everything "Code Refactoring / Low" instead of functional problems, and quoted a comment that is not in some of the files. A successful request does not mean correct findings.

## B0 Step 5A
I wrote src/kasauti/b0.py with parse_findings().
It reads JSON and handles Markdown code markers.
It returns findings and an error message when needed.

## B0 Step 5B
I wrote tests/test_b0.py.
I ran python -m pytest .\tests\test_b0.py -q.
I tested normal JSON, fenced JSON and invalid inputs.

## B0 Step 6A
I added review_b0() to src/kasauti/b0.py.
I checked the function with the Python import command.
The function prepares one prompt and returns a structured result.

In more detail: it adds review_b0(), the main B0 function. It joins everything you built so far. You give it one parsed commit, and it does the whole review and returns one result.

What the code does, in order:

preprocess(parsed) turns the commit into numbered code text.
It adds the instructions after the code, to make the prompt.
count_tokens(prompt) estimates the prompt size. exceeds_context is True if prompt tokens plus the 1,500-token reply allowance is more than 8,192. It is a warning flag only, because B0 still sends the request and records the flag.
ask_llm(prompt, config) sends one request to Ollama.
If there is no error and the reply was not cut off, parse_findings() reads the findings.
It returns a dictionary: status (ok or failed), error, findings, token counts, seconds, cut_off, exceeds_context and the raw reply.



## B0 Step 6B: Test review_b0()

**What I did**
- Added five tests for `review_b0()` to `tests/test_b0.py`, below the six parser tests.
- The tests use a fake model reply instead of a real Ollama call, so they are fast and give the same result every time.
- Ran: `python -m pytest tests/test_b0.py -q` (result: 11 passed, 6 parser + 5 review).

**Why**
- Real model runs take 20 to 70 seconds and the reply changes each time.
- A fake reply lets me force failures (timeout, bad JSON, cut-off reply) and check that B0 reports them correctly.
- If a pilot result looks strange later, I know the bug is not in `review_b0()`.

**What the five tests check**
- `test_review_ok`: a good reply gives status `ok`, one finding, and exactly one request sent.
- `test_review_timeout`: a timeout error gives status `failed` and error `timeout`.
- `test_review_bad_json`: a broken reply gives error `invalid_json`.
- `test_review_cut_off`: a reply that hit the output limit gives error `output_cut_off`.
- `test_review_context_limit`: when prompt tokens plus reply allowance are over the context window, `exceeds_context` is `True`, and B0 still sends one request.

**New words**
- fixture: reusable test setup.
- monkeypatch: temporarily swaps a real function for a fake one during a test.
- assert: checks that something is true.

**What I learned**
- B0 sends one request per commit and reports failures instead of crashing.
- `exceeds_context` only records a warning. B0 does not shorten or split the prompt. That is a job for later versions.



## B0 Step 7: Run B0 on one real pilot commit

**What I did**
- Wrote `scripts/try_b0_review.py`.
- It picks the smallest pilot commit (`71867f94…`), loads its changes, runs `review_b0()` once, and prints the full result as JSON.
- Ran: `python .\scripts\try_b0_review.py` (Ollama running).

**Why**
- Steps 2 to 5 tested the pieces one by one. This step checks that `review_b0()` does the whole job by itself: build the prompt, ask the model, parse the reply and return the result.

**Result**
- `status: ok`, `error: null`: the reply was read without problems.
- 8 findings, and the markdown fences were removed by the parser (`raw_text` still has them).
- `estimated_tokens` 613, `prompt_tokens` 695, `output_tokens` 790.
- `seconds` 25.69, `cut_off` false, `exceeds_context` false.

**What I noticed**
- Our token estimate (613) is about 12% lower than Ollama's real count (695), so `exceeds_context` is only a rough warning.
- The findings and token counts are identical to step 4. The temperature is 0, so the same prompt gives the same reply. Only the time changes.
- `status: ok` only means the reply was readable. The findings are still weak: all are "Code Refactoring / Low", four are on `task.py` lines 193 to 198, and two pairs are exact duplicates.



## B0 Step 8: Run B0 on the 10 pilot commits and save the results

**What I did**
- Wrote `scripts/run_b0_pilot.py`. It runs `review_b0()` on each pilot commit, one after another, with one model request per commit.
- Ran: `python .\scripts\run_b0_pilot.py` (Ollama running).
- Saved one JSON object per commit (one line each) in `results/b0_pilot.jsonl`. Each line has the findings, token counts, time, `exceeds_context`, the raw reply, and the commit's label, repo and size group.
- Checked the file with `Get-Content .\results\b0_pilot.jsonl | Measure-Object -Line` (10 lines).

**Result**
- All 10 reviews finished with `status: ok` and no errors. Total about 199 s, mean about 20 s.
- 4 of 10 commits (sizes L and XL) were larger than the 8,192-token window, so Ollama cut them (`prompt_tokens` = 8192).
- Findings: 55 in total. All 5 bug commits had findings. Of the 5 clean commits, 2 had findings (8 each).

**What I noticed**
- The findings are mostly style or duplication, not functional bugs. Many are repeated, and some evidence is wrong.
- The two clean commits that were cut returned no findings, but the model only saw the end of them, so this is not a reliable result.
- `status: ok` only means the reply was readable, not that the findings are correct.
- The same commit gave different findings from my earlier single run, so results can vary a little even at temperature 0.




## B0 Step 9
I analysed the results from all 10 pilot commits in results/b0_pilot.jsonl.
All 10 reviews completed successfully in 198.67 seconds, averaging 19.87 seconds.
B0 reported 55 findings, and 35 overlapped lines added by the commits.
All 5 bug-labelled commits and 2 of the 5 clean-labelled commits received findings.
Four commits exceeded the estimated context budget, so the model may have received shortened inputs.

## B0 Step 10
I compared Sentry commit 54b0ebe208 with its linked fix 06f5e6e37b.
The fix updated status handling for resolvedInNextRelease in group_details.py.
I checked B0's saved findings for this commit.
B0 reported findings in deletion.py and merge.py and missed the linked status-handling issue.
The dataset link alone cannot prove that the earlier commit caused the issue.

## B0 Step 11
I completed the B0 implementation, unit tests and 10-commit pilot.
B0 sends one prompt per commit and saves findings, token counts and runtime.
B0 can report findings even when the input exceeds the context budget.
Some findings were repeated or weakly supported, so their accuracy needs further evaluation.
Next, I will build B1 to divide large code changes into smaller chunks and compare its results with B0.
