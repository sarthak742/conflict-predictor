def ranges_overlap(a, b):
    start_a = a[0]
    end_a = a[1]
    start_b = b[0]
    end_b = b[1]

    if start_a <= end_b+1 and start_b <= end_a+1:
        return True     # neighbouring lines count as overlap: git conflicts on them (scenario H, D73)
    return False

def compare_pair(a,b):
    shared_hunks= a.keys() & b.keys()
    clashes=[]
    for file in sorted(shared_hunks):
        for range_a in a[file]:
            for range_b in b[file]:
                if ranges_overlap(range_a, range_b):
                    clashes.append((file, range_a, range_b))
    return clashes

def compare_all(hunks_by_pr):
    pr_numbers = sorted(hunks_by_pr.keys())
    result = []
    for i in range(len(pr_numbers)):
        for j in range(i + 1, len(pr_numbers)):
            pr_a = pr_numbers[i]
            pr_b = pr_numbers[j]
            clashes = compare_pair(hunks_by_pr[pr_a], hunks_by_pr[pr_b])
            result.append((pr_a, pr_b, clashes))
    return result

def pair_verdict(clashes,text_a,text_b):
    if len(clashes) == 0:
        return "safe"
    for file, range_a, range_b in clashes:
        if range_a != range_b or text_a[file][range_a] != text_b[file][range_b]:
            return "conflict"
    return "same edit"