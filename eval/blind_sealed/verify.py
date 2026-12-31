#!/usr/bin/env python3
"""Check every pair of the conflict benchmark against its oracle (SEALED file).

Usage:  python verify.py --public PATH_TO_PUBLIC_DIR

For each pair it builds a throw-away git repository from base/, then:
  1. branch pr-a = base + a.patch  -> the repo's own tests must pass
  2. branch pr-b = base + b.patch  -> the repo's own tests must pass
  3. merges pr-b into pr-a with a real `git merge`
       conflict  -> the pair BREAKS
       clean     -> runs oracle/pair_XX_test.py on the merged code;
                    any failure -> the pair BREAKS, all green -> SAFE
For SAFE pairs the merged repo's own test suite must also pass.
The result is compared with ANSWER_KEY.json; exit code 0 means every pair matches.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GIT = ["git", "-c", "user.name=verify", "-c", "user.email=verify@example.invalid",
       "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false"]


def git(repo, *args, check=True):
    done = subprocess.run(GIT + list(args), cwd=repo, capture_output=True, text=True)
    if check and done.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed in {repo}:\n{done.stdout}{done.stderr}")
    return done


def pytest_ok(repo, target):
    env = dict(os.environ, PYTHONPATH=str(repo), PYTHONDONTWRITEBYTECODE="1")
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(target)],
        cwd=repo, env=env, capture_output=True, text=True,
    )
    return done.returncode == 0


def check_pair(public, pair_id, work):
    repo = work / pair_id
    shutil.copytree(public / "base", repo)
    git(repo, "init", "-q")
    git(repo, "symbolic-ref", "HEAD", "refs/heads/main")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    result = {}
    for side in ("a", "b"):
        git(repo, "checkout", "-q", "-b", f"pr-{side}", "main")
        git(repo, "apply", str((public / "pairs" / pair_id / f"{side}.patch").resolve()))
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", f"PR {side.upper()}")
        result[side] = pytest_ok(repo, "tests")
    git(repo, "checkout", "-q", "-b", "merged", "pr-a")
    merge = git(repo, "merge", "-q", "--no-edit", "pr-b", check=False)
    result["conflict"] = merge.returncode != 0
    if result["conflict"]:
        result["suite"] = None
        result["oracle"] = None
    else:
        result["suite"] = pytest_ok(repo, "tests")
        result["oracle"] = pytest_ok(repo, (HERE / "oracle" / f"{pair_id}_test.py").resolve())
    result["breaks"] = result["conflict"] or not result["oracle"]
    return result


def show(value):
    return {True: "pass", False: "FAIL", None: "-"}[value]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--public", required=True, help="directory holding base/ and pairs/")
    args = parser.parse_args()
    public = Path(args.public).resolve()
    key = json.loads((HERE / "ANSWER_KEY.json").read_text(encoding="utf-8"))
    work = Path(tempfile.mkdtemp(prefix="conflict-verify-"))
    wrong = 0
    print(f"{'pair':8} {'A alone':8} {'B alone':8} {'merge':9} {'repo tests':10} {'oracle':7} {'breaks':7} {'key':6} ok")
    try:
        for pair_id in sorted(key):
            res = check_pair(public, pair_id, work)
            expected = key[pair_id]["breaks"]
            good = res["a"] and res["b"] and res["breaks"] == expected
            if not expected and res["suite"] is not True:
                good = False
            wrong += not good
            print(f"{pair_id:8} {show(res['a']):8} {show(res['b']):8} "
                  f"{'CONFLICT' if res['conflict'] else 'clean':9} {show(res['suite']):10} "
                  f"{show(res['oracle']):7} {str(res['breaks']):7} {str(expected):6} {'ok' if good else 'MISMATCH'}")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    total = len(key)
    breaking = sum(1 for item in key.values() if item["breaks"])
    print(f"\n{total - wrong}/{total} pairs match the answer key ({breaking} breaking, {total - breaking} safe).")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
