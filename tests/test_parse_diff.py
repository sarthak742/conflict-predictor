from parse_diff import parse_hunks

def read_fixture(name):
    return open(f"tests/fixtures/{name}", encoding="utf-8").read()
def test_parse_hunks():
    diff_text=read_fixture("pr2_two_lines.diff")
    result=parse_hunks(diff_text)
def test_parse_hunks_insertion():
    assert parse_hunks(read_fixture("insertion.diff")) == {"shop/utils.py": [(5, 5)]}
def test_parse_hunks_new_file():
    assert parse_hunks(read_fixture("new_file.diff")) == {"shop/new.py": [(0, 0)]}
def test_parse_hunks_two_files():
    assert parse_hunks(read_fixture("two_files.diff")) == {"shop/utils.py": [(2,2)],"shop/pricing.py":[(4, 5)]}
def test_parse_hunks_two_hunks_one_file(): 
    assert parse_hunks(read_fixture("two_hunks_one_file.diff")) == {"shop/pricing.py": [(2, 2), (9, 11)]}
def test_parse_hunks_pr1_same_line():
    assert parse_hunks(read_fixture("pr1_same_line.diff")) == {"shop/utils.py": [(2, 2)]}
def test_parse_hunks_pr2_two_lines():
    assert parse_hunks(read_fixture("pr2_two_lines.diff")) == {"shop/utils.py": [(1, 2)]}