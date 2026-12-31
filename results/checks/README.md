# Checks on the merge-semantics results

On Windows, merge-semantics (b883e72) reads git's output with the system's default encoding
(cp1252) and prints decoding errors for files it cannot read that way. These files check whether
that changed the results in `results/merge_semantics_*.csv`.

| File | What it is | Compared with | Result |
|---|---|---|---|
| `merge_semantics_blind_utf8.csv` | the 30 blind pairs, run again on my Windows machine with `PYTHONUTF8=1` (Dec 31, 2026) | `results/merge_semantics_blind.csv` | 0 of 30 differ |
| `merge_semantics_foremerge_a_utf8_linux.csv` | the 96 Foremerge setup A runs, run again by the AI task chat on its own Linux machine (Linux, Python 3.13, git 2.43; output read as UTF-8; Dec 31, 2026). Not produced on my machine | `results/merge_semantics_foremerge_a.csv` | 0 of 96 differ |

To repeat a comparison:

    python results/checks/compare.py results/merge_semantics_blind.csv results/checks/merge_semantics_blind_utf8.csv
    python results/checks/compare.py results/merge_semantics_foremerge_a.csv results/checks/merge_semantics_foremerge_a_utf8_linux.csv

`compare.py` compares, for every pair, the verdict, the number of findings, the kinds of finding
and the (kind, name) of each finding. Timings are not compared. It is AI-assisted plumbing.
