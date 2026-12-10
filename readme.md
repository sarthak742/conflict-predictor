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
(.venv) PS C:\Users\Omin\projects\conflict-predictor> python predict.py sarthak742/cp-practice
Conflict between PR 1 and PR 2 in file shop/utils.py
  PR 1 hunk: (2, 2)
  PR 2 hunk: (1, 2)
Total conflicts found: 1
Total PRs checked: 3
Total PR pairs checked: 3
Git agrees on 3 of 3 pairs
```

## Current limits (Layer 1)

- Only sees line overlap: two PRs that touch different lines but break each other's logic are not caught yet.
- Renamed files are not handled; pure deletions and deleted files are untested.
- Clones go to `work/<repo name>`, so two owners' repos with the same name would share a folder.
- One merge-tree run per pair: fine for tens of PRs, slow for hundreds.

## Next

- Layer 2: flag PRs that change the same function.
- Layer 3: flag when one PR changes something the other PR calls.
- Then an honest evaluation against git merge-tree and other tools, reporting catches and false alarms.