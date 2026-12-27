#!/usr/bin/env python3
"""Exact finite checks for LGRAPH023. No packages, randomness or external data.
Run in the results directory with Python 3.9+:
python3 -B verify.py --grid 6 --explicit 11 --recursive 8
"""
import argparse
from fractions import Fraction as F
from itertools import combinations, combinations_with_replacement, product
from typing import NamedTuple, Union

Scalar = Union[int, F]


class Shape(NamedTuple):
    px: Scalar
    py: Scalar
    dx: Scalar
    dy: Scalar


def rectangles(s, x, y, X, Y):
    """Allow distinct integer units for the two sides of the square."""
    assert 0 <= x <= s.dx and 0 <= y <= s.dy
    assert 0 < s.px <= X - s.dx and 0 < s.py <= Y - s.dy
    return ((x, y, x + X - s.dx, y + s.py),
            (x, y, x + s.px, y + Y - s.dy))


def disjoint(A, B):
    for l, b, r, t in A:
        for u, v, w, z in B:
            if l < w and u < r and b < z and v < t:
                return False
    return True


def grid(D):
    for k in (2, 3, 6):
        groups = {}
        sides = [(p, D - length, a)
                 for length in range(1, D + 1) if k * length > D
                 for p in range(1, length + 1) for a in range(D - length + 1)]
        for (px, dx, x), (py, dy, y) in product(sides, repeat=2):
            cell = k * x // D, k * y // D
            arm = rectangles(Shape(px, py, dx, dy), x, y, D, D)
            groups.setdefault(cell, []).append((x, y, x + px, y + py, arm))
        pairs = legal = 0
        for group in groups.values():
            for A, B in combinations_with_replacement(group, 2):
                x, y, r, t, arm = A
                u, v, w, z, other = B
                predicted = (r <= u and t <= v) or (w <= x and z <= y)
                actual = disjoint(arm, other)
                assert actual == predicted, (A, B)
                pairs += 1
                legal += actual
        print(f"grid k={k} placements={len(sides)**2} same-cell pairs={pairs} legal={legal}")
    # At exactly half span and without a cell restriction, the order can fail.
    s = Shape(1, 1, D // 2, D // 2)
    assert disjoint(rectangles(s, 0, 0, D, D), rectangles(s, D // 2, 0, D, D))
    # Even within one half-bin cell, shorter horizontal arms can break the order.
    s = Shape(1, 1, D - 2, 0)
    assert disjoint(rectangles(s, 0, 0, D, D), rectangles(s, 2, 0, D, D))
    print("boundary examples: half spans and short horizontal span both allow equal y")


def verify_starts(items, starts, X, Y):
    pairs = []
    for s, (x, y) in zip(items, starts):
        pairs.append(rectangles(s, x, y, X, Y))
    assert len(pairs) == len(items)
    assert all(disjoint(A, B) for A, B in combinations(pairs, 2))


def prefix_starts(items):
    x = y = 0
    starts = []
    for s in items:
        assert x < s.dx and y < s.dy
        starts.append((x, y))
        x += s.px
        y += s.py
    return starts


def exclusion(A, B, threshold, high, X, Y):
    """Test the extremes in both possible spatial orders for all x,y choices."""
    assert 0 < A.dx and 0 < B.dx and 0 < threshold <= A.dx
    assert 4 * max(A.dx, B.dx, A.px, B.px) <= X
    assert 4 * max(A.dy, B.dy, A.py, B.py) <= Y
    assert A.dy == A.py > 0 and B.dy == B.py > 0
    assert A.px > 0 and B.px > 0
    # Can A precede B? Try minimum x_A,y_A and maximum x_B,y_B.
    before = (threshold if high else 0) + A.px <= B.dx and A.py <= B.dy
    # Can B precede A? For x_A < threshold the upper endpoint is excluded.
    after = (B.px <= A.dx if high else B.px < threshold) and B.py <= A.dy
    assert not before and not after
    if high:
        assert B.dx < threshold and A.py < B.py
    else:
        assert B.px > threshold and A.py > B.py


def explicit(n):
    N = (1 << n) - 1
    powers = [1]
    for _ in range(1, N):
        powers.append((2 * n) * powers[-1])
    X, Y = 4 * n * powers[-1], 1 << (N + 1)
    paths = tests = 0
    for decisions in product((False, True), repeat=n - 1):
        a, b = 1, N
        path = []
        for i in range(n):
            assert b - a + 1 == (1 << (n - i)) - 1
            t = (a + b) // 2
            w = 1 << (N - t)
            s = Shape(powers[a - 1], w, n * powers[b - 1], w)
            T = n * powers[t - 1]
            path.append((t, s, T))
            if i + 1 < n:
                if decisions[i]:
                    b = t - 1
                else:
                    a = t + 1
        assert a == b == path[-1][0] and len(set(t for t, _, _ in path)) == n
        for i, j in combinations(range(n), 2):
            ti, A, threshold = path[i]
            tj, B, _ = path[j]
            assert (tj < ti) == decisions[i]
            exclusion(A, B, threshold, decisions[i], X, Y)
            tests += 1
        items = [s for _, s, _ in sorted(path, reverse=True)]
        step = powers[a - 1]
        assert all(s.px <= step and n * step <= s.dx for s in items)
        verify_starts(items, [(r * step, s.dy) for r, s in enumerate(items)], X, Y)
        verify_starts(items, prefix_starts(items), X, Y)
        paths += 1
    assert paths == 1 << (n - 1)
    assert tests == paths * n * (n - 1) // 2
    print(f"explicit n={n} paths={paths} exclusions={tests} offline_packings={2*paths}")


def scale(tree, x, y):
    return {key: (Shape(x*s.px, y*s.py, x*s.dx, y*s.dy), x*t)
            for key, (s, t) in tree.items()}


def branches(tree, h):
    assert len(tree) == (1 << h) - 1
    for decisions in product((False, True), repeat=h - 1):
        yield decisions, [tree[decisions[:i]] for i in range(h)]


def join(tree, h):
    T = min(s.px for s, _ in tree.values()) / 4
    high = scale(tree, T, 1)
    mx = my = F(1)
    for _, path in branches(high, h):
        items = sorted((s for s, _ in path), key=lambda s: s.py)
        for s, (x, y) in zip(items, prefix_starts(items)):
            mx, my = min(mx, s.dx - x), min(my, s.dy - y)
    alpha, beta = mx / 2, my / 2
    low = scale(tree, F(1, 2), beta)
    joined = {(): (Shape(alpha, beta, F(1, 4), beta), T)}
    for bit, child in ((False, low), (True, high)):
        joined.update({(bit,) + key: value for key, value in child.items()})
    return joined


def recursive(height):
    tree = {(): (Shape(*([F(1, 4)] * 4)), F(0))}
    for h in range(1, height + 1):
        if h > 1:
            tree = join(tree, h - 1)
        count = tests = 0
        for decisions, path in branches(tree, h):
            for i, j in combinations(range(h), 2):
                A, T = path[i]
                B, _ = path[j]
                exclusion(A, B, T, decisions[i], 1, 1)
                tests += 1
            items = sorted((s for s, _ in path), key=lambda s: s.py)
            verify_starts(items, prefix_starts(items), 1, 1)
            count += 1
        assert count == 1 << (h - 1)
        assert tests == count * h * (h - 1) // 2
        print(f"recursive h={h} paths={count} exclusions={tests} offline_packings={count}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--grid", type=int, default=6)
    parser.add_argument("--explicit", type=int, default=11)
    parser.add_argument("--recursive", type=int, default=8)
    args = parser.parse_args()
    if not __debug__ or args.grid < 6 or args.grid % 2 or min(args.explicit, args.recursive) < 1:
        parser.error("enable assertions, use an even grid >=6 and positive heights")
    print(f"seed=none (exhaustive); D={args.grid}, explicit=1..{args.explicit}, recursive=1..{args.recursive}")
    grid(args.grid)
    for size in range(1, args.explicit + 1):
        explicit(size)
    recursive(args.recursive)
    print("PASS")
