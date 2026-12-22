# Tests that need a REAL git repo.
# Each test builds a tiny repo inside pytest's throwaway folder (tmp_path),
# so nothing here depends on work/cp-practice or on the network.
import pytest

from git_tools import run_git, merge_check, build_record, file_at
from predictors import layer1n2, layer1n2n3

PRICING = """def get_price(item):
    return 45
def apply_discount(price):
    discount = 10
    amount = price * discount / 100
    if amount < 0:
        amount = 0
    final = price - amount
    return final
class Cart:
    def total(self):
        return 0
"""

CHECKOUT = """from shop.pricing import get_price
def total(cart):
    return 0
"""

BASE_FILES = {"shop/pricing.py": PRICING, "shop/checkout.py": CHECKOUT}


# write_files(tmp_path, {"shop/pricing.py": "def get_price(item):\n ..."})
# → writes each file under the folder, making sub-folders when needed
def write_files(tmp_path, files):
    for path, text in files.items():
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))


# make_repo(tmp_path, BASE_FILES)
# → "C:\\...\\test_x0"  (a repo with ONE commit on main, also known as origin/main)
def make_repo(tmp_path, files):
    folder = str(tmp_path)
    run_git(["init", "-b", "main"], cwd=folder)
    run_git(["config", "user.email", "test@example.com"], cwd=folder)
    run_git(["config", "user.name", "test"], cwd=folder)
    run_git(["config", "core.autocrlf", "false"], cwd=folder)
    write_files(tmp_path, files)
    run_git(["add", "-A"], cwd=folder)
    run_git(["commit", "-m", "base"], cwd=folder)
    run_git(["update-ref", "refs/remotes/origin/main", "main"], cwd=folder)
    return folder


# add_pr(tmp_path, 1, {"shop/pricing.py": new_text})
# → {"id": 1, "base_rev": "...", "diff": "diff --git ...", "head": "..."}
# A "PR" here = a branch cut from main, one commit, labelled origin/pr/<number>.
def add_pr(tmp_path, number, files):
    folder = str(tmp_path)
    branch = "pr" + str(number)
    run_git(["checkout", "-b", branch, "main"], cwd=folder)
    write_files(tmp_path, files)
    run_git(["add", "-A"], cwd=folder)
    run_git(["commit", "-m", "pr " + str(number)], cwd=folder)
    run_git(["update-ref", "refs/remotes/origin/pr/" + str(number), branch], cwd=folder)
    return build_record(folder, {"number": number, "base": "main"})


# ---------- merge_check: the source of truth for "git says conflict" ----------

def test_merge_check_conflict(tmp_path):
    folder = make_repo(tmp_path, BASE_FILES)
    add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("return 45", "return 50")})
    add_pr(tmp_path, 2, {"shop/pricing.py": PRICING.replace("return 45", "return 60")})
    assert merge_check(folder, 1, 2) == True


def test_merge_check_clean(tmp_path):
    folder = make_repo(tmp_path, BASE_FILES)
    add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("return 45", "return 50")})
    add_pr(tmp_path, 2, {"shop/pricing.py": PRICING.replace("return final", "return final + 0")})
    assert merge_check(folder, 1, 2) == False


def test_merge_check_bad_ref_raises(tmp_path):
    folder = make_repo(tmp_path, BASE_FILES)
    add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("return 45", "return 50")})
    with pytest.raises(RuntimeError):
        merge_check(folder, 1, 99)


# ---------- build_record and file_at ----------

def test_build_record_shape(tmp_path):
    folder = make_repo(tmp_path, BASE_FILES)
    record = add_pr(tmp_path, 7, {"shop/pricing.py": PRICING.replace("return 45", "return 50")})
    main_commit = run_git(["rev-parse", "main"], cwd=folder).strip()
    assert record["id"] == 7
    assert record["base_rev"] == main_commit
    assert record["head"] != main_commit
    assert "+    return 50" in record["diff"]


def test_file_at_reads_old_and_new_version(tmp_path):
    folder = make_repo(tmp_path, BASE_FILES)
    record = add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("return 45", "return 50")})
    assert file_at(folder, record["base_rev"], "shop/pricing.py") == PRICING
    assert "return 50" in file_at(folder, record["head"], "shop/pricing.py")


# ---------- Layer 2 on a real repo ----------

def test_layer1n2_same_function_far_lines(tmp_path):
    # both PRs edit apply_discount, lines 4 and 8: git merges cleanly, Layer 2 flags
    folder = make_repo(tmp_path, BASE_FILES)
    record_a = add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("discount = 10", "discount = 20")})
    record_b = add_pr(tmp_path, 2, {"shop/pricing.py": PRICING.replace("final = price - amount", "final = price - amount - 0")})
    assert merge_check(folder, 1, 2) == False
    assert layer1n2(folder, record_a, record_b) == {
        "verdict": "conflict",
        "reasons": [{"layer": 2, "file": "shop/pricing.py", "detail": "apply_discount"}]}


def test_layer1n2_different_functions_same_file(tmp_path):
    # scenario B's shape: same file, far lines, different functions → safe
    folder = make_repo(tmp_path, BASE_FILES)
    record_a = add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("return 45", "return 50")})
    record_b = add_pr(tmp_path, 2, {"shop/pricing.py": PRICING.replace("return final", "return final + 0")})
    assert layer1n2(folder, record_a, record_b) == {"verdict": "safe", "reasons": []}


def test_layer1n2_file_missing_at_base_is_skipped(tmp_path):
    # both PRs ADD the same new file: Layer 1 sees the clash, Layer 2 cannot read
    # the file at the base commit, so it adds nothing (and must not crash)
    folder = make_repo(tmp_path, BASE_FILES)
    record_a = add_pr(tmp_path, 1, {"shop/new.py": "def one():\n    return 1\n"})
    record_b = add_pr(tmp_path, 2, {"shop/new.py": "def two():\n    return 2\n"})
    answer = layer1n2(folder, record_a, record_b)
    assert answer["verdict"] == "conflict"
    for reason in answer["reasons"]:
        assert reason["layer"] == 1


# ---------- Layer 3 on a real repo ----------

def test_layer3_caller_in_existing_file(tmp_path):
    # PR 1 changes get_price, PR 2 adds a call to it: no shared file, git clean
    folder = make_repo(tmp_path, BASE_FILES)
    record_a = add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("return 45", "return 4500")})
    record_b = add_pr(tmp_path, 2, {"shop/checkout.py": CHECKOUT.replace("return 0", "return get_price(cart)")})
    assert merge_check(folder, 1, 2) == False
    assert layer1n2n3(folder, record_a, record_b) == {
        "verdict": "conflict",
        "reasons": [{"layer": 3, "file": "shop/pricing.py", "detail": "get_price", "changed_by": 1}]}


def test_layer3_other_direction(tmp_path):
    # same pair, records swapped: the reason still names PR 1 as the one that changed it
    folder = make_repo(tmp_path, BASE_FILES)
    record_a = add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("return 45", "return 4500")})
    record_b = add_pr(tmp_path, 2, {"shop/checkout.py": CHECKOUT.replace("return 0", "return get_price(cart)")})
    assert layer1n2n3(folder, record_b, record_a) == {
        "verdict": "conflict",
        "reasons": [{"layer": 3, "file": "shop/pricing.py", "detail": "get_price", "changed_by": 1}]}


def test_layer3_caller_in_new_file(tmp_path):
    # scenario E's shape: the caller is a file that does not exist at the base
    folder = make_repo(tmp_path, BASE_FILES)
    record_a = add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("return 45", "return 4500")})
    record_b = add_pr(tmp_path, 2, {"shop/report.py": "from shop.pricing import get_price\ndef bread_cost(loaves):\n    return get_price(\"bread\") * loaves\n"})
    answer = layer1n2n3(folder, record_a, record_b)
    assert answer["verdict"] == "conflict"
    assert answer["reasons"] == [{"layer": 3, "file": "shop/pricing.py", "detail": "get_price", "changed_by": 1}]


def test_layer3_changed_method_called_by_short_name(tmp_path):
    # the changed method is named "Cart.total"; the call is recorded as just "total"
    folder = make_repo(tmp_path, BASE_FILES)
    record_a = add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("        return 0", "        return 100")})
    record_b = add_pr(tmp_path, 2, {"shop/checkout.py": CHECKOUT.replace("return 0", "return cart.total()")})
    assert layer1n2n3(folder, record_a, record_b) == {
        "verdict": "conflict",
        "reasons": [{"layer": 3, "file": "shop/pricing.py", "detail": "Cart.total", "changed_by": 1}]}


def test_layer3_quiet_when_nobody_calls_the_changed_function(tmp_path):
    # PR 1 changes get_price, PR 2 calls apply_discount: nothing in common
    folder = make_repo(tmp_path, BASE_FILES)
    record_a = add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("return 45", "return 4500")})
    record_b = add_pr(tmp_path, 2, {"shop/checkout.py": CHECKOUT.replace("return 0", "return apply_discount(0)")})
    assert layer1n2n3(folder, record_a, record_b) == {"verdict": "safe", "reasons": []}


def test_layer3_leaves_same_edit_alone(tmp_path):
    # both PRs make the identical edit: Layer 1 says "same edit" and nothing is added
    folder = make_repo(tmp_path, BASE_FILES)
    record_a = add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("return 45", "return 50")})
    record_b = add_pr(tmp_path, 2, {"shop/pricing.py": PRICING.replace("return 45", "return 50")})
    answer = layer1n2n3(folder, record_a, record_b)
    assert answer["verdict"] == "same edit"
    for reason in answer["reasons"]:
        assert reason["layer"] == 1


def test_merge_check_neighbouring_lines(tmp_path):
    folder=make_repo(tmp_path, BASE_FILES)
    pr1=add_pr(tmp_path, 1, {"shop/pricing.py": PRICING.replace("discount = 10", "discount = 20")})
    pr2=add_pr(tmp_path, 2, {"shop/pricing.py": PRICING.replace("amount = price * discount / 100", "amount = price * discount / 100.00")})
    assert merge_check(folder, 1, 2) == True