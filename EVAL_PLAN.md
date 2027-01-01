# EVAL_PLAN: how Conflict Predictor will be evaluated

Written Dec 27, 2026, and committed BEFORE any predictor has run on any of the data sets below.
This file is the answer key of the evaluation. It fixes the data, the truth for every pair,
the scoring rules and my predictions, so that none of them can be adjusted after seeing results.

Wording drafted with AI help from decisions I made; every scoring decision and every prediction
marked "mine" is my own.

## 1. The questions

1. **False alarms.** On real pull-request pairs that are known NOT to break, how often does each
   predictor raise a flag?
2. **Catches.** On pairs that DO break when merged, how many does each predictor flag, and does it
   flag the ones git cannot see?
3. **What the flags save.** If the slow, sure check (running the tests on the merged code, or
   making two agents coordinate) were done only on flagged pairs, how many pairs would still need
   it, and how many breaks would be found?

## 2. The predictors

| Predictor | What it is | Exact version |
|---|---|---|
| L1 | Layer 1: same or neighbouring lines | `predictors.layer1`, tag `layer3-v1` (eef8480) |
| L1+2 | adds Layer 2: same function changed by both | `predictors.layer1n2`, tag `layer2-v1` (3c51eac), unchanged in `layer3-v1` |
| L1+2+3 | adds Layer 3: one side calls a function the other changed | `predictors.layer1n2n3`, tag `layer3-v1` (eef8480) |
| git merge-tree | `git merge-tree --write-tree` on the two branches | git version 2.51.0.windows.1 (my machine) |
| merge-semantics | outside tool, `github.com/shouvikkkk/merge-semantics` | commit b883e72 |

Stretch only: running the tests on the merged code myself. Where a data set already records that
result, the recorded result is used as the truth, not as a predictor.

The detection rules are frozen. A crash fix is allowed only as a new tag (`layer3-v1.1`) with a
line in the decision log. Nothing that changes WHICH pairs get flagged may change.

## 3. The data sets and their truth

### 3.1 STALE-bench: real pairs that do not break (false alarms)

- Source: `github.com/illinoisdata/STALE-bench`, commit f7bc831. Read from a local clone. It has no
  licence, so its files are not copied into this repo; I publish numbers, pair IDs and a link.
- Pairs: 417 Django "coupled" pairs (`instances/django.jsonl`) + 23 controls
  (`instances/control.jsonl`) = **440 pairs**. Every coupled pair shares at least one `.py` file;
  no control shares any file.
- Truth: **"does not break" for all 440.** The authors merged the real patches and ran the tests:
  "gold patches solve both, 0 failures / 417". Controls touch disjoint files.
- How much is run: time 10 pairs first. If all 440 would take 2 hours or less, run all 440.
  Otherwise run the 23 controls plus 150 coupled pairs chosen by a script with seed 2026.

### 3.2 Foremerge 1.0 run records, setup A: agent-written pairs (catches)

- Source: `github.com/naw103/foremerge`, tag v1.0.0 (0267e6b), folder
  `benchmarks/results/2026-12-13/`. Apache-2.0. Read from a local clone; patches not copied here.
- Base: boltons 26.2.0, commit 4332b35 (BSD-3-Clause).
- Pairs: the 96 counted runs of setup A (no coordination). Each run has two independent agent
  patches against the base.
- Truth, from the records (`merge_clean`, `merged_tests_pass`): hidden tests run on a real git
  merge.

| Group | Runs | Task pairs | Truth |
|---|---|---|---|
| Textual conflict | 36 | 9 | breaks (git reports it) |
| Git-clean break | 32 | 8 | breaks (merge is clean, hidden tests fail) |
| Not broken | 28 | 7 | does not break |

Conditions I accept for this set:

1. Setup A only. In setups B and C one branch usually already contains the other's work.
2. Runs are not independent: 96 runs are 24 task pairs × 4 (two agents, two repeats). The
   git-clean breaks are 32 runs but only 8 task pairs. Both views are reported, and 8 is small.
3. Textual and git-clean breaks are reported separately, never as one combined number.
4. The truth is Foremerge's hidden tests, written by a model from another provider. Pair e09's
   hidden test is faulty, but all four e09 runs in setup A are textual conflicts, so it does not
   affect these labels.
5. The tasks were chosen to collide. The catch rate says how well a predictor separates these 96
   pairs. It does not say how often real work collides.
6. Blindness: the records were published Dec 13. My rules were tagged Dec 17 and Dec 21, and
   Layer 3's rule was decided on Dec 12. No chat on my side opened the patches before Dec 24.
7. Pair e16 (built to collide, did not break in any of its 4 runs) counts as "does not break".

### 3.3 Blind planted set (catches)

- Source: `conflict-bench`, 30 pairs on one small Python project (`stationkit`), MIT. Built on
  Dec 24 by a separate chat that knew only the problem statement and not this tool's layers.
  The generator reports about 20 breaking and 10 safe pairs.
- Truth: in a SEALED zip (oracle tests, `verify.py`, answer key). A pair breaks if `git merge`
  of the two branches reports a textual conflict, or the merge is clean and the oracle tests fail.
  The project's own test suite is not the truth.
- Seal: SHA-256 `3e6ab954a0226ca8874f75cfed2f983c1f90e938d974f1e40c51bb77f636c0eb`, committed in
  `eval/sealed_hashes.md` (f8c9229) before any run. The zip is opened only after every predictor
  has run on this set; then the hash is checked and `verify.py` gives the truth.
- The merged state is always a real `git merge` of two branches made at the base, never one
  patch applied on top of the other.

### 3.4 PRshik Hall of Fame: three real cases (case studies, never a rate)

- Source: `github.com/christopherwang0129SE/mergeguard`, commit 2ec51cd, MIT. Replayed as local
  branches with its `demo/replay.py --no-venv`.
- Cases: pymc-labs/daimon #14 × #17, ThinkersJournal/KISS #311 × #315,
  elastic/observability-migration-platform #381 × #383. All Python. In each, two real pull
  requests passed alone, merged cleanly and broke `main`.
- Reported one by one: flagged or not, and why. Three cases are never turned into a percentage.

## 4. What "breaks" means

A pair breaks if either
- git reports a **textual conflict** when the two branches are merged, or
- the merge is clean and **tests fail on the merged code** (a git-clean break).

The two kinds are always reported separately. Git already reports the first kind for free.

## 5. From verdicts to the table

| Predictor output | Counted as |
|---|---|
| `conflict` | flagged |
| `safe` | not flagged |
| `same edit` | not flagged; same-edit pairs are also counted and reported on their own line |
| no verdict (crash, replay failure, a patch that will not apply) | "errored": never dropped, shown separately |

For git merge-tree: conflict = flagged, clean = not flagged. For merge-semantics: any finding =
flagged, no finding = not flagged; a failure to run = errored.

Time limit: a pair that takes more than 5 minutes for one predictor is stopped and counted as
errored for that predictor. The limit is the same for every predictor.

## 6. Scoring

- **One 2×2 table per predictor per data set:** flagged and breaks (TP), flagged and does not
  break (FP), not flagged and breaks (FN), not flagged and does not break (TN).
- **Catch rate** = TP / (TP + FN). **False-alarm rate** = FP / (FP + TN). The two always appear
  side by side, each with its counts ("6 of 8"), never as a bare percentage.
- **Errored pairs:** rates are computed over the pairs that were scored. The number of errored
  pairs is printed next to every rate.
- **Range:** a Wilson 95% interval on every rate.
- **Foremerge:** reported per run, and per task pair as "k of 4 runs flagged" for each of the 8
  git-clean task pairs, with no caught / not-caught cut-off. Under the per-run table: the runs
  repeat 8 task pairs, so the per-run range overstates the certainty.
- **Filter-then-test row,** per predictor, on Foremerge setup A and on the blind set: pairs
  flagged (F of N) and breaks caught (TP of B), textual and git-clean shown separately. It assumes
  a retest of the merged code catches every break, which holds on these sets because "break" is
  defined by the tests failing.
- **STALE-bench** has no breaking pairs, so only false-alarm rates are reported there, for the
  417 coupled pairs and the 23 controls separately.
- Every number comes from a script reading the result CSVs in `results/`. None is typed by hand.
- Every miss and every false alarm gets a one-line category in the error analysis.

## 7. Predictions, written before any run

### Mine

| # | Pairs | My prediction |
|---|---|---|
| 1 | Foremerge, 36 textual runs | Layer 1 flags 36 of 36 |
| 2 | Foremerge, 32 git-clean breaks | Layers 1+2 flag 0 of 32. Layers 1+2+3 flag 32 of 32 |
| 3 | Foremerge, 28 runs that do not break | Layers 1+2+3 flag 4 of 28 |
| 4 | STALE-bench, 417 Django pairs | Layers 1+2+3 flag about 40% |
| 5 | STALE-bench, 23 controls | Layers 1+2+3 flag 0 of 23 |
| 6 | PRshik: KISS | Layer 3 flags it: yes |
| 7 | PRshik: daimon | Layer 3 flags it: no (I first said yes, and changed it on Dec 27, before any run, after reading the note below about class fields) |

### Notes from reading the data (the task chat's, not mine)

- git merge-tree should flag all 36 textual Foremerge runs and none of the other 60, because the
  truth for "textual" is git's own merge.
- KISS has the same shape as scenario E in my practice repo: a function's return value changed,
  and the other pull request added a call to it, with no shared file.
- daimon's change is to the fields of a class. `functions_in` lists functions and methods only,
  so a changed class body may be invisible to Layers 2 and 3. My prediction 7 follows this note.
- Every STALE-bench coupled pair shares a `.py` file, so Layers 2 and 3 can be expected to flag
  many of them. All of those flags are false alarms.
- merge-semantics looks for removed and renamed names. Three of the 8 git-clean task pairs are
  renames (e10, e11, e12).
- Blind set: no prediction. Nobody on my side has seen its pairs.

## 8. Limits

- **Small numbers on the catch side:** 8 git-clean task pairs in Foremerge, about 20 breaking
  pairs in the blind set, 3 case studies. Counts are shown with every rate and the ranges are wide.
- **Foremerge's tasks were chosen to collide,** on one library, by its own authors.
- **The blind set was written by an LLM,** on one small invented project. It is not real code.
- **STALE-bench has no licence,** so it is used for measurement only, and it has no breaking pairs
  among its shipped patches.
- **Python only,** and three sources. Nothing here says how often real parallel work collides.
- **The sealed zip:** on Dec 24, two minutes after it was hashed, the sealed zip was unpacked into
  a folder by mistake. I did not open or read any file inside. On Dec 25 the unpacked copy was
  deleted and the zip re-hashed: the hash is unchanged. No predictor had run on the blind set.
- **Tests are AI-assisted.** The product code and anything that decides a verdict or a score are
  mine.

## 9. Change rule

After the first run on any data set, this file is not edited silently. Any change is added below
as a dated amendment with its reason.

### Amendments

**Dec 29, 2026: how a STALE-bench pair becomes two PRs.** Written after plumbing checks on a few
Django pairs and the 10 timing pairs, before the full run. No detection rule changed; the tags have
not moved.

1. Both PRs of a pair start from the pair's one `base_commit`. That is how STALE-bench replays them,
   and its "does not break" label is about that setup.
2. A PR is its `code.patch` followed by its `test.patch`, the same as the other two sets, whose
   patches include tests.
3. A patch is applied with plain `git apply`. If it does not fit, `git apply --3way` is tried. If
   that reports a conflict, the pair is errored. A fit check with no predictor gave: 305 pairs
   plain, 127 three-way, 8 errored. The CSV column `apply` says which, and results are shown for
   all scored pairs and for the plain-only pairs.
4. Tried and dropped the same day: starting each PR from its own base. In at least 223 of the 440
   pairs the older PR is already inside the newer PR's base, so the two were never side by side.
   Git's merge check reported conflicts on pairs the benchmark says merge cleanly, which is how I
   noticed.
5. A limit that follows from this: these are not PRs that were open at the same time. In at least
   223 of the 440 pairs the older PR had already been merged into Django before the newer one was
   written. The benchmark replays them as if they were side by side, and so do I. The false-alarm
   rate is for that replay, not for PRs that really were open together.

**Dec 31, 2026: merge-semantics is tried on 10 STALE-bench pairs only.** Written after a timing
trial of the first three pairs in file order (the first two were stopped at the 5-minute limit, the
third was still running), and before the other seven.

1. merge-semantics is run on the first 10 pairs of `instances/django.jsonl`, in file order. They
   are not hand-picked, and they include the pairs of the timing trial.
2. The other 430 pairs are "not run". They are not counted as errored.
3. In the results, merge-semantics gets no false-alarm rate on this set. It gets one line:
   "errored (time limit) on N of 10 tried, 430 not run, on this machine".
4. Why: at 5 minutes a pair, all 440 would take about 37 hours and the 173-pair sample of section
   3.1 about 14 hours, for an outcome the trial already shows. The limit is the same for every
   predictor and covers only the tool's own call, not my adapter. This finding is narrow: the tool
   did not finish in 5 minutes on Django in my setup. On the two smaller sets it ran in seconds.
5. Not scored: one of the 10 pairs is also run once with no limit, stopped after 60 minutes, to
   see whether the tool is slow or does not finish. The outcome is added below when it is known.

**Dec 31, 2026, later the same day: outcomes for the note above.**

- All 10 tried pairs were stopped at the 5-minute limit: "errored (time limit) on 10 of 10 tried,
  430 not run, on this machine".
- The unlimited run (not scored): on the tenth pair, `django__17554_19884`, the tool finished in
  6.4 minutes on my machine. So on Django it is slower than the limit, not stuck. At that speed all
  440 pairs would take about 47 hours. The limit was fixed on Dec 27, before any run, and is the
  same for every predictor, so the 10 pairs stay "errored".
- One of the 10 rows shows 1,467 seconds, not 300. The limit fired at 300 seconds, but my runner
  only stopped the tool itself and then waited for the git processes it had started. The runner was
  changed to stop the whole process tree (92075f8). Of the seven pairs run after that, six took
  300.2 to 300.5 seconds and one took 355.7 seconds, so stopping the process tree still took
  nearly a minute once. The verdicts do not change: all 10 are errored.
- On Windows the tool reads git's output with the system's default encoding and prints decoding
  errors for some Django files, then carries on without them. Two checks on whether that changed
  results already pushed, both with `results/checks/compare.py` (verdict, number of findings,
  kinds and names, pair by pair):
  - blind set: run again on my machine with Python forced to read UTF-8 (`PYTHONUTF8=1`).
    `results/checks/merge_semantics_blind_utf8.csv`: 0 of 30 pairs differ.
  - Foremerge setup A: run again by the task chat on its own Linux machine, where output is read
    as UTF-8. `results/checks/merge_semantics_foremerge_a_utf8_linux.csv`: 0 of 96 runs differ.
    This file was not produced on my machine.

**Jan 1, 2027: the three real cases. Written before they are run.**

- Name: from now on section 3.4's cases are called "the three real cases" (daimon, KISS,
  elastic), after the projects where the breaks happened. The source and predictions 6 and 7
  are unchanged. The source is credited in `eval/real_cases.json`: the MergeGuard project
  collected them and pinned the commits.
- Setup: each case is two real pull requests that exist as commits, so no patch is applied and
  the adapter is not used. The base is the pinned merge-base; each PR is its pinned head commit.
  Every predictor is called as in the other runs, with the same 5-minute limit, by
  `run_cases.py` (AI-assisted plumbing). Results go to `results/case_studies.csv`.
- Licences: daimon is MIT and KISS is CC0-1.0. The elastic project is under the Elastic
  License 2.0. None of their files is copied into this repository; the projects are cloned
  locally and only verdicts are published.
