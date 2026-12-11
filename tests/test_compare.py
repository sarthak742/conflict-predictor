
from compare import compare_all, compare_pair, ranges_overlap,pair_verdict
from parse_diff import parse_hunks, parse_new_lines
def read_fixture(name):
    return open(f"tests/fixtures/{name}", encoding="utf-8").read()
def test_overlap_shared_line():
    assert ranges_overlap((2, 2), (1, 2)) == True
def test_overlap_far_apart():
    assert ranges_overlap((1, 3), (5, 8)) == False
def test_overlap_same_start():
    assert ranges_overlap((5,5),(5,9))==True
def test_overlap_touching():
    assert ranges_overlap((5, 5), (6, 6)) == True     # neighbouring lines count as overlap: git conflicts on them (scenario H, D73)
def test_pair_one_clash():
    a = {"shop/utils.py": [(1, 2)]}
    b = {"shop/utils.py": [(2, 2)]}
    assert compare_pair(a, b) == [("shop/utils.py", (1, 2), (2, 2))]
def test_pair_same_file_no_overlap():
    a = {"x.py": [(1, 3)]}
    b = {"x.py": [(5, 8)]}
    assert compare_pair(a, b) == []
def test_pair_no_shared_files():
    a = {"x.py": [(1, 3)]}
    b = {"y.py": [(1, 3)]}
    assert compare_pair(a, b) == []
def test_pair_two_files():
    a = {"b.py": [(5, 5)], "a.py": [(1, 2)]}
    b = {"a.py": [(2, 3)], "b.py": [(4, 6)]}
    assert compare_pair(a, b) == [("a.py", (1, 2), (2, 3)), ("b.py", (5, 5), (4, 6))]
def test_pair_real_prs():
    pr1 = parse_hunks(read_fixture("pr1_same_line.diff"))
    pr2 = parse_hunks(read_fixture("pr2_two_lines.diff"))
    assert compare_pair(pr1, pr2) == [("shop/utils.py", (2, 2), (1, 2))]

def test_all_two_prs():
    pr1 = parse_hunks(read_fixture("pr1_same_line.diff"))
    pr2 = parse_hunks(read_fixture("pr2_two_lines.diff"))
    hunks_by_pr = {1: pr1, 2: pr2}
    result = compare_all(hunks_by_pr)
    assert result == [(1, 2, [("shop/utils.py", (2, 2), (1, 2))])]

def test_all_three_prs():
    hunks_by_pr = {1: {"shop/utils.py": [(2, 2)]},
                  2: {"shop/utils.py": [(1, 2)]},
                  3: {"shop/pricing.py": [(4, 5)]}}

    result = compare_all(hunks_by_pr)
    assert result == [(1, 2, [("shop/utils.py", (2, 2), (1, 2))]), (1, 3, []),(2, 3, [])] 

def test_all_one_pr():
    hunks_by_pr = {1: {"shop/utils.py": [(2, 2)]}}
    result = compare_all(hunks_by_pr)
    assert result == []
def test_all_no_prs():
    hunks_by_pr = {}
    result = compare_all(hunks_by_pr)
    assert result == []

def test_overlap_one_line_gap():
    assert ranges_overlap((5, 5), (7, 7)) == False

def test_safe():
    a = {"shop/utils.py": [(1, 2)]}
    b = {"shop/utils.py": [(6, 7)]}
    clashes = compare_pair(a, b)
    text_a = {"shop/utils.py": {(1, 2): "line1\nline2\n"}}
    text_b = {"shop/utils.py": {(6, 7): "line3\nline4\n"}}
    assert pair_verdict(clashes, text_a, text_b) == "safe"
def test_same_edit():
    a = {"shop/utils.py": [(1, 2)]}
    b = {"shop/utils.py": [(1, 2)]}
    clashes = compare_pair(a, b)
    text_a = {"shop/utils.py": {(1, 2): "line1\nline2\n"}}
    text_b = {"shop/utils.py": {(1, 2): "line1\nline2\n"}}
    assert pair_verdict(clashes, text_a, text_b) == "same edit"
def test_conflict():
    a = {"shop/utils.py": [(1, 2)]}
    b = {"shop/utils.py": [(1, 2)]}
    clashes = compare_pair(a, b)
    text_a = {"shop/utils.py": {(1, 2): "line1\nline2\n"}}
    text_b = {"shop/utils.py": {(1, 2): "line1\nline3\n"}}
    assert pair_verdict(clashes, text_a, text_b) == "conflict"
def test_2spots_1identical_1different():
    a = {"shop/utils.py": [(1, 2), (5, 5)]}
    b = {"shop/utils.py": [(1, 2), (5, 5)]}
    clashes = compare_pair(a, b)
    text_a = {"shop/utils.py": {(1, 2): "line1\nline2\n", (5, 5): "line5\n"}}
    text_b = {"shop/utils.py": {(1, 2): "line1\nline2\n", (5, 5): "line6\n"}}
    assert pair_verdict(clashes, text_a, text_b) == "conflict"
def test_different_ranges():
    a = {"shop/utils.py": [(5, 5)]}
    b = {"shop/utils.py": [(5, 6)]}
    clashes = compare_pair(a, b)
    text_a = {"shop/utils.py": {(5, 5): "line5\n"}}
    text_b = {"shop/utils.py": {(5, 6): "line5\n"}}
    assert pair_verdict(clashes, text_a, text_b) == "conflict"