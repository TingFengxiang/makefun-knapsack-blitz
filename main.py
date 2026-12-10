#!/usr/bin/env python3
"""Entry for make.fun "0/1 Knapsack Blitz: Fastest Solver Wins" bounty.

Reads a batch of 0/1 knapsack instances from standard input and writes one
line per case holding the maximum achievable total value within capacity W.

Input format (per the bounty brief):
    T
    N W
    w1 v1
    ...
    wN vN
    (repeated T times)

Exact optimal integer answers only. Standard library only, no network.

Speed strategy
--------------
1. Dominance pruning: drop any item another item beats on both weight
   and value, and drop items heavier than the capacity.
2. Packed bitset DP (the fast path): one Python int holds the whole table.
   Bit v*(W+1)+w is set when value v is achievable with total weight
   exactly w. Adding an item is a single big-int shift plus two masks,
   all executed in C, so each item costs O(table size / word size).
   The masks keep every value block inside 0..W and the total value
   inside 0..V, so no bit can spill into a neighbouring block.
3. Fallbacks when the packed table would be too big: meet-in-the-middle
   for N <= 40, otherwise the classic DP on whichever dimension
   (N*W or N*V) is smaller.
"""

import sys

# Packed table size limit in bits (about 8 MB per integer).
PACKED_LIMIT_BITS = 64_000_000


def solve_one(items, W):
    """Maximum total value with total weight <= W. items: list of (w, v)."""
    base = 0
    useful = []
    for w, v in items:
        if v <= 0 or w > W:
            continue
        if w == 0:
            base += v  # free value, always take
        else:
            useful.append((w, v))
    if not useful:
        return base

    # NOTE: no dominance pruning here. Dropping an item just because
    # another item is lighter and more valuable is WRONG for 0/1
    # knapsack: the optimal solution may take both (e.g. items
    # (1,16) and (3,11) with capacity 30: the optimum takes both).
    # Only weight/value filtering above is safe.
    total_v = sum(v for _, v in useful)
    n = len(useful)

    # Pick the cheapest exact method by estimated cost. Packed bitset
    # work is done in C on big ints (bytes of table touched per item);
    # the classic DPs cost one Python loop iteration per cell.
    table_bytes = (total_v + 1) * (W + 1) / 8
    packed_s = n * table_bytes * 6 / 8e9
    weight_s = n * W * 1.2e-7
    value_s = n * total_v * 1.2e-7

    # Fast path: packed bitset DP, when the table fits in memory and
    # the estimate says it beats both classic DPs.
    if (
        (total_v + 1) * (W + 1) <= PACKED_LIMIT_BITS
        and packed_s <= weight_s
        and packed_s <= value_s
    ):
        return base + _packed(useful, W, total_v)

    # Medium N: meet in the middle.
    if n <= 40:
        return base + _meet_in_middle(useful, W)

    # Fallback: classic DP on the smaller dimension.
    if weight_s <= value_s:
        return base + _weight_dp(useful, W)
    return base + _value_dp(useful, W, total_v)


def _packed(items, W, total_v):
    """Packed bitset DP. Returns the max value achievable within W."""
    stride = W + 1
    # geom has one bit at the start of every value block (weight 0).
    # Built by doubling, not by pow(x, V+1): raising a huge int to a
    # huge power is quadratic, doubling is a handful of linear shifts.
    geom = 1
    done = 1
    while done < total_v + 1:
        take = min(done, total_v + 1 - done)
        geom |= (geom & ((1 << (take * stride)) - 1)) << (done * stride)
        done += take
    full_mask = (1 << ((total_v + 1) * stride)) - 1
    low_mask = (1 << stride) - 1  # one value block, weights 0..W
    dp = 1  # value 0, weight 0
    value_masks = {}
    for wt, val in items:
        # Only source bits with weight <= W - wt may take this item,
        # otherwise the shifted bit would spill into the next block.
        item_mask = ((1 << (W - wt + 1)) - 1) * geom
        # Only source bits with value <= total_v - val, so the result
        # stays inside the packed table.
        vmax = total_v - val
        vm = value_masks.get(vmax)
        if vm is None:
            vm = (1 << ((vmax + 1) * stride)) - 1
            value_masks[vmax] = vm
        dp |= ((dp & item_mask & vm) << (val * stride + wt))
        dp &= full_mask
    # Highest value block holding any weight bit <= W.
    top = (dp.bit_length() - 1) // stride
    for v in range(min(top, total_v), -1, -1):
        if (dp >> (v * stride)) & low_mask:
            return v
    return 0


def _meet_in_middle(items, W):
    """Exact solver for small N: enumerate both halves, prune, combine."""
    n = len(items)
    half = n // 2
    left = _subsets(items[:half], W)
    right = _subsets(items[half:], W)
    # right: keep only Pareto-optimal (weight asc, value strictly rising)
    right.sort()
    rw, rv = [], []
    best = -1
    for w, v in right:
        if v > best:
            rw.append(w)
            rv.append(v)
            best = v
    import bisect
    ans = 0
    for w, v in left:
        if w > W:
            continue
        i = bisect.bisect_right(rw, W - w) - 1
        if i >= 0 and v + rv[i] > ans:
            ans = v + rv[i]
    return ans


def _subsets(items, W):
    out = [(0, 0)]
    for wt, val in items:
        out += [(w + wt, v + val) for w, v in out if w + wt <= W]
    return out


def _weight_dp(items, W):
    """Classic DP over capacity. dp[w] = max value with weight <= w."""
    dp = [0] * (W + 1)
    for wt, val in items:
        prev = dp
        for w in range(W, wt - 1, -1):
            nv = prev[w - wt] + val
            if nv > dp[w]:
                dp[w] = nv
    return dp[W]


def _value_dp(items, W, total_v):
    """Classic DP over value. dp[v] = min weight achieving value v."""
    inf = W + 1
    dp = [inf] * (total_v + 1)
    dp[0] = 0
    for wt, val in items:
        for v in range(total_v, val - 1, -1):
            nw = dp[v - val] + wt
            if nw < dp[v]:
                dp[v] = nw
    for v in range(total_v, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    t = data[0]
    idx = 1
    out = []
    for _ in range(t):
        if idx + 1 >= len(data):
            break
        n, W = data[idx], data[idx + 1]
        idx += 2
        items = []
        for _ in range(n):
            if idx + 1 >= len(data):
                break
            items.append((data[idx], data[idx + 1]))
            idx += 2
        out.append(str(solve_one(items, W)))
    sys.stdout.write("\n".join(out) + ("\n" if out else ""))


if __name__ == "__main__":
    main()
