#!/usr/bin/env python3
"""0/1 Knapsack Blitz -- adaptive exact solver (make.fun entry).

Reads one batch of knapsack cases and writes one maximum total value per
case.  The grading harness mounts the batch at /input/<id>.in and expects
the answers at /output/<id>.out (standard input is closed there); under its
process driver those mounts are named by MAKEFUN_INPUT_DIR /
MAKEFUN_OUTPUT_DIR, which this program honours.  When run with explicit
paths, or with no /input present, it falls back to stdin/stdout so the same
file can be tested locally.

Method choice per case (exact in every branch -- nothing here is a
heuristic, greedy or fractional approximation):  * drop items heavier than W and items of value 0 (they can never help);
  * if every usable item fits, the answer is their total value;
  * otherwise pick the cheapest exact method by estimated work:
      - weight DP   when n * W is small   (cost ~ n * W cells),
      - value DP    when n * total value is small (cost ~ n * V cells),
      - meet-in-the-middle when n is small (cost ~ 2 ** (n / 2) subsets),
      - Pareto frontier of nondominated (weight, value) pairs as a safety
        net if a case met none of the bounds above (the rules say every
        case meets one, so this should never run on the graded tests).
The DPs are written with C-level map/max/min over list slices so a
~1.2M-cell DP costs a few hundred ms of interpreter time instead of
seconds of Python-level looping.  Every slice update reads the pre-item
table (slices are copies), so the 0/1 "each item at most once" rule holds.

Bounds respected: 1 <= weight <= 10**12, 0 <= value <= 10**9,
0 <= W <= 10**18, N <= 20000, T <= 2000, at most 60000 items per test.
Standard library only; no network; deterministic output.
"""

import os
import sys
from bisect import bisect_right

INF = 10 ** 30


def weight_dp(items, cap):
    """Max value with total weight <= cap. items: list of (weight, value),
    all weights <= cap, values > 0. Cost ~ len(items) * cap cells."""
    dp = [0] * (cap + 1)
    lim = 0  # only dp[0..lim] can be nonzero so far
    for wi, vi in items:
        nl = lim + wi
        if nl > cap:
            nl = cap
        # dp[wi..nl] = max(dp[wi..nl], dp[0..nl-wi] + vi), old table only:
        # both slices are copies, evaluated before the assignment.
        dp[wi:nl + 1] = list(
            map(max, dp[wi:nl + 1], map(vi.__add__, dp[:nl + 1 - wi]))
        )
        lim = nl
    return max(dp)


def value_dp(items, cap, total_value):
    """Max value with total weight <= cap, via min-weight-per-value table.
    dp[v] = lightest weight achieving value exactly v (INF if impossible).
    Cost ~ len(items) * total_value cells."""
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    lim = 0  # only dp[0..lim] can be reachable so far
    for wi, vi in items:
        nl = lim + vi
        if nl > total_value:
            nl = total_value
        dp[vi:nl + 1] = list(
            map(min, dp[vi:nl + 1], map(wi.__add__, dp[:nl + 1 - vi]))
        )
        lim = nl
    for v in range(lim, -1, -1):
        if dp[v] <= cap:
            return v
    return 0


def meet_in_the_middle(items, cap):
    """Exact solver for small n: split in half, enumerate subset sums of
    each half (pruning any subset heavier than cap), keep the left half's
    nondominated (weight, value) pairs, binary-search the best partner for
    every right subset. Cost ~ 2 ** (n / 2) subsets."""
    half = len(items) // 2
    left = items[:half]
    right = items[half:]
    sums = [(0, 0)]
    for wi, vi in left:
        sums += [(w + wi, v + vi) for w, v in sums if w + wi <= cap]
    sums.sort()
    lw = []  # weights of nondominated left subsets, increasing
    lv = []  # their values, strictly increasing
    best = -1
    for w, v in sums:
        if v <= best:
            continue
        if lw and w == lw[-1]:
            lv[-1] = v  # same weight, strictly better value: replace
        else:
            lw.append(w)
            lv.append(v)
        best = v
    sums = [(0, 0)]
    for wi, vi in right:
        sums += [(w + wi, v + vi) for w, v in sums if w + wi <= cap]
    ans = 0
    for w, v in sums:
        i = bisect_right(lw, cap - w) - 1
        if i >= 0:
            tot = v + lv[i]
            if tot > ans:
                ans = tot
    return ans


def pareto_frontier(items, cap):
    """Fallback exact solver: keep the list of (weight, value) pairs no
    other pair beats (lighter-or-equal weight with >= value), built item
    by item. Only used if a case met none of the four stated bounds."""
    frontier = [(0, 0)]
    for wi, vi in items:
        cand = frontier + [
            (w + wi, v + vi) for w, v in frontier if w + wi <= cap
        ]
        cand.sort()
        pruned = []
        best = -1
        for w, v in cand:
            if v > best:
                pruned.append((w, v))
                best = v
        frontier = pruned
    return frontier[-1][1] if frontier else 0


def solve_case(raw_items, cap):
    """Exact maximum total value for one case."""
    if cap <= 0 or not raw_items:
        return 0
    # Usable items only: weight <= cap and value > 0. Zero-value items add
    # nothing; overweight items can never be taken.
    items = [(w, v) for w, v in raw_items if w <= cap and v > 0]
    if not items:
        return 0
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= cap:
        return total_v  # bound (4): everything fits
    n = len(items)
    # Lightest items first keeps the DP's live window small early on.
    items.sort()
    cost_w = n * cap if cap <= 2000000 else None
    cost_v = n * total_v if total_v <= 2000000 else None
    cost_m = (1 << ((n + 1) // 2)) if n <= 40 else None
    if cost_w is not None and (cost_v is None or cost_w <= cost_v) \
            and (cost_m is None or cost_w <= cost_m):
        return weight_dp(items, cap)
    if cost_v is not None and (cost_m is None or cost_v <= cost_m):
        return value_dp(items, cap, total_v)
    if cost_m is not None:
        return meet_in_the_middle(items, cap)
    return pareto_frontier(items, cap)


def solve_all(nums):
    """nums: flat list of ints, first is T. Returns list of answers."""
    t = nums[0]
    p = 1
    out = []
    for _ in range(t):
        n = nums[p]
        cap = nums[p + 1]
        p += 2
        chunk = nums[p:p + 2 * n]
        p += 2 * n
        out.append(solve_case(list(zip(chunk[0::2], chunk[1::2])), cap))
    return out


def find_io():
    """Return (input_path, output_path) for this run.

    The harness mounts the batch at /input and expects answers at /output;
    under its process driver those mounts are stand-ins named by
    MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR, so honour the variables
    whenever they are set (the null-entry template in the kit does the
    same: os.environ.get('MAKEFUN_INPUT_DIR', '/input'))."""
    if len(sys.argv) > 1:
        inp = sys.argv[1]
        outp = sys.argv[2] if len(sys.argv) > 2 else None
        return inp, outp
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = sorted(os.listdir(in_dir))
    except OSError:
        names = []
    ins = [nm for nm in names if nm.endswith(".in")]
    if ins:
        stem = ins[0][:-3]
        return os.path.join(in_dir, ins[0]), \
            os.path.join(out_dir, stem + ".out")
    return None, None  # fall back to stdin / stdout


def main():
    inp, outp = find_io()
    if inp is not None:
        with open(inp, "rb") as fh:
            data = fh.read()
    else:
        data = sys.stdin.buffer.read()
    nums = list(map(int, data.split())) if data.strip() else [0]
    answers = solve_all(nums)
    text = "\n".join(map(str, answers))
    if answers:
        text += "\n"
    if outp is not None:
        os.makedirs(os.path.dirname(outp), exist_ok=True)
        with open(outp, "w") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
