"""Benchmarks of `multihypergraph.morphisms`. The searches try up to n! maps."""

from __future__ import annotations

import itertools as it
import math

import pytest
from instances import cycle, path, random_graph, renamed
from pytest_benchmark.fixture import BenchmarkFixture

from multihypergraph.morphisms import (
    generate_vertexmaps,
    is_morphism,
    isomorphism,
    subgraph,
    translate_graph,
)
from multihypergraph.objects import Graph, graph, vertices

SIZES: list[int] = [4, 6]


def count_vertexmaps(g: Graph[str], h: Graph[str]) -> int:
    return sum(1 for _ in generate_vertexmaps(g, h))


@pytest.mark.benchmark(group="generate_vertexmaps")
@pytest.mark.parametrize("n", SIZES)
def test_generate_vertexmaps(benchmark: BenchmarkFixture, n: int) -> None:
    assert benchmark(count_vertexmaps, path(n), cycle(n)) == math.factorial(n)


@pytest.mark.benchmark(group="is_morphism")
@pytest.mark.parametrize("n", [5, 50])
def test_is_morphism(benchmark: BenchmarkFixture, n: int) -> None:
    g: Graph[str] = random_graph(n)
    identity: dict[str, str] = {vertex: vertex for vertex in vertices(g)}
    assert benchmark(is_morphism, identity, g)


@pytest.mark.benchmark(group="translate_graph")
@pytest.mark.parametrize("n", [5, 50])
def test_translate_graph(benchmark: BenchmarkFixture, n: int) -> None:
    g: Graph[str] = random_graph(n)
    benchmark(translate_graph, g, {vertex: vertex for vertex in vertices(g)})


@pytest.mark.benchmark(group="subgraph")
@pytest.mark.parametrize("n", SIZES)
def test_subgraph_found(benchmark: BenchmarkFixture, n: int) -> None:
    assert benchmark(subgraph, path(n), cycle(n))


@pytest.mark.benchmark(group="subgraph")
@pytest.mark.parametrize("n", SIZES)
def test_subgraph_missing(benchmark: BenchmarkFixture, n: int) -> None:
    # A cycle of odd length is not in a complete bipartite graph, so every map is tried.
    odd: Graph[str] = cycle(n - 1)
    left: list[str] = sorted(vertices(path(n)))[::2]
    right: list[str] = sorted(vertices(path(n)))[1::2]
    bipartite: Graph[str] = graph(",".join(a + b for a, b in it.product(left, right)))
    assert not benchmark(subgraph, odd, bipartite)


@pytest.mark.benchmark(group="isomorphism")
@pytest.mark.parametrize("n", SIZES)
def test_isomorphism(benchmark: BenchmarkFixture, n: int) -> None:
    g: Graph[str] = random_graph(n)
    assert benchmark(isomorphism, g, renamed(g))
