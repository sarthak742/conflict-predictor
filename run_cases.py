"""Run every predictor on the three real cases and save the raw verdicts.

Plumbing only (AI-assisted). The cases are listed in eval/real_cases.json, with their source.
Each case is two real pull requests that already exist as commits, so no patch is applied and
the adapter is not used: the project is cloned into a LOCAL folder, the two PR heads are given
the names the predictors look up (origin/pr/1, origin/pr/2, origin/evalbase), and each
predictor is called exactly as in the other runs, with the same 5-minute limit.
This script makes no judgement and computes no rate.

    python run_cases.py        -> results/case_studies.csv   (one row per case per predictor)
"""
import argparse
import csv
import json
import os
import shutil
import stat
import subprocess
import tempfile
import time

import run_baseline
import run_catch
import run_django
from git_tools import build_record

CASES_FILE = "eval/real_cases.json"
WORK = run_catch.EVAL_DATA + "/real-cases"           # local clones, outside this repository
OUT = "results/case_studies.csv"
COLUMNS = ["case", "pr_a", "pr_b", "predictor", "verdict", "layers", "n_reasons",
           "seconds", "error", "reasons"]


def git(folder, *args):
    subprocess.run(["git", *args], cwd=folder, check=True, capture_output=True)


def remove_folder(path):
    """Delete a folder, including git's read-only files on Windows."""
    def make_writable(function, name, _error):
        os.chmod(name, stat.S_IWRITE)
        function(name)
    if os.path.isdir(path):
        shutil.rmtree(path, onerror=make_writable)


def prepare(case, work):
    """Clone the project (once) and label the three commits. Returns the repo folder.
    The clone goes into a ".partial" folder first and is renamed only when it is complete,
    so a download that breaks half way never leaves a folder that looks finished."""
    folder = work + "/" + case["name"]
    if not os.path.isdir(folder + "/.git"):
        os.makedirs(work, exist_ok=True)
        remove_folder(folder)
        partial = folder + ".partial"
        for attempt in range(1, 4):
            remove_folder(partial)
            print("cloning %s (try %d of 3)" % (case["upstream"], attempt))
            done = subprocess.run(["git", "clone", "--quiet", "--no-checkout", "-c",
                                   "core.autocrlf=false", case["upstream"], partial])
            if done.returncode == 0:
                break
        else:
            raise RuntimeError("git clone failed three times")
        os.rename(partial, folder)
    if case["fetch"]:
        git(folder, "fetch", "--quiet", "origin", *case["fetch"])
    git(folder, "update-ref", "refs/remotes/origin/evalbase", case["base"])
    for number, head in [(1, case["head_a"]), (2, case["head_b"])]:
        git(folder, "update-ref", "refs/remotes/origin/pr/%d" % number, head)
        git(folder, "update-ref", "refs/heads/patch_%d" % number, head)   # for merge-semantics
    return folder


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", default=WORK)
    parser.add_argument("--tool", default=run_baseline.TOOL)
    parser.add_argument("--out", default=OUT)
    args = parser.parse_args()

    with open(CASES_FILE, encoding="utf-8") as f:
        cases = json.load(f)["cases"]
    commit = run_baseline.tool_commit(args.tool)
    if not commit.startswith(run_baseline.TOOL_COMMIT):
        raise SystemExit("merge-semantics is at %s, but EVAL_PLAN.md names %s. Stopping."
                         % (commit[:7], run_baseline.TOOL_COMMIT))

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    records_file = os.path.join(tempfile.gettempdir(), "cp_eval_records.json")
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for case in cases:
            rows = []
            try:
                folder = prepare(case, args.work)
                record_a = build_record(folder, {"number": 1, "base": "evalbase"})
                record_b = build_record(folder, {"number": 2, "base": "evalbase"})
                with open(records_file, "w", encoding="utf-8") as rf:
                    json.dump([record_a, record_b], rf)
                setup_error = ""
            except Exception as e:
                setup_error = "setup: %s: %s" % (type(e).__name__, str(e)[:200])

            for name in run_django.PREDICTORS + ["merge_semantics"]:
                if setup_error:
                    verdict, reasons, seconds, error = "errored", [], 0.0, setup_error
                elif name == "merge_semantics":
                    verdict, reasons, seconds, error = run_baseline.run_tool(args.tool, folder)
                else:
                    verdict, reasons, seconds, error = run_django.run_predictor(name, records_file, folder)
                layers = sorted({r["layer"] for r in reasons if "layer" in r})
                writer.writerow({
                    "case": case["name"], "pr_a": case["pr_a"], "pr_b": case["pr_b"],
                    "predictor": name, "verdict": verdict,
                    "layers": ";".join(str(n) for n in layers), "n_reasons": len(reasons),
                    "seconds": "%.2f" % seconds, "error": error.replace("\n", " "),
                    "reasons": json.dumps(reasons)})
                rows.append("%s=%s" % (name, verdict))
            f.flush()
            print("%-8s %s" % (case["name"], "  ".join(rows)))


if __name__ == "__main__":
    main()
