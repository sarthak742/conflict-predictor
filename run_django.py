"""Run every predictor on STALE-bench's Django pairs and save the raw verdicts.

Plumbing only (AI-assisted): this script reads STALE-bench from a LOCAL clone,
calls the adapter and the frozen predictors, and writes what they return.
It makes no judgement and computes no rate. Scoring is a separate script.

    python run_django.py --limit 10      time the first 10 pairs
    python run_django.py                 all 440 pairs (417 coupled + 23 controls)
    python run_django.py --sample        23 controls + 150 coupled pairs, seed 2026

One row per pair per predictor goes to results/stale_django.csv.
Pairs already in the CSV are skipped, so a stopped run can be started again.
"""
import argparse
import csv
import json
import os
import random
import subprocess
import sys
import tempfile
import time

STALE = "C:/Users/Omin/projects/STALE-bench"          # local clone, read only
REPO = "C:/Users/Omin/projects/eval-data/django"       # local Django clone
OUT = "results/stale_django.csv"
TIME_LIMIT = 300                                       # seconds; EVAL_PLAN.md section 5
PREDICTORS = ["layer1", "layer1n2", "layer1n2n3", "merge_tree"]
COLUMNS = ["set", "pair_id", "pr_a", "pr_b", "apply", "predictor", "verdict",
           "layers", "n_reasons", "seconds", "error", "reasons"]


# ---------- worker: one predictor on one pair, in its own process ----------
# Run as a separate process so the 5-minute limit can really stop it.

def worker(name, repo, records_file):
    import predictors
    from git_tools import merge_check
    with open(records_file, encoding="utf-8") as f:
        record_a, record_b = json.load(f)
    if name == "merge_tree":
        answer = {"verdict": "conflict" if merge_check(repo, 1, 2) else "clean", "reasons": []}
    else:
        answer = getattr(predictors, name)(repo, record_a, record_b)
    print(json.dumps(answer))


def run_predictor(name, records_file, repo):
    """Return (verdict, reasons, seconds, error). verdict is 'errored' when there is no answer."""
    start = time.perf_counter()
    try:
        done = subprocess.run(
            [sys.executable, os.path.abspath(__file__), "--worker", name, repo, records_file],
            capture_output=True, text=True, encoding="utf-8", timeout=TIME_LIMIT)
    except subprocess.TimeoutExpired:
        return "errored", [], time.perf_counter() - start, "time limit: more than %d seconds" % TIME_LIMIT
    seconds = time.perf_counter() - start
    if done.returncode != 0:
        lines = done.stderr.strip().splitlines()
        return "errored", [], seconds, "crash: " + (lines[-1] if lines else "no message")
    answer = json.loads(done.stdout.strip().splitlines()[-1])
    return answer["verdict"], answer["reasons"], seconds, ""


# ---------- reading STALE-bench ----------

def pr_patches(stale, pr):
    """pr_patches(stale, 16012) -> [".../pr16012/code.patch", ".../pr16012/test.patch"]"""
    folder = "%s/patches/django/pr%d" % (stale, pr)
    return [folder + "/code.patch", folder + "/test.patch"]


def fits_plain(repo, base, patches):
    """True if every patch fits the base with a plain `git apply`. Changes nothing in the repo:
    it works in a throwaway index file. Only used to fill the CSV's `apply` column."""
    index = os.path.join(tempfile.gettempdir(), "cp_eval_index")
    if os.path.exists(index):
        os.remove(index)
    env = dict(os.environ, GIT_INDEX_FILE=index)
    subprocess.run(["git", "read-tree", base], cwd=repo, env=env, check=True)
    for patch in patches:
        done = subprocess.run(["git", "apply", "--cached", os.path.abspath(patch)],
                              cwd=repo, env=env, capture_output=True)
        if done.returncode != 0:
            return False
    return True


def read_pairs(stale, sample):
    """A list of (set_name, row) in file order: the coupled pairs, then the controls."""
    pairs = []
    for set_name, file_name in [("coupled", "django.jsonl"), ("control", "control.jsonl")]:
        with open("%s/instances/%s" % (stale, file_name), encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
        if sample and set_name == "coupled":
            rows = random.Random(2026).sample(rows, 150)        # Decision 4: seed 2026
        pairs += [(set_name, row) for row in rows]
    return pairs


def pairs_done(out):
    """Pair ids that already have a row for every predictor in the CSV."""
    if not os.path.exists(out):
        return set()
    seen = {}
    with open(out, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            seen.setdefault(row["pair_id"], set()).add(row["predictor"])
    return {pair_id for pair_id, names in seen.items() if names >= set(PREDICTORS)}


# ---------- the run ----------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0, help="only the first N pairs")
    parser.add_argument("--sample", action="store_true", help="23 controls + 150 coupled pairs, seed 2026")
    parser.add_argument("--stale", default=STALE)
    parser.add_argument("--repo", default=REPO)
    parser.add_argument("--out", default=OUT)
    args = parser.parse_args()

    from adapter import make_records          # Sarthak's adapter

    pairs = read_pairs(args.stale, args.sample)
    if args.limit:
        pairs = pairs[:args.limit]
    done = pairs_done(args.out)
    todo = [(s, row) for s, row in pairs if row["id"] not in done]
    print("%d pairs chosen, %d already in %s, %d to run" % (len(pairs), len(pairs) - len(todo), args.out, len(todo)))

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    new_file = not os.path.exists(args.out)
    records_file = os.path.join(tempfile.gettempdir(), "cp_eval_records.json")
    run_start = time.perf_counter()

    with open(args.out, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if new_file:
            writer.writeheader()
        for number, (set_name, row) in enumerate(todo, start=1):
            pair_start = time.perf_counter()
            pr_a, pr_b = row["prs"]
            setup_error = ""
            how = ""
            try:
                # Both PRs start from the pair's ONE base commit: STALE-bench replays the two
                # PRs side by side from there, and its "does not break" label is about that.
                base = row["base_commit"]
                patch_a, patch_b = pr_patches(args.stale, pr_a), pr_patches(args.stale, pr_b)
                plain = fits_plain(args.repo, base, patch_a) and fits_plain(args.repo, base, patch_b)
                how = "plain" if plain else "3way"
                record_a, record_b = make_records(args.repo, base, base, patch_a, patch_b)
                with open(records_file, "w", encoding="utf-8") as rf:
                    json.dump([record_a, record_b], rf)
            except subprocess.CalledProcessError as e:  # a git step failed, e.g. the patch does not fit
                words = [str(w) for w in e.cmd if "/" not in str(w) and "\\" not in str(w)]
                setup_error = "adapter: %s failed (exit %d)" % (" ".join(words), e.returncode)
            except Exception as e:
                setup_error = "adapter: %s: %s" % (type(e).__name__, str(e)[:200])

            shown = []
            for name in PREDICTORS:
                if setup_error:
                    verdict, reasons, seconds, error = "errored", [], 0.0, setup_error
                else:
                    verdict, reasons, seconds, error = run_predictor(name, records_file, args.repo)
                layers = sorted({r["layer"] for r in reasons})
                writer.writerow({
                    "set": set_name, "pair_id": row["id"], "pr_a": pr_a, "pr_b": pr_b, "apply": how,
                    "predictor": name, "verdict": verdict,
                    "layers": ";".join(str(n) for n in layers), "n_reasons": len(reasons),
                    "seconds": "%.2f" % seconds, "error": error.replace("\n", " "),
                    "reasons": json.dumps(reasons)})
                shown.append("%s=%s" % (name, verdict))
            f.flush()
            print("%3d/%d  %-22s %5.1fs  %s" % (number, len(todo), row["id"],
                                               time.perf_counter() - pair_start, "  ".join(shown)))

    total = time.perf_counter() - run_start
    if todo:
        per_pair = total / len(todo)
        print("\n%d pairs in %.0f s = %.1f s per pair. All 440 would take about %.0f minutes."
              % (len(todo), total, per_pair, per_pair * 440 / 60))


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--worker":
        worker(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        main()
