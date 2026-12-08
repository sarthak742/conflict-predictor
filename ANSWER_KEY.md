# Answer key — cp-practice

## Scenario C: same lines in utils.py
- PR1 (branch c1): changes shop/utils.py line(s) 2
- PR2 (branch c2): changes shop/utils.py line(s) 1 and 2
- Overlap: line(s) 2
- Expected verdict: conflict 
- Should be caught by: Layer 1
- git merge-tree should say: conflict

Note: test_shop.py(test_format_money())  [Note: test_format_money (tests/test_shop.py) fails on both branches. Expected, because both change format_money's output.]

## Scenario A3: safe PR on a different file.
PR #3: shop/inventory.py, start line 1, and only 1 line change
parse_hunks for PR #3 → {"shop/inventory.py": [(1, 1)]}
the 3 pairs and their verdicts: (1,2) conflict, (1,3) safe, (2,3) safe
(1,3) and (2,3) are safe as 3 touches a different file itself
git merge-tree should say safe or no conflict for (1,3) and (2,3)