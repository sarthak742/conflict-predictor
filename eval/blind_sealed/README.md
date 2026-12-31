# conflict-bench: SEALED part

Do not open before the tool under test has produced its predictions.

    ANSWER_KEY.json   {pair_id: {breaks, conflict, mechanism, why, a_title, b_title}}
    oracle/           pair_XX_test.py, run on the merged code of pair XX
    verify.py         re-derives every truth value from scratch
    generator/        the scripts and pair definitions the benchmark was built from

Check the whole set (needs git and pytest; about a minute):

    python verify.py --public path/to/conflict-bench

`breaks` is true when `git merge` conflicts ("conflict": true) or when at least
one oracle test fails on the cleanly merged code.
