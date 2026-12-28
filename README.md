<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://github.com/vaibhavkarve/multihypergraph/raw/master/docs/assets/brand/banner-dark.svg">
    <img src="https://github.com/vaibhavkarve/multihypergraph/raw/master/docs/assets/brand/banner-light.svg" width="720" alt="multihypergraph: Graphs with multi-edges, hyper-edges and loops">
  </picture>
</h1>

<!-- --8<-- [start:docs] -->
<p>
  <a href="https://pypi.org/project/multihypergraph/"><img src="https://img.shields.io/pypi/v/multihypergraph?color=2a9d8f" alt="PyPI version"></a>
  <a href="https://pypi.org/project/multihypergraph/"><img src="https://img.shields.io/pypi/pyversions/multihypergraph" alt="Supported Python versions"></a>
  <a href="https://github.com/vaibhavkarve/multihypergraph/actions/workflows/ci.yml"><img src="https://github.com/vaibhavkarve/multihypergraph/actions/workflows/ci.yml/badge.svg?branch=master" alt="CI status"></a>
  <a href="https://github.com/vaibhavkarve/multihypergraph/actions/workflows/ci.yml"><img src="https://img.shields.io/badge/coverage-100%25-2a9d8f" alt="Test coverage: 100%"></a>
  <a href="https://vaibhavkarve.github.io/multihypergraph/"><img src="https://img.shields.io/badge/docs-mkdocs-3a7bd5" alt="Documentation"></a>
  <a href="https://github.com/vaibhavkarve/multihypergraph/blob/master/LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-6c5ce7" alt="License: GPL-3.0-or-later"></a>
  <br>
  <a href="https://peps.python.org/pep-0561/"><img src="https://img.shields.io/badge/types-typed-2a9d8f" alt="Typed (PEP 561)"></a>
  <a href="https://github.com/astral-sh/ty"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ty/main/assets/badge/v0.json" alt="Checked with ty"></a>
  <a href="https://github.com/astral-sh/ruff"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json" alt="Linted with Ruff"></a>
  <a href="https://github.com/astral-sh/uv"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json" alt="Managed with uv"></a>
  <a href="https://0rwx.com/"><img src="https://github.com/vaibhavkarve/multihypergraph/raw/master/docs/assets/ai-w.png" width="20" height="20" alt="AI:W, AI collaboration"></a>
</p>

<div align="center">
<table>
  <tr>
    <td align="center" width="96">
      <a href="https://0rwx.com/"><img src="https://github.com/vaibhavkarve/multihypergraph/raw/master/docs/assets/ai-w.png" width="80" height="80" alt="AI:W, AI collaboration"></a>
    </td>
    <td>
      <b>Written by a human, now maintained with AI.</b><br>
      The original library was written by hand. Every new feature and idea is still chosen and shaped by a person.<br>
      AI now writes most new code, and a person reviews every line before it is merged.
    </td>
  </tr>
</table>
</div>

`multihypergraph` is a Python package for graphs that allow multi-edges, hyper-edges, loops,
and every combination of these. Think of it as a happy marriage between the
[hypergraph](https://en.wikipedia.org/wiki/Hypergraph) and the
[multigraph](https://en.wikipedia.org/wiki/Multigraph).

A vertex is an integer or a single character. With characters, you can write a graph as a
string, with commas between the edges. With integers, give the edges as lists, such as
`graph([[1, 2], [2, 12]])`.

| Graph | What it is |
| --- | --- |
| `ab,bc,ca` | A triangle with the vertices `a`, `b` and `c` |
| `ab,ab` | A multi-edge: the same edge twice |
| `abc` | A hyper-edge: one edge with three vertices |
| `aa` | A loop |
| `aab` | A collapsed edge: a vertex occurs more than once in it |
| `a` | A vertex on its own |

The logo is the graph `abc,ab,ab,ac,cc`.

## Installation and usage

The package needs Python 3.11 or newer, and has no other dependencies.

```shell
python3 -m pip install multihypergraph
```

```python
from multihypergraph.morphisms import isomorphism, subgraph
from multihypergraph.objects import Graph, graph, vertices

triangle: Graph[str] = graph("ab,bc,ca")
print(sorted(vertices(triangle)))  # prints: ['a', 'b', 'c']

# A loop at a, and a path from a to c, fit into the second graph in one way.
print(subgraph(graph("aa,ab,bc"), graph("xx,xy,yz,zw")))  # a to x, b to y, and c to z

# The result is empty, and counts as false, if there is no match.
if not isomorphism(triangle, graph("xyz")):
    print("A triangle of edges is not the same as one hyper-edge.")
```

The [user guide](https://vaibhavkarve.github.io/multihypergraph/user-guide/) explains each part
with pictures.

## Overview of modules

| Module | Contents |
| --- | --- |
| [`objects.py`](https://vaibhavkarve.github.io/multihypergraph/objects/) | Vertices, edges and graphs |
| [`morphisms.py`](https://vaibhavkarve.github.io/multihypergraph/morphisms/) | Maps between graphs, and searches for subgraphs and isomorphisms |
| [`canonical.py`](https://vaibhavkarve.github.io/multihypergraph/canonical/) | Canonical forms: one graph for each isomorphism class |
| [`hashable_counter.py`](https://vaibhavkarve.github.io/multihypergraph/hashable_counter/) | A counter that can be hashed, which stores graphs and their edges |
| [`plotting.py`](https://vaibhavkarve.github.io/multihypergraph/plotting/) | Pictures of graphs, as SVG |

The split between objects and morphisms follows the category of these graphs.

## Principles

- Write small functions, and do not change values after they are made.
- Give every variable, parameter and return value a type, checked by
  [ty](https://docs.astral.sh/ty/). This makes the code easier to reason about.
- Prefer clear mathematics to fast algorithms. The subgraph search tries every map, so it
  suits graphs with a few vertices.
- Test each function with [pytest](https://docs.pytest.org/), and with
  [Hypothesis](https://hypothesis.readthedocs.io) properties wherever possible.

## Contributing

Bug reports and feature requests are welcome as
[issues](https://github.com/vaibhavkarve/multihypergraph/issues/new/choose). See
[CONTRIBUTING.md](https://github.com/vaibhavkarve/multihypergraph/blob/master/CONTRIBUTING.md)
for details. The [changelog](https://vaibhavkarve.github.io/multihypergraph/changelog/) lists
what changed in each release.
<!-- --8<-- [end:docs] -->
