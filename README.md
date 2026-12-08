# u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313

[![make.fun](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/oxrhein/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/rank.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/oxrhein/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reward.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Adaptive exact 0/1 knapsack solver for the make.fun bounty "0/1 Knapsack
Blitz: Fastest Solver Wins" — one Python 3.13 program, standard library
only, no network. It reads a batch of cases from `/input/<id>.in` (or
`MAKEFUN_INPUT_DIR`) and writes one maximum total value per case to
`/output/<id>.out` (or `MAKEFUN_OUTPUT_DIR`).

Per case it drops items heavier than the capacity and zero-value items,
answers immediately when everything fits, and otherwise picks the cheapest
exact method by estimated work: weight DP (`n * W` cells), value DP
(`n * total value` cells), or meet-in-the-middle (`2 ** (n / 2)` subsets),
with a Pareto-frontier solver as a safety net. The DPs use C-level
`map`/`max`/`min` over list slices, so a ~1.2M-cell DP runs in ~0.1 s
instead of seconds of Python-level looping. Nothing here is greedy,
fractional, or approximate — every branch is exact.

## Run it

```sh
python3 main.py <input-file> <output-file>
```

Input format: first line `T`, then per case a line `N W`, then `N` lines
of `weight value`. Output: one line per case, the maximum total value.

## Verification (local)

- Kit `grade-local` (`--driver process`): 100/100, all 4 public examples
  pass (ex1-brief, ex2-brief, ex3-edges, p1-practice).
- 400 randomized cases checked against brute force (N <= 14, incl. W = 0,
  W = 10^18, weights up to 10^12, values up to 10^9): 0 failures.
- 120 randomized medium cases checked against a textbook DP / Pareto
  frontier (weight-DP, value-DP and meet-in-the-middle paths): 0 failures.
- Hidden-test-shaped timings on this machine: N=150/W=8000 (1.2M cells)
  0.14 s; N=20000/W=60 0.14 s; N=500 values 1-4 0.05 s; MITM N=30 0.04 s;
  1500 small cases 0.007 s; 3x 15000 all-fit cases ~0.004 s each;
  N=20000/W=4000 with 250 usable items 0.08 s; 20 cases N=80-120/W=500-800
  0.14 s total.
