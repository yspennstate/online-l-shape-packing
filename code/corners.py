#!/usr/bin/env python3
"""Opposite-corner tests for LGRAPH023. Run inside the results directory.
python3 -B corners.py --grid 6 --paths 9
"""
import argparse
from itertools import combinations_with_replacement, product
from verify import Shape, rectangles, disjoint
from fixed import materialize


def at_corner(s, upper, X, Y):
    return rectangles(s, s.dx if upper else 0, s.dy if upper else 0, X, Y)


def tests(A, B, X, Y):
    return tuple(disjoint(at_corner(A, i, X, Y), at_corner(B, 1-i, X, Y))
                 for i in (0, 1))


def ordered(A, B):
    return A.px <= B.dx and A.py <= B.dy


def grid(D):
    sizes = [(w, D-l) for l in range(1, D+1) for w in range(1, l+1)]
    shapes = [Shape(a, b, c, d) for (a, c), (b, d) in product(sizes, repeat=2)]
    placements = [[(x, y, rectangles(s, x, y, D, D))
                   for x in range(s.dx+1) for y in range(s.dy+1)] for s in shapes]
    counts = [0]*3
    pairs = legal = ordered_pairs = border = 0
    for i, j in combinations_with_replacement(range(len(shapes)), 2):
        A, B = shapes[i], shapes[j]
        separate = A.dx+B.dx >= D or A.dy+B.dy >= D
        corners = tests(A, B, D, D)
        assert corners == (separate or ordered(A, B), separate or ordered(B, A))
        counts[sum(corners)] += 1
        feasible = False
        for x, y, RA in placements[i]:
            for u, v, RB in placements[j]:
                pairs += 1
                success = disjoint(RA, RB)
                if not separate:
                    increasing = x+A.px <= u and y+A.py <= v
                    decreasing = u+B.px <= x and v+B.py <= y
                    assert success == (increasing or decreasing)
                    ordered_pairs += 1
                if success:
                    feasible = True
                    legal += 1
                    if A.dx+B.dx == D or A.dy+B.dy == D:
                        border += 1
        assert feasible == any(corners)
    print(f"grid D={D} shapes={len(shapes)} shape_pairs={sum(counts)} "
          f"corner_orders_0_1_2={counts}")
    print(f"placement_pairs={pairs} both_span_sums_gt_1={ordered_pairs} "
          f"legal={legal} legal_with_a_span_sum_1={border}")


def paths(n):
    forbidden_words = set()
    edges = 0
    for path in product(range(2), repeat=n-1):
        sequence, X, Y = materialize(n, path)
        word = []
        for ((A, _), (B, _)), half in zip(zip(sequence, sequence[1:]), path):
            choices = tests(A, B, X, Y)
            assert sum(choices) == 1
            # Bit 0 places the current item at the origin. This fails
            # exactly when the next midpoint is larger (upper half).
            word.append(choices.index(False))
            assert word[-1] == 1-half
            edges += 1
        forbidden_words.add(tuple(word))
    assert len(forbidden_words) == 2**(n-1)
    print(f"n={n} paths={2**(n-1)} adjacent_pairs={edges} "
          f"distinct_failing_words={len(forbidden_words)}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--grid', type=int, default=6, choices=range(1, 8))
    parser.add_argument('--paths', type=int, default=9, choices=range(1, 12))
    args = parser.parse_args()
    if not __debug__:
        parser.error('enable assertions')
    print(f"seed=none (exhaustive) grid={args.grid} paths=1..{args.paths}")
    grid(args.grid)
    for size in range(1, args.paths+1):
        paths(size)
    print("PASS")
