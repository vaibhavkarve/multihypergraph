"""Benchmarks of `multihypergraph.canonical`, and of `isomorphism` on harder inputs.

These are apart from the other morphism benchmarks, so that `just bench-compare` against a
version without canonical forms reports them as new, and doesn't run its slow search on them.
"""

from __future__ import annotations

import itertools as it

import pytest
from instances import random_graph, renamed
from pytest_benchmark.fixture import BenchmarkFixture

from multihypergraph.canonical import canonical_form
from multihypergraph.morphisms import isomorphism
from multihypergraph.objects import Graph, graph


def cycles(length: int, count: int) -> list[list[int]]:
    """Return the edges of ``count`` separate cycles of ``length`` vertices."""
    return [
        [j * length + i, j * length + (i + 1) % length]
        for j in range(count)
        for i in range(length)
    ]


SYMMETRIC: dict[str, Graph[int]] = {
    "cycle-50": graph(cycles(50, 1)),
    "cycles-10x5": graph(cycles(5, 10)),
    "matching-60": graph(cycles(2, 30)),
    "complete-50": graph(it.combinations(range(50), 2)),
    "cube-64": graph([v, v ^ 1 << b] for v in range(64) for b in range(6) if not v & 1 << b),
}


@pytest.mark.benchmark(group="canonical_form")
@pytest.mark.parametrize("n", [6, 50])
def test_canonical_form_random(benchmark: BenchmarkFixture, n: int) -> None:
    benchmark(canonical_form, random_graph(n))


@pytest.mark.benchmark(group="canonical_form")
@pytest.mark.parametrize("name", SYMMETRIC)
def test_canonical_form_symmetric(benchmark: BenchmarkFixture, name: str) -> None:
    benchmark(canonical_form, SYMMETRIC[name])


@pytest.mark.benchmark(group="isomorphism")
@pytest.mark.parametrize("n", [20, 50])
def test_isomorphism_large(benchmark: BenchmarkFixture, n: int) -> None:
    g: Graph[str] = random_graph(n)
    assert benchmark(isomorphism, g, renamed(g))


@pytest.mark.benchmark(group="isomorphism")
@pytest.mark.parametrize("n", [8, 50])
def test_isomorphism_missing(benchmark: BenchmarkFixture, n: int) -> None:
    # A cycle and two cycles of half the length have the same degrees, so only a search
    # can tell them apart.
    assert not benchmark(isomorphism, graph(cycles(n, 1)), graph(cycles(n // 2, 2)))
