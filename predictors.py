from parse_diff import parse_hunks, parse_new_lines
from compare import compare_pair, pair_verdict

# ______("work/cp-practice", record_1, record_2)
# → {"verdict": "conflict",
#    "reasons": [{"layer": 1, "file": "shop/utils.py", "detail": ((2, 2), (1, 2))}]}
def layer1(folder, record_a, record_b):
    hunks_a = parse_hunks(record_a["diff"])
    hunks_b = parse_hunks(record_b["diff"])
    text_a = parse_new_lines(record_a["diff"])
    text_b = parse_new_lines(record_b["diff"])
    clashes = compare_pair(hunks_a,hunks_b )
    verdict = pair_verdict(clashes,text_a ,text_b )
    reasons = []
    for file, range_a, range_b in clashes:
        reasons.append({"layer": 1, "file": file, "detail": (range_a, range_b)})
    return {"verdict": verdict, "reasons": reasons}