"""Benchmarks of `multihypergraph.objects` and `multihypergraph.hashable_counter`."""

import pytest
from instances import random_graph
from pytest_benchmark.fixture import BenchmarkFixture

from multihypergraph.objects import EdgeCounter, edges, graph, vertices

SIZES: list[int] = [5, 50]


@pytest.mark.benchmark(group="graph")
@pytest.mark.parametrize("n", SIZES)
def test_graph(benchmark: BenchmarkFixture, n: int) -> None:
    benchmark(graph, random_graph(n))


@pytest.mark.benchmark(group="edges")
@pytest.mark.parametrize("n", SIZES)
def test_edges(benchmark: BenchmarkFixture, n: int) -> None:
    assert benchmark(edges, random_graph(n)).total() == 3 * n


@pytest.mark.benchmark(group="vertices")
@pytest.mark.parametrize("n", SIZES)
def test_vertices(benchmark: BenchmarkFixture, n: int) -> None:
    assert len(benchmark(vertices, random_graph(n))) == n


@pytest.mark.benchmark(group="hash")
@pytest.mark.parametrize("n", SIZES)
def test_hash(benchmark: BenchmarkFixture, n: int) -> None:
    counter: EdgeCounter = edges(random_graph(n))
    benchmark(hash, counter)
