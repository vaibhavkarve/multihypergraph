"""Benchmarks of `multihypergraph.plotting`."""

from __future__ import annotations

import pytest
from instances import random_graph
from pytest_benchmark.fixture import BenchmarkFixture

from multihypergraph.plotting import plot

# Every order of up to 8 vertices around the circle is tried, so 8 is the slowest small size.
SIZES: list[int] = [3, 8, 50]


@pytest.mark.benchmark(group="plot")
@pytest.mark.parametrize("n", SIZES)
def test_plot(benchmark: BenchmarkFixture, n: int) -> None:
    benchmark(plot, random_graph(n))
