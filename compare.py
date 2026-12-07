def ranges_overlap(a, b):
    start_a = a[0]
    end_a = a[1]
    start_b = b[0]
    end_b = b[1]

    if start_a <= end_b and start_b <= end_a:
        return True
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
                