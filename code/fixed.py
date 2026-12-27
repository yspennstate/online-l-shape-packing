#!/usr/bin/env python3
"""Exact checks of the fixed family of L-shape inputs.
python3 -B fixed.py --policies 5 --placements 8
Uses the rectangle intersection test from verify.py.
"""
import argparse
from itertools import product
from math import comb
from verify import Shape, rectangles, disjoint


def words(size):
    # 0 means lower half and 1 means upper half.
    return list(product(range(2), repeat=size))


def histogram(n):
    return [comb(n-1, k) for k in range(n)]


def all_policies(n):
    # The bit at each prefix is 1 iff x >= q_t. Include every possible
    # dependence on observed path history, without any feasibility filter.
    paths = words(n-1)
    nodes = len(paths)-1
    total = 1 << nodes
    for policy in range(total):
        counts = [0]*n
        seen = set()
        for path in paths:
            pos = mark_word = marked = 0
            for half in path:
                high = (policy >> pos) & 1
                mark = high != half
                mark_word = 2*mark_word + mark
                marked += mark
                pos = 2*pos+1+half
            seen.add(mark_word)
            counts[marked] += 1
        assert len(seen) == len(paths)
        assert counts == histogram(n)
    print(f"thresholds n={n} policies={total} paths_each={len(paths)} bijections={total}")


def materialize(n, path):
    # x unit is 1/(4*n*(2*n)^(N-1)), y unit is 2^(-N-1).
    N = 2**n - 1
    X, Y = 4*n*(2*n)**(N-1), 2**(N+1)
    a, b = 1, N
    shapes = []
    for half in path+(None,):
        t = (a+b)//2
        py = 2**(N-t)
        item = Shape((2*n)**(a-1), py, n*(2*n)**(b-1), py)
        shapes.append((item, n*(2*n)**(t-1)))
        if half == 0:
            b = t-1
        elif half == 1:
            a = t+1
        else:
            assert a == b == t
    return shapes, X, Y


def place(n, shapes, X, Y, guesses):
    c = e = 0
    bins = [[]]
    last_y = None
    previous = None
    for (item, T), guess in zip(shapes, guesses+(None,)):
        if last_y is not None:
            assert last_y != item.py
            observed_upper = item.py < last_y
            if previous != observed_upper:
                bins.append([])
                c = e = 0
        if guess == 1:
            assert item.dx % n == 0
            x = (n-1-e)*(item.dx//n)
            assert x >= 2*T
            e += 1
        else:
            x = c*item.px
            assert x < T
            c += 1
        parts = rectangles(item, x, item.dy, X, Y)
        assert all(disjoint(earlier, parts) for earlier in bins[-1])
        bins[-1].append(parts)
        last_y = item.py
        previous = guess
    assert sum(map(len, bins)) == n
    return len(bins)


def all_placements(n):
    paths = words(n-1)
    zero = [0]*n
    unique = set()
    for path in paths:
        shapes, X, Y = materialize(n, path)
        unique.add(tuple(s for s, _ in shapes))
        counts = [0]*n
        for guesses in paths:
            cost = place(n, shapes, X, Y, guesses)
            assert cost == 1 + sum(x != y for x, y in zip(path, guesses))
            counts[cost-1] += 1
            if not any(guesses):
                zero[cost-1] += 1
        assert counts == histogram(n)
        assert 2*sum((i+1)*v for i, v in enumerate(counts)) == (n+1)*len(paths)
    assert len(unique) == len(paths)
    assert zero == histogram(n)
    print(f"packing n={n} inputs={len(paths)} input_guess_pairs={len(paths)**2} "
          f"counts_by_bins_1_to_n={zero}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--policies', type=int, default=5, choices=range(1, 6))
    parser.add_argument('--placements', type=int, default=8, choices=range(1, 10))
    args = parser.parse_args()
    if not __debug__:
        parser.error("enable assertions")
    print(f"seed=none (exhaustive) policies=1..{args.policies} placements=1..{args.placements}")
    for i in range(1, args.policies+1):
        all_policies(i)
    for i in range(1, args.placements+1):
        all_placements(i)
    print("PASS")
