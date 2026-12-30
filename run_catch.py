"""Run every predictor on the two catch-side sets and save the raw verdicts.

Plumbing only (AI-assisted), the same kind as run_django.py: it reads the data from
LOCAL folders, calls the adapter and the frozen predictors, and writes what they return.
It makes no judgement and computes no rate. It never opens the sealed zip.

    python run_catch.py foremerge            96 setup A runs  -> results/foremerge_a.csv
    python run_catch.py blind                30 planted pairs -> results/blind.csv
    python run_catch.py foremerge --limit 3  a short trial

One row per pair per predictor. Pairs already in the CSV are skipped.
The 5-minute limit and the way a predictor is called are the ones in run_django.py.
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
import time

from run_django import PREDICTORS, fits_plain, run_predictor, pairs_done

EVAL_DATA = "C:/Users/Omin/projects/eval-data"
FOREMERGE = EVAL_DATA + "/foremerge"                 # clone at tag v1.0.0 (0267e6b)
BOLTONS = EVAL_DATA + "/boltons"                     # clone holding commit 4332b35
BOLTONS_BASE = "4332b35a278d694f30c99881faa61cde695c7a96"
BLIND = EVAL_DATA + "/conflict-bench/conflict-bench" # the PUBLIC half of the blind set
BLIND_REPO = EVAL_DATA + "/work_check"               # git repo made from its base/ folder
BLIND_BASE = "main"

COLUMNS = ["set", "pair_id", "task_pair", "kind", "client", "repeat", "their_label",
           "their_failure_kind", "apply", "predictor", "verdict", "layers", "n_reasons",
           "seconds", "error", "reasons"]


def foremerge_items(folder, patch_dir):
    """One item per counted setup A run. The run's two patches are text inside
    patches.jsonl; each is written to its own file (UTF-8, Unix line endings)."""
    results = folder + "/benchmarks/results/2026-12-13"
    patches = {}
    with open(results + "/patches.jsonl", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                patches[row["name"]] = row["patches"]
    items = []
    with open(results + "/runs.jsonl", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            run = json.loads(line)
            if run["arm"] != "A" or run.get("void"):
                continue
            files = []
            for letter, text in zip("ab", patches[run["name"]]):
                path = os.path.join(patch_dir, "%s_%s.patch" % (run["name"], letter))
                with open(path, "w", encoding="utf-8", newline="\n") as out:
                    out.write(text)
                files.append(path)
            items.append({
                "set": "foremerge_a", "pair_id": run["name"], "task_pair": run["pair"],
                "kind": run["kind"], "client": run["client"], "repeat": run["repeat"],
                # what THEIR records say happened; copied as is, not judged here
                "their_label": run["label"], "their_failure_kind": run["failure_kind"] or "",
                "patch_a": [files[0]], "patch_b": [files[1]]})
    return items


def blind_items(folder):
    """One item per pair folder: pairs/pair_01 ... Only a.patch and b.patch are read."""
    items = []
    for name in sorted(os.listdir(folder + "/pairs")):
        pair = folder + "/pairs/" + name
        if os.path.isfile(pair + "/a.patch") and os.path.isfile(pair + "/b.patch"):
            items.append({
                "set": "blind", "pair_id": name, "task_pair": "", "kind": "", "client": "",
                "repeat": "", "their_label": "", "their_failure_kind": "",
                "patch_a": [pair + "/a.patch"], "patch_b": [pair + "/b.patch"]})
    return items


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("which", choices=["foremerge", "blind"])
    parser.add_argument("--limit", type=int, default=0, help="only the first N pairs")
    parser.add_argument("--data", default="", help="folder of the data set (default: the path above)")
    parser.add_argument("--repo", default="", help="git repo holding the base commit")
    parser.add_argument("--base", default="", help="the base commit")
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    from adapter import make_records          # Sarthak's adapter

    if args.which == "foremerge":
        patch_dir = os.path.join(tempfile.gettempdir(), "cp_eval_foremerge_patches")
        os.makedirs(patch_dir, exist_ok=True)
        items = foremerge_items(args.data or FOREMERGE, patch_dir)
        repo, base = args.repo or BOLTONS, args.base or BOLTONS_BASE
        out = args.out or "results/foremerge_a.csv"
    else:
        items = blind_items(args.data or BLIND)
        repo, base = args.repo or BLIND_REPO, args.base or BLIND_BASE
        out = args.out or "results/blind.csv"

    if args.limit:
        items = items[:args.limit]
    done = pairs_done(out)
    todo = [item for item in items if item["pair_id"] not in done]
    print("%d pairs chosen, %d already in %s, %d to run" % (len(items), len(items) - len(todo), out, len(todo)))

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    new_file = not os.path.exists(out)
    records_file = os.path.join(tempfile.gettempdir(), "cp_eval_records.json")
    run_start = time.perf_counter()

    with open(out, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if new_file:
            writer.writeheader()
        for number, item in enumerate(todo, start=1):
            pair_start = time.perf_counter()
            setup_error = ""
            how = ""
            try:
                plain = fits_plain(repo, base, item["patch_a"]) and fits_plain(repo, base, item["patch_b"])
                how = "plain" if plain else "3way"
                record_a, record_b = make_records(repo, base, base, item["patch_a"], item["patch_b"])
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
                    verdict, reasons, seconds, error = run_predictor(name, records_file, repo)
                layers = sorted({r["layer"] for r in reasons})
                row = {key: item[key] for key in COLUMNS if key in item}
                row.update({
                    "apply": how, "predictor": name, "verdict": verdict,
                    "layers": ";".join(str(n) for n in layers), "n_reasons": len(reasons),
                    "seconds": "%.2f" % seconds, "error": error.replace("\n", " "),
                    "reasons": json.dumps(reasons)})
                writer.writerow(row)
                shown.append("%s=%s" % (name, verdict))
            f.flush()
            print("%3d/%d  %-22s %5.1fs  %s" % (number, len(todo), item["pair_id"],
                                               time.perf_counter() - pair_start, "  ".join(shown)))

    if todo:
        print("\n%d pairs in %.0f s" % (len(todo), time.perf_counter() - run_start))


if __name__ == "__main__":
    main()
