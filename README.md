# Futoshiki Blitz

[![make.fun](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/theyschool/futoshiki-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/theyschool/futoshiki-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Entry for the [make.fun](https://make.fun) bounty "Futoshiki Blitz: Fastest
Inequality Grid Solver". `main.py` (Python 3 standard library only) reads one
batch of Futoshiki puzzles (grid sizes 4–8, up to 32 puzzles) from
`/input/<id>.in` and writes the solved grids to `/output/<id>.out`, honoring
`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` when set.

## How it solves

Each cell keeps a bitmask of its possible values. A work queue propagates
every shrink: a cell reduced to one value removes that value from its row and
column, and every inequality pushes the other cell's bound — the larger cell
must exceed the smaller cell's minimum, the smaller cell must stay below the
larger cell's maximum — so bounds travel through empty cells instead of only
being checked against filled ones. Whenever the queue drains, each row and
column is scanned for hidden singles with a once/twice bitmask pass. Search
then branches on the open cell with the fewest values left (MRV, ties broken
toward the cell in the most inequalities), copying the mask list per guess.

## Local check

```sh
MAKEFUN_INPUT_DIR=/path/to/input MAKEFUN_OUTPUT_DIR=/path/to/output \
  python3 -P -s main.py
# or, by hand, pipe a batch through standard input:
python3 -P -s main.py < sample.txt
```

Verified against the bounty's public examples and against locally generated
minimal-clue batches (20× 8×8 with many inequalities, 30 mixed sizes, 32× 8×8
sparse), each solved well inside the 1.9 s per-test cap.
