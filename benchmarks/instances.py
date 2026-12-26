"""Graphs for the benchmarks, of any size up to 52 vertices."""

import itertools as it
import random
import string

from multihypergraph.objects import Graph, graph, vertices

NAMES: str = string.ascii_letters


def path(n: int) -> Graph[str]:
    """Return the path on ``n`` vertices, such as ``ab,bc,cd``."""
    return graph(it.pairwise(NAMES[:n]))


def cycle(n: int) -> Graph[str]:
    """Return the cycle on ``n`` vertices, such as ``ab,ad,bc,cd``."""
    return graph(it.pairwise(NAMES[:n] + NAMES[0]))


def random_graph(n: int, seed: int = 0) -> Graph[str]:
    """Return a graph with ``n`` vertices and ``3 * n`` edges of one to three vertices.

    The same arguments always give the same graph. Loops, multi-edges and hyper-edges
    all occur. The first ``n`` edges use every vertex.
    """
    rng: random.Random = random.Random(seed)
    names: str = NAMES[:n]
    first: list[str] = [name + rng.choice(names) for name in names]
    rest: list[str] = ["".join(rng.choices(names, k=rng.randint(1, 3))) for _ in range(2 * n)]
    return graph(",".join(first + rest))


def renamed(g: Graph[str], seed: int = 0) -> Graph[str]:
    """Return the same graph with its vertices renamed at random."""
    rng: random.Random = random.Random(seed)
    names: list[str] = sorted(vertices(g))
    table: dict[str, str] = dict(zip(names, rng.sample(names, len(names)), strict=True))
    return graph([table[v] for v in e.elements()] for e in g.elements())
