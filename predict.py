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

# temporary checks
print(prs)
print(folder)