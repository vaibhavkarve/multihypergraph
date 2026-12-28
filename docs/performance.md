# Performance

This page is for people who are changing multihypergraph.

The `benchmarks/` folder holds [pytest-benchmark](https://pytest-benchmark.readthedocs.io/)
benchmarks. They exist to answer one question: **did this change make anything faster or
slower?** Nothing is stored between runs, so there is no history of results. Instead, each
comparison times two versions on the same machine: the *base* (the version you compare against)
and your change.

## Running the benchmarks

```shell
just bench                                # time everything once (about 20 seconds)
just bench "-k isomorphism"               # only the benchmarks whose names match
just bench-compare                        # compare the working tree against origin/master
just bench-compare 0.1.0 --threshold 0.5  # against another ref, flag changes over 50%
```

`just bench-compare` works in four steps:

1. It checks out the base ref in a temporary git worktree.
2. It runs the working tree's benchmarks against the base's library code.
3. It runs the same benchmarks against the working tree's library code.
4. It prints a Markdown table that compares the two.

Uncommitted changes are included on the working-tree side. Both sides run the same benchmark
files, so if a benchmark uses a function that the base lacks, it is reported as *new*.

Each benchmark is compared by its fastest round, because that number is the least affected by
other programs on the machine. A change counts as *slower* or *faster* only when it is more
than the threshold (default 20%). Anything smaller is treated as noise.

The iteration order of a set depends on Python's string hashing, and the searches take very
different times for different orders. So both recipes set `PYTHONHASHSEED=0`, which makes
repeated runs agree to within a few percent. If you run `pytest benchmarks` by hand, set it
too.

## In CI

The *Benchmarks* workflow runs `just bench-compare` on every pull request that touches the
library, the benchmarks or the dependencies. It writes the table to the job summary and adds a
warning for each regression. Shared GitHub runners are noisy, so the job never fails a pull
request. If you see a warning, run the comparison again on your own machine.

## What is measured

| File | Benchmarks |
| --- | --- |
| `test_bench_objects.py` ([`objects`](objects.md)) | `graph`, `edges` and `vertices` on random graphs with 5 and 50 vertices, and the hash of their edges |
| `test_bench_morphisms.py` ([`morphisms`](morphisms.md)) | `is_morphism` and `translate_graph` on the same graphs, and `generate_vertexmaps`, `subgraph` and `isomorphism` on graphs with 4 and 6 vertices |
| `test_bench_canonical.py` ([`canonical`](canonical.md)) | `canonical_form` on random and highly symmetric graphs, and `isomorphism` on larger pairs, with and without a match |

The subgraph searches try up to every map between the vertices, so their graphs are small. `subgraph` is
timed with a match and without one. Without a match, it has to try every map.

The functions in `benchmarks/instances.py` make the graphs. The random ones have a fixed seed,
so every run times the same graphs.

## Adding a benchmark

Add a `test_*` function to a file in `benchmarks/`. The function takes the `benchmark` fixture,
and it should build its input outside the timed call:

```python
import pytest
from pytest_benchmark.fixture import BenchmarkFixture

from multihypergraph.objects import Graph, edges, graph


@pytest.mark.benchmark(group="edges")
@pytest.mark.parametrize("n", [10, 50])
def test_edges(benchmark: BenchmarkFixture, n: int) -> None:
    g: Graph = graph(",".join(["ab"] * n))
    benchmark(edges, g)
```

`just test` also calls every benchmark once, without timing it, so a broken benchmark fails CI.

A comparison runs the whole suite twice. To keep comparisons quick, keep the suite under about
a minute.
