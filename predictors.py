from parse_diff import parse_hunks, parse_new_lines
from compare import compare_pair, pair_verdict
from ast_tools import changed_functions, functions_in
from git_tools import file_at
# layer1("work/cp-practice", record_1, record_2)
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

def layer1n2(folder,record_a,record_b):
    
    hunks_a = parse_hunks(record_a["diff"])
    hunks_b = parse_hunks(record_b["diff"])
    shared_hunks = hunks_a.keys() & hunks_b.keys()
    answer = layer1(folder, record_a, record_b)
    if answer["verdict"] == "same edit":
        return answer
    for file in sorted(shared_hunks):
        if not file.endswith(".py"):
            continue
        try:
            text_a=file_at(folder, record_a["base_rev"],file)
            changed_a=changed_functions(text_a, hunks_a[file])
            text_b=file_at(folder, record_b["base_rev"],file)
            changed_b=changed_functions(text_b, hunks_b[file])
        except (RuntimeError, SyntaxError) as e:
            continue

        for name in changed_a:
            if name in changed_b and name != "<module>":
                answer["reasons"].append({"layer": 2, "file": file, "detail": name})
    if answer["verdict"] == "safe" and answer["reasons"] != []:
        answer["verdict"] = "conflict"
    return answer

