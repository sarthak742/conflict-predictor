# Conflict Predictor

Warns you which open pull requests will conflict with EACH OTHER, before anyone merges.

You run it with a GitHub repo name (`python predict.py owner/repo`); it reads your
GitHub token from a `.env` file, lists the open PRs, and reports the pairs that will clash.

Why: GitHub checks each PR against main, one at a time. It can't tell you that two
open PRs clash with each other. You only find out after one of them is merged and
the second one suddenly conflicts.

## How it works (Layer 1)

1. Lists the open PRs using the GitHub API.
2. Clones the repo into `work/` (or just fetches if it's already there), including every open PR's code.
3. Diffs each PR against its merge-base (the point where its branch was created), with zero context lines, so other people's later changes don't cause false alerts.
4. Parses each diff into the line ranges it changes, per file.
5. Two PRs clash if they change overlapping line ranges in the same file. Every pair of open PRs is checked.

Self-check: for every pair, it does a dry-run merge with `git merge-tree` (no files or
branches touched) and reports how often git agrees with the prediction.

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

Example on the practice repo:

```
 python predict.py sarthak742/cp-practice
Conflict between PR 1 and PR 2 in file shop/utils.py
  PR 1 hunk: (2, 2)
  PR 2 hunk: (1, 2)
Total conflicts found: 1
Total PRs checked: 3
Total PR pairs checked: 3
Git agrees on 3 of 3 pairs
```
## Results: CITGuru/PyInquirer (Dec 10, 2026)

Picked neutrally (Python, 2–30 open PRs, small, active), before looking at any PR's files.
18 open PRs → 153 pairs. Each pair: tool's prediction vs a real dry-run merge (`git merge-tree`).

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

Instead of calling them conflicts, we can simply call them same-edit. ## done for 2nd run

## Results, 2nd run: same-edit verdict (Dec 12, 2026)
added a new same edit rule which doesnt flag 2 prs when they edit the same lines with same new text instead reports them as same edit

results: 2 conflicts,14 same edits, 0 false alarms, git agrees on 153/153

caveat: the verdict was built after seeing these results, so this repo doesn't prove accuracy. That comes from unseen data (the eval)

Raw output: results/pyinquirer_run_same_edit.txt

## Current limits (Layer 1)

- Only sees line overlap: two PRs that touch different lines but break each other's logic are not caught yet.
- Renamed files are not handled; pure deletions and deleted files are untested.
- Clones go to `work/<repo name>`, so two owners' repos with the same name would share a folder.
- One merge-tree run per pair: fine for tens of PRs, slow for hundreds.

## Next

- Layer 2: flag PRs that change the same function.
- Layer 3: flag when one PR changes something the other PR calls.
- Then an honest evaluation against git merge-tree and other tools, reporting catches and false alarms.


