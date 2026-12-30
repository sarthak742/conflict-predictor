# Tests for adapter.make_records (AI-assisted: Sarthak stated each expected answer first,
# Claude wrote the test code). Each test builds a tiny real git repo in pytest's
# throwaway folder, writes patch files next to it, and calls the adapter.
import subprocess

import pytest

from adapter import make_records
from git_tools import run_git
from predictors import layer1n2n3
from test_on_temp_repo import PRICING, CHECKOUT, BASE_FILES, make_repo, write_files

NEW_PRICING = PRICING.replace("return 45", "return 4500")
NEW_CHECKOUT = CHECKOUT + "def bread_cost():\n    return get_price('bread')\n"


# start(tmp_path) → (repo_path, folder): a repo in tmp_path/repo with ONE commit on main.
# Patch files live in tmp_path/patches, OUTSIDE the repo, because the adapter cleans the repo folder.
def start(tmp_path):
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    (tmp_path / "patches").mkdir()
    return repo_path, make_repo(repo_path, BASE_FILES)


# make_patch(tmp_path, repo_path, "a.patch", {"shop/pricing.py": NEW_PRICING})
# → "C:\\...\\patches\\a.patch": a patch file holding that change; the repo is left unchanged.
def make_patch(tmp_path, repo_path, name, files):
    folder = str(repo_path)
    write_files(repo_path, files)
    text = run_git(["diff"], cwd=folder)
    run_git(["checkout", "--", "."], cwd=folder)
    target = tmp_path / "patches" / name
    target.write_bytes(text.encode("utf-8"))
    return str(target)


# 1. Two patches in → two records out, with ids 1 and 2.
def test_two_records_with_ids_1_and_2(tmp_path):
    repo_path, folder = start(tmp_path)
    a = make_patch(tmp_path, repo_path, "a.patch", {"shop/pricing.py": NEW_PRICING})
    b = make_patch(tmp_path, repo_path, "b.patch", {"shop/checkout.py": NEW_CHECKOUT})
    records = make_records(folder, "main", "main", [a], [b])
    assert len(records) == 2
    assert records[0]["id"] == 1
    assert records[1]["id"] == 2


# 2. PR B starts from the base, not from PR A: its diff holds only its own file.
def test_record_b_does_not_contain_pr_a(tmp_path):
    repo_path, folder = start(tmp_path)
    a = make_patch(tmp_path, repo_path, "a.patch", {"shop/pricing.py": NEW_PRICING})
    b = make_patch(tmp_path, repo_path, "b.patch", {"shop/checkout.py": NEW_CHECKOUT})
    record_a, record_b = make_records(folder, "main", "main", [a], [b])
    assert "shop/checkout.py" in record_b["diff"]
    assert "shop/pricing.py" not in record_b["diff"]
    assert record_a["base_rev"] == record_b["base_rev"]


# 3. A patch that cannot fit, plain or three-way, is an error, never a silent record.
def test_patch_that_cannot_fit_raises(tmp_path):
    repo_path, folder = start(tmp_path)
    bad = tmp_path / "patches" / "bad.patch"
    bad.write_bytes(b"diff --git a/shop/pricing.py b/shop/pricing.py\n"
                    b"--- a/shop/pricing.py\n+++ b/shop/pricing.py\n"
                    b"@@ -1,2 +1,2 @@\n"
                    b" def nothing_like_the_base():\n-    return 1\n+    return 2\n")
    b = make_patch(tmp_path, repo_path, "b.patch", {"shop/checkout.py": NEW_CHECKOUT})
    with pytest.raises(subprocess.CalledProcessError):
        make_records(folder, "main", "main", [str(bad)], [b])
    # the same when the bad file comes second in a PR's list: no half-built PR
    good = make_patch(tmp_path, repo_path, "good.patch",
                      {"shop/checkout.py": CHECKOUT.replace("return 0", "return 1")})
    with pytest.raises(subprocess.CalledProcessError):
        make_records(folder, "main", "main", [good, str(bad)], [b])


# 4. Running twice on the same repo gives the same records (nothing left over from the first run).
def test_second_call_gives_the_same_records(tmp_path):
    repo_path, folder = start(tmp_path)
    a = make_patch(tmp_path, repo_path, "a.patch", {"shop/pricing.py": NEW_PRICING})
    b = make_patch(tmp_path, repo_path, "b.patch", {"shop/checkout.py": NEW_CHECKOUT})
    first = make_records(folder, "main", "main", [a], [b])
    second = make_records(folder, "main", "main", [a], [b])
    for one, two in zip(first, second):
        assert one["id"] == two["id"]
        assert one["base_rev"] == two["base_rev"]
        assert one["diff"] == two["diff"]


# 5. A PR given as two patch files: both land in the one record.
def test_two_patch_files_for_one_pr(tmp_path):
    repo_path, folder = start(tmp_path)
    a1 = make_patch(tmp_path, repo_path, "a1.patch", {"shop/pricing.py": NEW_PRICING})
    a2 = make_patch(tmp_path, repo_path, "a2.patch", {"shop/checkout.py": NEW_CHECKOUT})
    b = make_patch(tmp_path, repo_path, "b.patch",
                   {"shop/pricing.py": PRICING.replace("return 0\n", "return 1\n")})
    record_a, record_b = make_records(folder, "main", "main", [a1, a2], [b])
    assert "shop/pricing.py" in record_a["diff"]
    assert "shop/checkout.py" in record_a["diff"]


# 6. End to end: PR A changes what get_price returns, PR B adds a call to it.
def test_records_feed_the_predictor(tmp_path):
    repo_path, folder = start(tmp_path)
    a = make_patch(tmp_path, repo_path, "a.patch", {"shop/pricing.py": NEW_PRICING})
    b = make_patch(tmp_path, repo_path, "b.patch", {"shop/checkout.py": NEW_CHECKOUT})
    record_a, record_b = make_records(folder, "main", "main", [a], [b])
    answer = layer1n2n3(folder, record_a, record_b)
    assert answer["verdict"] == "conflict"
    assert [reason["layer"] for reason in answer["reasons"]] == [3]


# 7. A patch written against a NEWER version of the file does not fit the base with a plain
#    apply (a line near its change is different), but the three-way fallback places it.
def test_three_way_fallback_places_the_patch(tmp_path):
    repo_path, folder = start(tmp_path)
    # a newer version of pricing.py, committed on a side branch so git knows that version
    run_git(["checkout", "-q", "-b", "newer", "main"], cwd=folder)
    newer = PRICING.replace("discount = 10", "discount = 15")
    write_files(repo_path, {"shop/pricing.py": newer})
    run_git(["commit", "-q", "-am", "newer main"], cwd=folder)
    # PR A's patch is made against that newer version: it changes a line three lines below
    a = make_patch(tmp_path, repo_path, "a.patch",
                   {"shop/pricing.py": newer.replace("amount = 0", "amount = 1")})
    run_git(["checkout", "-q", "main"], cwd=folder)
    plain = subprocess.run(["git", "apply", "--check", a], cwd=folder, capture_output=True)
    assert plain.returncode != 0                       # really does not fit the base as is
    b = make_patch(tmp_path, repo_path, "b.patch", {"shop/checkout.py": NEW_CHECKOUT})
    record_a, record_b = make_records(folder, "main", "main", [a], [b])
    assert "+        amount = 1" in record_a["diff"]   # PR A's own change is there
    assert "discount = 15" not in record_a["diff"]     # the newer main's change is not
