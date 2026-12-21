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



## Scenario H: neighbouring lines (D73)

PR #4 (h1): shop/checkout.py line 5 → `subtotal += get_price(item)`
PR #5 (h2): shop/checkout.py line 6 → add comment `# discount applied`

Expected parse: PR #4 → {"shop/checkout.py": [(5, 5)]}, PR #5 → {"shop/checkout.py": [(6, 6)]}
Tool (Layer 1) says: safe  (do (5,5) and (6,6) overlap?)
Git (merge-tree) says: UNKNOWN (decided by running it)

Other new pairs (1×4, 1×5, 2×4, 2×5, 3×4, 3×5): different files → tool: safe, git: should be clean

Git (merge-tree) says: CONFLICT (ran Dec 10, 15:37). Tool missed it → overlap rule must treat neighbouring lines as overlapping (D73).

## Scenario H2 — one-line gap (local branches gap1, gap2; not PRs)
gap1 edits shop/checkout.py line 5, gap2 edits line 7 (line 6 unchanged)
Tool says (unit test): safe
Git (merge-tree) says: UNKNOWN (decided by running it)

Git (merge-tree) says: CLEAN (ran Dec 11, 11:27, exit 0). Tool agrees → one unchanged line between edits is enough for git (D73 boundary confirmed).

## Same-edit verdict (D71), written before the code, Dec 11
cp-practice 1×2 (C): conflict (overlapping lines, different new text)
cp-practice 4×5 (H): conflict (different lines 5 vs 6, so not the same edit)
PyInquirer, 14 pairs among 127, 145, 147, 157, 162, 193: same edit
PyInquirer 144×195: conflict
PyInquirer 168×205: conflict
Expected PyInquirer summary: 2 conflicts, 14 same edits, git agrees on all conflict/safe verdicts

## scenario D
*when 2 prs try to change the same function even if they are touching far apart lines*
git considers them as safe(to be confirmed by running it) but they break the function
base is cp-practice main at eb35106, with apply_discount on lines 4–10 of shop/pricing.py
PR A changes lines 5–6 (discount as a fraction 0.10, and line 6 without the division). PR B changes line 9 (final price computed from the percent)

Predicted, to be confirmed by hand in a scratch clone:
parse hunk for both prs: prA={shop/pricing.py:[(5,6)]}
                         prB={shop/pricing.py:[(9,9)]}

comparing both using compair_pair the result is safe as 5 <= 9+1 holds, but 9 <= 6+1 does not hold, so no overlap
 BUT!!!
 PR A alone: all 5 tests pass (apply_discount(100) is 90.0).
PR B alone: all 5 tests pass (90.0).
Merged: apply_discount(100) returns 99.9, so test_apply_discount fails. test_total fails as well, because it calls apply_discount on a subtotal of 75 and expects 67.5.

Layer 2 says: FLAG. Both PRs change the same function, shop/pricing.py::apply_discount
(PR A lines 5–6 and PR B line 9 both sit inside lines 4–10 of the base file).

Cross pairs (each of PRs #1–#5 with each scenario D PR, 10 pairs): different files,
so Layer 1: safe, Layer 2: no flag, git: should be clean.
Old pairs 1×2 and 4×5 stay "conflict" (Layer 1); Layer 2 would also see the same
function for them (format_money, total).

## scenario D results 
PR #6 = branch d1 (5fb2519), PR #7 = branch d2 (8a7a476).
Git (merge-tree d1 d2) says: CLEAN (ran Dec 15, 12:45, exit 0).
Tests on the merged code (scratch branch: d1 + d2 merged): 2 failed, 3 passed.
  test_apply_discount: apply_discount(100) returned 99.9, expected 90.0
  test_total: total(["apple", "bread"]) returned 74.925, expected 67.5
All predictions confirmed.


## PyInquirer with Layer 2 (development data), written before the run, Dec 17
Layer 1 numbers must not move:
  same edits: 14
  git agrees with layer 1: 153 of 153
  144×195 (README.rst) and 168×205 (checkbox.py) stay "conflict"
Conflicts: 2 plus the pairs that only Layer 2 flags. How many: UNKNOWN (decided by running it).
README.rst is not Python: Layer 2 must skip it without crashing.
After the run: every extra Layer 2 flag gets a one-line reason. No rule is changed because of them.

### PyInquirer with Layer 2: results (ran Dec 17, output in results/pyinquirer_run_layer2.txt)
All predictions held: 14 same edits, git agrees with layer 1 on 153 of 153, README.rst skipped, no crash.
Conflicts: 7 = 2 from Layer 1 + 5 flagged by Layer 2 only.
The 5 Layer 2-only flags (all: same function, different lines, git clean):
  138×168  prompts/checkbox.py question (131 lines): 138 edits 160, 219, 228; 168 edits 163, 239-241
  138×205  same function: 138 edits 160; 205 edits 163
  140×143  prompt.py prompt (96 lines): 140 edits 71; 143 edits 38, 59, 64, 73
  140×180  same function: 140 edits 71; 180 edits 14, 99
  143×180  same function: 143 edits 38, 59, 64, 73; 180 edits 14, 99
Truth for these 5: UNKNOWN (tests on the merged code were not run).
Finding: all 5 are in two long functions. Long functions attract Layer 2 flags. No rule changed.

## Scenario E: one PR changes a function, the other PR calls it (written before anything runs, Dec 19)
Base: cp-practice main at eb35106.
PR A (branch e1): shop/pricing.py line 3, get_price returns paise (prices[item] * 100).
  Also tests/test_shop.py: test_get_price expects 4500, test_total expects 6750.0.
PR B (branch e2): new file shop/report.py, bread_cost(loaves) = get_price("bread") * loaves.
  New file tests/test_report.py expects bread_cost(2) == 90.
Predicted, to be confirmed by hand:
  PR A alone: all tests pass. PR B alone: all tests pass (bread_cost(2) = 90).
  Git (merge-tree e1 e2): CLEAN, the two PRs share no file.
  Tests on the merged code: test_bread_cost FAILS (returns 9000, expected 90).
  Layer 1: safe. Layer 2: no flag. Both only look at shared files.
  Layer 3: FLAG. PR B's added lines call get_price, PR A changed get_price.
Other pairs Layer 3 will flag, all predicted FALSE POSITIVES (merged tests should pass):
  4 x A: PR 4's added line calls get_price, A changed it.
  5 x A: A's updated test calls total, PR 5 changed total (a comment).
  5 x 6 and 5 x 7: PR 5's added line calls apply_discount, PRs 6 and 7 changed it.
Expected totals (9 PRs, 36 pairs): 8 conflicts = 1x2, 4x5 (Layer 1), 6x7 (Layer 2),
  AxB, 4xA, 5xA, 5x6, 5x7 (Layer 3). 0 same edits. Git agrees with layer 1 on 36 of 36.

### Scenario E results (run by hand, Dec 19)
PR #8 = branch e1 (PR A, cefb7e8), PR #9 = branch e2 (PR B, 9b77b60).
PR A alone: 5 passed. PR B alone: 6 passed (bread_cost(2) = 90).
Git (merge-tree e1 e2) says: CLEAN (ran Dec 19, 22:23, exit 0).
Tests on the merged code (e1 + e2): 1 failed, 5 passed.
  test_bread_cost: bread_cost(2) returned 9000, expected 90.
The four predicted false positives, tests on the merged code:
  4 x 8 (h1 + e1): 5 passed.   5 x 8 (h2 + e1): 5 passed.
  5 x 6 (h2 + d1): 5 passed.   5 x 7 (h2 + d2): 5 passed.
All predictions confirmed. The tool has not been run on these PRs yet.

### Scenario E: tool results (Layer 3, ran Dec 20, output in results/cp_practice_run_layer3.txt)
Renumbering: PRs #8 and #9 were merged into main by mistake on Dec 20. Main was reset to eb35106
  and the same branches reopened as PR #10 (e1, cefb7e8) and PR #11 (e2, 9b77b60). Read 8 as 10, 9 as 11.
Totals: 9 PRs, 36 pairs, 8 conflicts, 0 same edits, git agrees with layer 1 on 36 of 36. As predicted.
10 x 11: FLAG at layer 3 (PR 10 changes get_price, PR 11 calls it). Git: clean. Tests on merge: fail.
  TRUE POSITIVE. Git and layers 1 and 2 all miss it.
4 x 10, 5 x 10, 5 x 6, 5 x 7: FLAG at layer 3, as predicted. Tests on each merge: pass. FALSE POSITIVES.
Not predicted: 4 x 10 has two layer 3 reasons. The key listed only "PR 4 calls get_price"; the run also
  shows "PR 4 changes total, PR 10's updated test calls it". Same verdict for the pair.
Layer 3 on this repo: 5 pairs flagged, 1 real break, 4 false alarms.


## Scenario F: The false alarm trap
no new prs are used we will be using the same previous prs
example, 5 × 10: PR 5 changed total (a comment). PR 10's updated test calls total. Layer 3 flags the pair. Git says clean. Tests on the merge (h2 + e1): 5 passed. So it's a false alarm.
Similarly 4 × 10, 5 × 6, 5 × 7. All flagged at layer 3, all pass on the merge.
Why it happens: the rule matches names. It can't tell a comment from a change in behaviour.
What is done about it: nothing yet it's recorded as is with no special-casing for now.
The number: layer 3 flagged 5 pairs, 1 real break, 4 false alarms.


## Scenario B: same file, far lines, different functions (written before anything runs, Dec 21)
Base: cp-practice main eb35106. File: tests/test_shop.py.
PR A (branch b1): line 9 becomes  assert get_stock("bread") == 45        (inside test_get_stock)
PR B (branch b2): line 13 becomes assert apply_discount(200) == 180.0    (inside test_apply_discount)
Each alone: 5 passed.
A x B, predicted:
  Layer 1: safe. Hunks (9,9) and (13,13) do not overlap and are not neighbours.
  Git (merge-tree b1 b2): CLEAN.
  Layer 2: no flag. A changed test_get_stock, B changed test_apply_discount.
  Layer 3: no flag. A calls get_stock, B calls apply_discount; neither PR changed those.
  Tests on the merged code: 5 passed.
  Tool verdict: SAFE.
Side effects on the other open PRs, predicted:
  6 x B and 7 x B: Layer 3 FLAG. PRs 6 and 7 changed apply_discount, B's new line calls it.
    Tests on each merge should pass (200 -> 180.0 in both versions): FALSE POSITIVES.
  Every other pair with A or B: safe.
Expected totals (11 PRs, 55 pairs): 10 conflicts = the 8 from scenario E plus 6xB and 7xB.
  0 same edits. Git agrees with layer 1 on 55 of 55.

### Scenario B results (ran Dec 21, output in results/cp_practice_run_layer3_with_b.txt)
PR #12 = branch b1 (PR A, 3c233d8), PR #13 = branch b2 (PR B, 1a1c499).
12 x 13: git merge-tree b1 b2 exit 0 (CLEAN). Tests on the merged code: 5 passed.
  Tool: SAFE at every layer, no line printed for the pair. As predicted.
6 x 13 and 7 x 13: tool FLAGS at layer 3 (PRs 6 and 7 change apply_discount, PR 13 calls it).
  Git: clean. Tests on the merged code (d1 + b2, d2 + b2): 5 passed each. FALSE POSITIVES, as predicted.
Totals: 11 PRs, 55 pairs, 10 conflicts, 0 same edits, git agrees with layer 1 on 55 of 55. As predicted.
Layer 3 on cp-practice now: 7 pairs flagged, 1 real break (10 x 11), 6 false alarms.
  Recorded as is. No special-casing.