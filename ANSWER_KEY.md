# Answer key — cp-practice

## Scenario C: same lines in utils.py
- PR1 (branch c1): changes shop/utils.py line(s) 2
- PR2 (branch c2): changes shop/utils.py line(s) 1 and 2
- Overlap: line(s) 2
- Expected verdict: conflict 
- Should be caught by: Layer 1
- git merge-tree should say: conflict

Note: test_shop.py(test_format_money())  [Note: test_format_money (tests/test_shop.py) fails on both branches. Expected, because both change format_money's output.]