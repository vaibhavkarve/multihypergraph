"""Canonical forms and isomorphisms, compared with a brute-force reference."""

import itertools as it
import random
from collections import Counter

import pytest
from hypothesis import given
from hypothesis import strategies as st

from multihypergraph.canonical import canonical_form, canonical_labeling
from multihypergraph.morphisms import isomorphism
from multihypergraph.objects import Edge, Graph, graph, vertices
from tests.conftest import graphs

# Up to five vertices, with loops, multi-edges and hyper-edges, so that every map can be tried.
few_vertices: st.SearchStrategy[Graph[str]] = graphs(
    st.sampled_from("abcde"), max_edge_size=3, max_edges=7
)


def renamed(g: Graph[int], names: dict[int, int]) -> Graph[int]:
    return graph([names[v] for v in e.elements()] for e in g.elements())


def shuffled(g: Graph[int], seed: int) -> Graph[int]:
    """The same graph with its vertices renamed at random."""
    old: list[int] = sorted(vertices(g))
    new: list[int] = random.Random(seed).sample(range(2 * len(old)), len(old))
    return renamed(g, dict(zip(old, new, strict=True)))


def isomorphic_by_brute_force(g: Graph[str], h: Graph[str]) -> bool:
    names: list[str] = sorted(vertices(g))
    if len(names) != len(vertices(h)):
        return False
    return any(
        graph(
            [dict(zip(names, image, strict=True))[v] for v in e.elements()]
            for e in g.elements()
        )
        == h
        for image in it.permutations(vertices(h))
    )


def assert_agrees_with_brute_force(g: Graph[str], h: Graph[str]) -> None:
    expected: bool = isomorphic_by_brute_force(g, h)
    assert (canonical_form(g) == canonical_form(h)) == expected
    m: dict[str, str] = isomorphism(g, h)
    assert bool(m) == expected
    if m:
        assert graph([m[v] for v in e.elements()] for e in g.elements()) == h


@given(few_vertices, few_vertices)
def test_random_pairs_agree_with_brute_force(g: Graph[str], h: Graph[str]) -> None:
    assert_agrees_with_brute_force(g, h)


@given(few_vertices, st.data())
def test_pairs_with_the_same_degrees_agree_with_brute_force(
    g: Graph[str], data: st.DataObject
) -> None:
    # Trade one vertex between two edges. Every vertex keeps its degree, and every edge its
    # number of vertices, so only the way that they fit together can tell the graphs apart.
    edges: list[list[str]] = [sorted(e.elements()) for e in g.elements()]
    one: list[str] = data.draw(st.sampled_from(edges))
    other: list[str] = data.draw(st.sampled_from(edges))
    i: int = data.draw(st.integers(0, len(one) - 1))
    j: int = data.draw(st.integers(0, len(other) - 1))
    one[i], other[j] = other[j], one[i]
    assert_agrees_with_brute_force(g, graph(edges))


@given(few_vertices, st.permutations(range(5)))
def test_renaming_keeps_the_canonical_form(g: Graph[str], new: list[int]) -> None:
    names: dict[str, int] = dict(zip("abcde", new, strict=True))
    h: Graph[int] = graph([names[v] for v in e.elements()] for e in g.elements())
    assert canonical_form(g) == canonical_form(h)


@given(few_vertices)
def test_labeling_gives_the_canonical_form(g: Graph[str]) -> None:
    labels: dict[str, int] = canonical_labeling(g)
    assert sorted(labels.values()) == list(range(len(vertices(g))))
    assert graph([labels[v] for v in e.elements()] for e in g.elements()) == canonical_form(g)
    assert canonical_form(canonical_form(g)) == canonical_form(g)


def cycle(n: int, start: int = 0) -> list[list[int]]:
    return [[start + i, start + (i + 1) % n] for i in range(n)]


def on_torus(steps: list[tuple[int, int]]) -> Graph[int]:
    """The graph on a 4 by 4 torus that joins vertices which differ by one of the steps."""
    return graph(
        {
            (4 * a + b, 4 * ((a + x) % 4) + (b + y) % 4)
            for a, b in it.product(range(4), repeat=2)
            for x, y in steps
            for x, y in [(x, y), (-x, -y)]
            if 4 * a + b < 4 * ((a + x) % 4) + (b + y) % 4
        }
    )


# Both have 16 vertices of degree 6, and every two vertices of each have two neighbors in
# common, so looking at neighbors never tells their vertices apart.
ROOK: Graph[int] = on_torus([(0, 1), (0, 2), (1, 0), (2, 0)])
SHRIKHANDE: Graph[int] = on_torus([(0, 1), (1, 0), (1, 1)])

SYMMETRIC: dict[str, Graph[int]] = {
    "cycle": graph(cycle(12)),
    "cycles": graph(cycle(5) + cycle(5, 5) + cycle(5, 10)),
    "mixed cycles": graph(cycle(5) + cycle(7, 5) + cycle(5, 12) + cycle(7, 17)),
    "complete": graph(it.combinations(range(30), 2)),
    "complete bipartite": graph(it.product(range(10), range(10, 20))),
    "star": graph([0, i] for i in range(1, 100)),
    "isolated vertices": graph([i] for i in range(1500)),
    "matching": graph([2 * i, 2 * i + 1] for i in range(10)),
    "petersen": graph(
        cycle(5)
        + [[i, i + 5] for i in range(5)]
        + [[5 + i, 5 + (i + 2) % 5] for i in range(5)]
    ),
    "cube": graph([v, v ^ bit] for v in range(16) for bit in (1, 2, 4, 8) if not v & bit),
    "fano plane": graph([i, (i + 1) % 7, (i + 3) % 7] for i in range(7)),
    "rook": ROOK,
    "shrikhande": SHRIKHANDE,
}


@pytest.mark.parametrize("name", SYMMETRIC)
def test_symmetric_graphs_have_one_canonical_form(name: str) -> None:
    g: Graph[int] = SYMMETRIC[name]
    forms: set[Graph[int]] = {canonical_form(shuffled(g, seed)) for seed in range(8)}
    assert forms == {canonical_form(g)}
    assert isomorphism(g, shuffled(g, 0))


@pytest.mark.parametrize(
    ("g", "h"),
    [
        (ROOK, SHRIKHANDE),
        (graph(cycle(6)), graph(cycle(3) + cycle(3, 3))),
        (graph(cycle(40)), graph(cycle(20) + cycle(20, 20))),
    ],
)
def test_same_degrees_but_not_isomorphic(g: Graph[int], h: Graph[int]) -> None:
    degrees: list[Counter[int]] = [
        Counter(it.chain.from_iterable(map(Edge.elements, x.elements()))) for x in (g, h)
    ]
    assert sorted(degrees[0].values()) == sorted(degrees[1].values())
    assert canonical_form(g) != canonical_form(h)
    assert isomorphism(g, h) == {}


def test_every_graph_of_a_small_family_is_grouped_by_class() -> None:
    # Graphs of three edges fall into the same classes as with brute force.
    edges: list[str] = ["".join(c) for c in it.combinations("abcd", 2)] + ["aa", "abc", "a"]
    family: list[Graph[str]] = [
        graph(",".join(c)) for c in it.combinations_with_replacement(edges, 3)
    ]
    classes: dict[Graph[int], Graph[str]] = {}
    for g in family:
        assert isomorphic_by_brute_force(g, classes.setdefault(canonical_form(g), g))
    assert not any(it.starmap(isomorphic_by_brute_force, it.combinations(classes.values(), 2)))
