"""Pytest configuration for the benchmarks."""

import os

import multihypergraph


def pytest_report_header() -> list[str]:
    """Show which copy of the library is timed, and the hash seed.

    Set orders depend on string hashing, and the searches take very different times
    for different set orders. Runs are comparable only with the same seed,
    so `just bench` and `just bench-compare` set ``PYTHONHASHSEED=0``.
    """
    return [
        f"benchmarking multihypergraph from {multihypergraph.__path__[0]}",
        f"PYTHONHASHSEED={os.environ.get('PYTHONHASHSEED', 'random')}",
    ]
