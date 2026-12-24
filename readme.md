# Conflict Predictor

Warns you which open pull requests will conflict with EACH OTHER, before anyone merges.

You run it with a GitHub repo name (`python predict.py owner/repo`); it reads your
GitHub token from a `.env` file, lists the open PRs, and reports the pairs that will clash.

Why: GitHub checks each PR against main, one at a time. It can't tell you that two
open PRs clash with each other. You only find out after one of them is merged and
the second one suddenly conflicts. And some clashes never show up as a git conflict
at all: the two PRs merge cleanly and the code is broken afterwards.


## What it catches that git can't

In my practice repo, PR 10 changes `get_price` so that it returns paise.
PR 11 adds a new file with a function `bread_cost`, which calls get_price.

The two PRs don't share a single file, so git thinks its safe and merges them without conflict.
But after merging both, `bread_cost(2)` returns 9000 when the test expects 90.

The tool flags this pair before anyone merges:

    caught by layer 3 ( PR 10 changes get_price in shop/pricing.py , PR 11 calls it )

It isn't always right. On this repo Layer 3 flagged 7 pairs out of which only 1 was a real break
and the other 6 were false alarms. I wrote down all false alarms as predictions before running it.


## How it works

1. Lists the open PRs using the GitHub API.
2. Clones the repo into `work/` (or just fetches if it's already there), including every open PR's code.
3. Diffs each PR against its merge-base (the point where its branch was created), with zero context lines, so other people's later changes don't cause false alerts.
4. Checks every pair of open PRs with three layers. Each layer adds its own reasons to the pair's answer.

| Layer | Flags a pair when | Can git see it? |
|---|---|---|
| 1 | both PRs change the same or neighbouring lines of a file | yes, git reports a conflict |
| 2 | both PRs change the same function, even on far-apart lines | no, git merges cleanly |
| 3 | one PR calls a function that the other PR changed | no, the PRs may not even share a file |

A pair where both PRs make the identical edit is reported as a "same edit", not a conflict.

Layers 2 and 3 read the code with Python's `ast` module: Layer 2 looks up which function
each changed line sits in (in the file as it was before the PR), Layer 3 collects the
names called on the lines a PR added (in the file as the PR leaves it).

Self-check: for every pair, it does a dry-run merge with `git merge-tree` (no files or
branches touched) and reports how often git agrees with Layer 1. Git is only compared
with Layer 1, because Layers 2 and 3 exist to flag pairs git merges cleanly.

The layers are frozen with git tags (`layer2-v1`, `layer3-v1`) so the rules cannot be
tuned after seeing evaluation data.

## Setup

1. Clone the repo:
   ```powershell
   git clone https://github.com/sarthak742/conflict-predictor.git
   cd conflict-predictor
   ```
2. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install the packages:
   ```powershell
   pip install -r requirements.txt
   ```
4. Create a `.env` file in the `conflict-predictor` folder with a GitHub personal access token (read-only access to public repos is enough):
   ```
   GITHUB_TOKEN=your_token_here
   ```
## Run

```powershell
python predict.py owner/repo
```

Example on the practice repo (Dec 21, 2026, 11 open PRs):

```
 python predict.py sarthak742/cp-practice
Conflict between PR 1 and PR 2 in file shop/utils.py
  PR 1 hunk: (2, 2)
  PR 2 hunk: (1, 2)
caught by layer 2 (prs 1 , 2 changes: format_money shop/utils.py )
...
caught by layer 2 (prs 6 , 7 changes: apply_discount shop/pricing.py )
caught by layer 3 ( PR 6 changes apply_discount in shop/pricing.py , PR 13 calls it )
caught by layer 3 ( PR 7 changes apply_discount in shop/pricing.py , PR 13 calls it )
caught by layer 3 ( PR 10 changes get_price in shop/pricing.py , PR 11 calls it )
Total conflicts found: 10
Total same edits found: 0
Total PRs checked: 11
Total PR pairs checked: 55
Git agrees with layer 1 on 55 of 55 pairs
```

Full output: `results/cp_practice_run_layer3_with_b.txt`

## Tests

```powershell
pytest -q
```

73 tests. The ones in `tests/test_on_temp_repo.py` build a small git repo in a temporary
folder, so they need git installed but no network and no cloned repo.

## Results: the practice repo (development data)

`sarthak742/cp-practice` is a tiny repo built to try each layer on. For every scenario the
expected result was written in `ANSWER_KEY.md` and committed BEFORE the PRs existed.
The truth for a pair is what the tests do on the merged code, checked by hand.

| Scenario | PRs | Git | Tests on the merged code | Tool |
|---|---|---|---|---|
| D: same function, far lines | 6 x 7 | clean | 2 fail | flagged at Layer 2 |
| E: one PR changes `get_price`, the other calls it from a new file | 10 x 11 | clean | 1 fails (9000 vs 90) | flagged at Layer 3 |
| B: same file, far lines, different functions | 12 x 13 | clean | pass | safe at every layer |
| F: a called function changed harmlessly | 5 x 10 and five more pairs | clean | pass | flagged at Layer 3 (false alarms) |

Layer 3 on this repo: 7 pairs flagged, 1 real break, 6 false alarms. All 6 were predicted
in the answer key before the run and are recorded as they are. The rule matches names, so
it cannot tell a comment from a change in behaviour.

These numbers are from data the rules were developed on, so they do not prove accuracy.
That comes from the evaluation on unseen data.

## Results: CITGuru/PyInquirer (development data)

Picked neutrally (Python, 2–30 open PRs, small, active), before looking at any PR's files.
18 open PRs → 153 pairs. Each pair: tool's prediction vs a real dry-run merge (`git merge-tree`).

**Layer 1 only (Dec 10, 2026)**

| Tool vs git | Pairs |
|---|---|
| Both say conflict (correct catch) | 2 |
| Both say clean (correct) | 137 |
| Tool missed a real conflict | 0 |
| False alarm: identical edit (both PRs make the same change; git merges it cleanly) | 14 |
| False alarm: other reasons | 0 |
| **Total** | **153** |

The 14 false alarms were caused because 2 or more PRs made the same change. For example,
PRs 127, 145, 147, 157, 162 and 193 all changed `prompt.prompt(...)` to `prompt(...)`,
so several contributors found the same issue and raised a PR with the same fix.
Git doesn't see them as conflicts because they merge perfectly. But when this project is
used for agentic work, where credits must be used efficiently, 2 or more agents doing the
same thing should be flagged and avoided.

**With the same-edit verdict (Dec 12, 2026)**

Two PRs that change the same lines to the same new text are now reported as a "same edit"
and not as a conflict. Result: 2 conflicts, 14 same edits, 0 false alarms, git agrees on 153 of 153.

Caveat: the verdict was built after seeing these results, so this repo doesn't prove
accuracy. Raw output: `results/pyinquirer_run_same_edit.txt`

**With Layer 2 (Dec 17, 2026)**

7 conflicts: the same 2 from Layer 1, plus 5 pairs that only Layer 2 flags (same function,
different lines, git clean). 14 same edits. Git agrees with Layer 1 on 153 of 153.
All 5 are in two long functions (131 and 96 lines). Whether any of the 5 is a real break is
UNKNOWN: the tests on the merged code were not run. No rule was changed because of them.
Raw output: `results/pyinquirer_run_layer2.txt`

## Current limits

What the layers do not see:

- Python files only. Layers 2 and 3 skip any other file, and any Python file `ast` cannot parse.
- Two PRs that both change top-level code (imports, constants) are not flagged by Layer 2; only functions and methods count.
- A function nested inside another function counts as part of the outer one. A class inside a class is not handled.
- Layer 3 counts calls only. A function handed around without brackets (`map(get_price, items)`) is not seen.
- Layer 3 matches by name. Two different functions with the same name in different files look the same to it, and a harmless change (a comment) is flagged like a real one. Both cause false alarms.
- A method is matched by the last part of its name (`Cart.total` matches any call to `total`).
- A pair that Layer 1 calls a "same edit" is not examined by Layers 2 and 3.
- No tests are run. The tool reads code; it does not check that anything actually breaks.

Parser and plumbing:

- Renamed files are not handled.
- In the same-edit check, "insert a line after line 5" and "change line 5" are both stored under the key (5, 5). If one PR does the first and another does the second with the same new text, the pair is called a "same edit" although the edits differ.
- Clones go to `work/<repo name>`, so two owners' repos with the same name would share a folder.
- One merge-tree run per pair: fine for tens of PRs, slow for hundreds.

## Next

An honest evaluation on unseen data: each layer against `git merge-tree`, against running
the tests on the merged code, and against other tools, reporting catches and false alarms.
