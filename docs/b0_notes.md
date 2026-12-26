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