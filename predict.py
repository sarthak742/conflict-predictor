import argparse
import os
from dotenv import load_dotenv
from github_api import list_open_prs
from git_tools import clone_repo, get_diff
from parse_diff import parse_hunks
from compare import compare_all

# 1. read the repo name from the command line (argparse, Concept 37)
parser = argparse.ArgumentParser(description="Predict conflicts between open PRs.")
parser.add_argument("repo", help="GitHub repo as owner/name, e.g. psf/requests")
args = parser.parse_args()

# 2. load the token from .env
load_dotenv()
token = os.getenv("GITHUB_TOKEN")

# 3. list the open PRs
prs = list_open_prs(args.repo, token)

# 4. clone (or fetch) the repo
folder = clone_repo(args.repo)

hunks_by_pr = {}
for pr in prs:
    try:
        diff = get_diff(folder, pr["number"], pr["base"])
        hunks = parse_hunks(diff)
        hunks_by_pr[pr["number"]] = hunks
    except RuntimeError as e:
        print("Warning: Could not get diff for Pr",pr["number"],e)



result=compare_all(hunks_by_pr)
conflict_count=0

for pr_a, pr_b, clashes in result:
    if clashes:
        conflict_count=conflict_count+1
        for file, range_a, range_b in clashes:
            print("Conflict between PR", pr_a ,"and PR" ,pr_b, "in file", file)
            print("  PR", pr_a, "hunk:", range_a)
            print("  PR", pr_b, "hunk:", range_b)


print("Total conflicts found:", conflict_count)
print("Total PRs checked:", len(prs))
print("Total PR pairs checked:", len(result))