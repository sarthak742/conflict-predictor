"""Run the outside baseline, merge-semantics, on a data set and save what it reports.

Plumbing only (AI-assisted). For each pair the adapter builds the two branches
(patch_1 and patch_2), then merge-semantics is called on them exactly as its README says:

    python -m merge_semantics check --repo R --branch-a patch_1 --branch-b patch_2 --format json

This script makes no judgement: it stores how many findings the tool printed.
EVAL_PLAN.md section 5 says how that is read: any finding = flagged, none = not flagged,
no answer (crash, time limit, patch does not fit) = errored.

    python run_baseline.py blind        -> results/merge_semantics_blind.csv
    python run_baseline.py foremerge    -> results/merge_semantics_foremerge_a.csv
    python run_baseline.py django       -> results/merge_semantics_stale_django.csv
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
import time

import run_catch
import run_django

TOOL = run_catch.EVAL_DATA + "/merge-semantics"      # local clone of the outside tool
TOOL_COMMIT = "b883e72"                              # the version EVAL_PLAN.md names
TIME_LIMIT = run_django.TIME_LIMIT
COLUMNS = ["set", "pair_id", "apply", "predictor", "tool_commit", "verdict", "n_findings",
           "kinds", "seconds", "error", "findings"]


def tool_commit(tool):
    done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tool, capture_output=True,
                          text=True, encoding="utf-8", check=True)
    return done.stdout.strip()


def stop_tree(proc):
    """Stop a process and every process it started, then give up on its pipes after 10 seconds."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    else:
        import signal
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        proc.communicate(timeout=10)
    except Exception:
        for pipe in (proc.stdout, proc.stderr):
            try:
                pipe.close()
            except Exception:
                pass


def run_tool(tool, repo):
    """Return (verdict, findings, seconds, error). verdict: 'findings', 'no findings' or 'errored'."""
    start = time.perf_counter()
    command = [sys.executable, "-m", "merge_semantics", "check", "--repo", repo,
               "--branch-a", "patch_1", "--branch-b", "patch_2",
               "--format", "json", "--fail-on", "never"]
    # Popen, not subprocess.run: on a timeout the WHOLE process tree is stopped (the tool starts
    # git processes of its own), and the runner never waits on it for more than a few seconds.
    extra = {} if os.name == "nt" else {"start_new_session": True}
    proc = subprocess.Popen(command, cwd=tool, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8", **extra)
    try:
        out, err = proc.communicate(timeout=TIME_LIMIT)
    except subprocess.TimeoutExpired:
        stop_tree(proc)
        return "errored", [], time.perf_counter() - start, "time limit: more than %d seconds" % TIME_LIMIT
    done = subprocess.CompletedProcess(command, proc.returncode, out, err)
    seconds = time.perf_counter() - start
    if done.returncode != 0:
        lines = (done.stderr or done.stdout).strip().splitlines()
        return "errored", [], seconds, "crash (exit %d): %s" % (done.returncode, lines[-1][:200] if lines else "no message")
    try:
        findings = json.loads(done.stdout)["findings"]
    except Exception as e:
        return "errored", [], seconds, "unreadable output: %s" % type(e).__name__
    return ("findings" if findings else "no findings"), findings, seconds, ""


def django_items(stale):
    items = []
    for set_name, row in run_django.read_pairs(stale, sample=False):
        pr_a, pr_b = row["prs"]
        items.append({"set": set_name, "pair_id": row["id"], "base": row["base_commit"],
                      "patch_a": run_django.pr_patches(stale, pr_a),
                      "patch_b": run_django.pr_patches(stale, pr_b)})
    return items


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("which", choices=["blind", "foremerge", "django"])
    parser.add_argument("--limit", type=int, default=0, help="only the first N pairs")
    parser.add_argument("--data", default="")
    parser.add_argument("--repo", default="")
    parser.add_argument("--base", default="")
    parser.add_argument("--tool", default=TOOL)
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    from adapter import make_records          # Sarthak's adapter

    commit = tool_commit(args.tool)
    if not commit.startswith(TOOL_COMMIT):
        sys.exit("merge-semantics is at %s, but EVAL_PLAN.md names %s. Stopping." % (commit[:7], TOOL_COMMIT))

    if args.which == "blind":
        items = run_catch.blind_items(args.data or run_catch.BLIND)
        repo, base = args.repo or run_catch.BLIND_REPO, args.base or run_catch.BLIND_BASE
        out = args.out or "results/merge_semantics_blind.csv"
    elif args.which == "foremerge":
        patch_dir = os.path.join(tempfile.gettempdir(), "cp_eval_foremerge_patches")
        os.makedirs(patch_dir, exist_ok=True)
        items = run_catch.foremerge_items(args.data or run_catch.FOREMERGE, patch_dir)
        repo, base = args.repo or run_catch.BOLTONS, args.base or run_catch.BOLTONS_BASE
        out = args.out or "results/merge_semantics_foremerge_a.csv"
    else:
        items = django_items(args.data or run_django.STALE)
        repo, base = args.repo or run_django.REPO, ""          # each Django pair has its own base
        out = args.out or "results/merge_semantics_stale_django.csv"

    if args.limit:
        items = items[:args.limit]
    done = set()
    if os.path.exists(out):
        with open(out, encoding="utf-8", newline="") as f:
            done = {row["pair_id"] for row in csv.DictReader(f)}
    todo = [item for item in items if item["pair_id"] not in done]
    print("merge-semantics at %s. %d pairs chosen, %d already in %s, %d to run"
          % (commit[:7], len(items), len(items) - len(todo), out, len(todo)))

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    new_file = not os.path.exists(out)
    run_start = time.perf_counter()
    with open(out, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if new_file:
            writer.writeheader()
        for number, item in enumerate(todo, start=1):
            pair_base = item.get("base") or base
            how = ""
            try:
                plain = (run_django.fits_plain(repo, pair_base, item["patch_a"])
                         and run_django.fits_plain(repo, pair_base, item["patch_b"]))
                how = "plain" if plain else "3way"
                make_records(repo, pair_base, pair_base, item["patch_a"], item["patch_b"])
                verdict, findings, seconds, error = run_tool(args.tool, repo)
            except subprocess.CalledProcessError as e:  # a git step failed, e.g. the patch does not fit
                words = [str(w) for w in e.cmd if "/" not in str(w) and "\\" not in str(w)]
                verdict, findings, seconds = "errored", [], 0.0
                error = "adapter: %s failed (exit %d)" % (" ".join(words), e.returncode)
            except Exception as e:
                verdict, findings, seconds = "errored", [], 0.0
                error = "adapter: %s: %s" % (type(e).__name__, str(e)[:200])
            kinds = sorted({str(finding.get("kind", "")) for finding in findings})
            writer.writerow({
                "set": item["set"], "pair_id": item["pair_id"], "apply": how,
                "predictor": "merge_semantics", "tool_commit": commit[:7], "verdict": verdict,
                "n_findings": len(findings), "kinds": ";".join(kinds),
                "seconds": "%.2f" % seconds, "error": error.replace("\n", " "),
                "findings": json.dumps(findings)})
            f.flush()
            print("%3d/%d  %-22s %5.1fs  merge_semantics=%s" % (number, len(todo), item["pair_id"], seconds, verdict))

    if todo:
        print("\n%d pairs in %.0f s" % (len(todo), time.perf_counter() - run_start))


if __name__ == "__main__":
    main()
