# Changelog

What changed in each release of `multihypergraph`. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

## 0.2.7 (2026-12-31)

- No changes to the library.

## 0.2.6 (2026-12-31)

### Changed

- `plotting.plot` draws an edge of one vertex, such as `a`, as a tinted loop with the vertex on
  its circumference. It was a ring around the vertex.

### Fixed

- With `repeats=Repeats.LABELED`, a repeated edge such as `a,a` whose vertex is in no other
  edge is drawn as a loop with its label. It was drawn as a label alone.

## 0.2.5 (2026-12-28)

### Added

- `canonical.canonical_form` gives the same graph for all graphs that are isomorphic, so many
  graphs can be grouped by class without comparing them in pairs. `canonical.canonical_labeling`
  gives the renaming of the vertices.

### Changed

- `isomorphism` no longer tries every map between the vertices, and is much faster. Where there
  are several isomorphisms, it may return a different one than before.

## 0.2.4 (2026-12-27)

### Fixed

- A plot that is included in a web page no longer fails accessibility checks. The list of edges
  used an attribute that ARIA does not allow on its element.

## 0.2.3 (2026-12-27)

### Added

- Every picture from `plotting.plot` lists the edges of the graph under it, in exponent
  notation: `ab,ab,bc` is listed as (ab)², bc.

## 0.2.2 (2026-12-27)

### Added

- `plotting.plot` draws a graph as an SVG picture, which a notebook shows by itself and which
  can be saved to a file. With `repeats=Repeats.LABELED`, a repeated edge is drawn once, with a
  label such as `×4`.

## 0.2.1 (2026-12-27)

- No changes to the library.

## 0.2.0 (2026-12-26)

### Added

- Vertices can be integers. Give the edges as lists, such as `graph([[1, 2], [2, 12]])`.
- `subgraphs` lists every way to find one graph in another.

### Changed

- A graph is now a counter of its edges, and no longer a string. `str(g)` gives its text,
  such as `"ab,bc"`. Two graphs with the same edges are now equal, in any order.
- Functions that take a graph don't accept a bare string. Use `graph("ab")`.
- `edge` also accepts a list of vertices, and `graph` a list of edges.
- `Vertex`, `Edge`, `Graph` and the types of maps between graphs are generic in the type of the
  vertices, such as `Graph[int]`.

## 0.1.3 (2026-12-26)

### Changed

- `is_vertexmap`, `is_injective` and `is_morphism` return the first reason why the check fails,
  instead of `False`. The reason is one of `MissingVertex`, `UnknownVertex`, `UnknownImage`,
  `SharedImage` and `UnmatchedEdge`, and counts as false. So `if is_morphism(...)` works as
  before, but a comparison such as `is_morphism(...) is False` does not.

## 0.1.2 (2026-12-26)

- No changes to the library.

## 0.1.1 (2026-12-26)

- No changes to the library.

## 0.1.0 (2026-12-25)

### Added

- A documentation site, with a user guide and an API reference.
- A `py.typed` marker, so type checkers use the package's annotations.

### Changed

- Python 3.11 or newer is required.
- `generate_vertexmaps` takes `injective` as a keyword-only argument.
- `generate_vertexmaps` with `injective=False` returns each map once. Before, it repeated some.
- `__version__` is read from the installed package.

### Fixed

- `is_morphism` compares edges with their repeated vertices. Before, it rejected every map of
  a graph with a loop, such as `aa`, unless the other graph had the edge `a`.
- `subgraph` and `isomorphism` no longer return an empty morphism when there is a match. This
  happened for graphs with loops, and for some graphs that share vertex names.
- Equal counters have equal hashes, also when their keys are counters or have a count of zero.
- An empty `frozencounter` can be hashed.

## 0.0.1 (2019-02-07)

- First release.
