from parse_diff import parse_hunks, parse_new_lines,parse_new_ranges
from compare import compare_pair, pair_verdict
from ast_tools import changed_functions, functions_in, names_used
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

# changed_in_pr("work/cp-practice", record_10)
# → [("shop/pricing.py", "get_price"),
#    ("tests/test_shop.py", "test_get_price"),
#    ("tests/test_shop.py", "test_total")]
def changed_in_pr(folder,record):
    hunks=parse_hunks(record["diff"])
    result=[]
    for file in sorted(hunks.keys()):
        if not file.endswith(".py"):
            continue
        try:
            text=file_at(folder,record["base_rev"],file)
            changed=changed_functions(text,hunks[file])
        except (RuntimeError, SyntaxError) as e:
            continue
        for name in changed:
            if name != "<module>":
                result.append((file,name))
    return result
##{"get_price", "bread_cost"}
def used_in_pr(folder,record):
    f_range=parse_new_ranges(record["diff"])
    result=set()
    for file in sorted(f_range.keys()):
        if not file.endswith(".py"):
            continue
        try:
            text=file_at(folder,record["head"],file)
            found=names_used(text,f_range[file])
        except (RuntimeError, SyntaxError) as e:
            continue
        result.update(found)
    return result
##{"verdict": "conflict", "reasons": [{"layer": 3, "file": "shop/pricing.py", "detail": "get_price", "changed_by": 10}]}
def layer1n2n3(folder,record_a,record_b):
    answer=layer1n2(folder,record_a,record_b)
    if answer["verdict"] == "same edit":
        return answer
    used_a=used_in_pr(folder,record_a)
    changed_a=changed_in_pr(folder,record_a)
    used_b=used_in_pr(folder,record_b)
    changed_b=changed_in_pr(folder,record_b)
    for file_a,name_a in changed_a:
        if name_a.split(".")[-1] in used_b:
            answer["reasons"].append({"layer": 3, "file": file_a, "detail": name_a,"changed_by": record_a["id"]})
    for file_b,name_b in changed_b:
        if name_b.split(".")[-1] in used_a:
            answer["reasons"].append({"layer": 3, "file": file_b, "detail": name_b,"changed_by": record_b["id"]})
    if answer["verdict"] == "safe" and answer["reasons"] != []:
        answer["verdict"] = "conflict"
    return answer