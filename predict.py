import argparse
import os
from dotenv import load_dotenv
from github_api import list_open_prs
from git_tools import clone_repo,merge_check,build_record
from predictors import layer1n2n3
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
records_by_pr = {}
for pr in prs:    
    try:
        records_by_pr[pr["number"]]=build_record(folder, pr)        
    except RuntimeError as e:
        print("Warning: Could not get diff for Pr",pr["number"],e)    
pr_numbers = sorted(records_by_pr.keys())
pairs = []
for i in range(len(pr_numbers)):
    for j in range(i+1, len(pr_numbers)):
        pairs.append((pr_numbers[i], pr_numbers[j]))
conflict_count=0
agree_count=0
git_checked=0
same_edit_count=0
for pr_a, pr_b in pairs:
    answer = layer1n2n3(folder, records_by_pr[pr_a], records_by_pr[pr_b])
    verdict = answer["verdict"]

    if verdict == "conflict":
        conflict_count=conflict_count+1
        for reason in answer["reasons"]:
            if reason["layer"] == 1:
                print("Conflict between PR", pr_a, "and PR", pr_b, "in file", reason["file"])
                print("  PR", pr_a, "hunk:", reason["detail"][0])
                print("  PR", pr_b, "hunk:", reason["detail"][1])
            if reason["layer"] == 2:
                print("caught by layer",reason["layer"],"(prs",pr_a,",",pr_b,"changes:", reason["detail"],reason["file"],")")
            if reason["layer"] == 3:
                if reason["changed_by"] == pr_a:
                    caller=pr_b
                else:
                    caller=pr_a
                print("caught by layer 3 ( PR", reason["changed_by"], "changes", reason["detail"], "in", reason["file"], ", PR", caller, "calls it )")
    elif verdict == "same edit":
        same_edit_count=same_edit_count+1
        for reason in answer["reasons"]:
            print("Same edit by PR", pr_a, "and PR", pr_b, "in file", reason["file"])

    tool_says= False
    if verdict == "conflict":
        for reason in answer["reasons"]:
            if reason["layer"] == 1:
                tool_says=True
    try:
        git_says=merge_check(folder, pr_a, pr_b)
        git_checked=git_checked+1
        if git_says==tool_says:
            agree_count=agree_count+1
        else:
            print("Disagreement between tool and git for PR", pr_a, "and PR", pr_b, "tool:", tool_says, "git:", git_says)
    except RuntimeError as e:
        print("Warning: Could not check merge for PR", pr_a, "and PR", pr_b, e)
print("Total conflicts found:", conflict_count)
print("Total same edits found:", same_edit_count)
print("Total PRs checked:", len(prs))
print("Total PR pairs checked:", len(pairs))
print("Git agrees with layer 1 on", agree_count, "of", git_checked, "pairs")
