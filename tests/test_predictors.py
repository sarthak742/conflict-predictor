from predictors import layer1,layer1n2

def read_fixture(name):
    return open(f"tests/fixtures/{name}", encoding="utf-8").read()

def make_record(pr_id, fixture_name):
    return {"id": pr_id, "base_rev": "x", "head": "x", "diff": read_fixture(fixture_name)}

def test_layer1_conflict():
    record_a = make_record(1, "pr1_same_line.diff")
    record_b = make_record(2, "pr2_two_lines.diff")
    answer = layer1("unused", record_a, record_b)
    assert answer == {"verdict":"conflict",
                      "reasons": [{"layer": 1, "file": "shop/utils.py", "detail": ((2,2), (1,2))}]}

def test_layer1_safe():
    record_a = make_record(1, "pr1_same_line.diff")
    record_b = make_record(3, "new_file.diff")
    answer = layer1("unused", record_a, record_b)
    assert answer == {"verdict": "safe", "reasons": []}

def test_layer1n2_skips_non_python_file():
    diff_prA="""--- a/README.rst
+++ b/README.rst
@@ -3 +3 @@
-old line
+new line from A"""
    diff_prB="""--- a/README.rst
+++ b/README.rst
@@ -3 +3 @@
-old line
+new line from B"""
    record_a = {"id": 1, "base_rev": "x", "head": "x", "diff": diff_prA}
    record_b = {"id": 2, "base_rev": "x", "head": "x", "diff": diff_prB}
    answer = layer1n2("unused", record_a, record_b)
    assert answer == {"verdict": "conflict",
 "reasons": [{"layer": 1, "file": "README.rst", "detail": ((3, 3), (3, 3))}]}

def test_layer1n2_same_edit_stays_same_edit():
    record_a = make_record(1, "pr1_same_line.diff")
    record_b = make_record(2, "pr1_same_line.diff")
    answer = layer1n2("unused", record_a, record_b)
    assert answer == {"verdict": "same edit",
 "reasons": [{"layer": 1, "file": "shop/utils.py", "detail": ((2, 2), (2, 2))}]}