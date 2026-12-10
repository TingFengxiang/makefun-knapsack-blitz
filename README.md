# makefun-knapsack-blitz

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

An exact 0/1 knapsack solver in pure Python 3.13, standard library only, built for speed: it reads a batch of instances from standard input and writes the maximum achievable total value per case.

Input format: first line T, then per case a line `N W`, then N lines of `weight value`.

How it stays fast: a packed bitset DP (the whole value/weight table in one Python int, one big-int shift per item, all in C) when that wins on cost, meet-in-the-middle for small N, otherwise the classic DP on whichever dimension is smaller. Exact optimal answers only, no heuristics.

Verified locally: 300 random small cases against brute force, edge cases (zero-weight items, zero capacity, items heavier than capacity), both fallback paths against a reference DP, and timed runs (N=200, W=5000 in 0.10s; N=500, W=100000 with tiny values in 0.06s).

## Run it

```sh
python3 main.py < input.txt
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
