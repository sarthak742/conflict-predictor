"""Compare two merge-semantics result files pair by pair.

    python results/checks/compare.py results/merge_semantics_blind.csv results/checks/merge_semantics_blind_utf8.csv

For every pair it compares the verdict, the number of findings, the kinds of finding and
the (kind, symbol) of each finding. Timings are not compared. AI-assisted plumbing.
"""
import csv
import json
import sys


def load(path):
    with open(path, encoding="utf-8", newline="") as f:
        return {row["pair_id"]: row for row in csv.DictReader(f)}


def signature(row):
    findings = sorted((str(f.get("kind")), str(f.get("symbol"))) for f in json.loads(row["findings"]))
    return (row["verdict"], row["n_findings"], row["kinds"], findings)


first, second = load(sys.argv[1]), load(sys.argv[2])
shared = sorted(set(first) & set(second))
different = [pair for pair in shared if signature(first[pair]) != signature(second[pair])]
print("%d pairs in the first file, %d in the second, %d in both" % (len(first), len(second), len(shared)))
print("%d of %d differ" % (len(different), len(shared)))
for pair in different:
    print("  ", pair, signature(first[pair])[:3], "vs", signature(second[pair])[:3])
