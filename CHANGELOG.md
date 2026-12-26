# Changelog

What changed in each release of `multihypergraph`. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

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
