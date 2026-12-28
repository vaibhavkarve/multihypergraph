"""Canonical forms: one graph for each isomorphism class.

Two graphs are isomorphic if renaming the vertices of one gives the other, with every edge
the same number of times. `canonical_form` renames the vertices to ``0``, ``1``, ``2`` and so
on, so that isomorphic graphs give equal results.

The search gives each vertex a color, and vertices that an isomorphism could swap get the same
color. It splits the colors by looking at the edges of each vertex, for as long as that tells
more vertices apart. If some vertices still share a color, it tries each of them as the first
one, and keeps the result that sorts first. Symmetries that it finds on the way save it from
trying vertices that would give the same results. This is the method of McKay's nauty.
"""

import itertools as it
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TypeAlias, TypeVar

from .objects import Graph, V, graph, vertices

_Members: TypeAlias = tuple[tuple[int, int], ...]
"""The vertices of an edge, each with the number of times that it occurs in the edge."""

_Certificate: TypeAlias = tuple[tuple[_Members, int], ...]
"""The edges of a relabeled graph, each with its multiplicity, in sorted order."""


_Key = TypeVar("_Key", tuple[int, object], tuple[int, bool])


@dataclass(frozen=True)
class _Indexed:
    """A graph with the vertices ``0`` to ``size - 1``.

    Attributes:
       size: the number of vertices.
       edges: each edge, with the number of times that the graph has it.
       incidence: for each vertex, the indices of its edges, each with the number of times
          that the vertex occurs in the edge.
    """

    size: int
    edges: dict[_Members, int]
    incidence: list[list[tuple[int, int]]]


@dataclass(frozen=True)
class _Leaf:
    """A way to number the vertices, which the search has reached.

    Attributes:
       certificate: the graph with these numbers.
       labels: the new number of each vertex.
       path: the vertices that the search chose on the way.
    """

    certificate: _Certificate
    labels: list[int]
    path: tuple[int, ...]


@dataclass
class _Node:
    """A point of the search where several vertices share a color.

    Attributes:
       colors: the color of each vertex.
       cell: the vertices of one shared color, each of which is tried in turn.
       tried: the vertices of the cell that are done.
    """

    colors: list[int]
    cell: list[int]
    tried: list[int] = field(default_factory=list)


def _index(g: Graph[V]) -> tuple[list[V], _Indexed]:
    """Number the vertices of a graph, in sorted order."""
    names: list[V] = sorted(vertices(g))
    number: dict[V, int] = {name: i for i, name in enumerate(names)}
    edges: dict[_Members, int] = {
        tuple(sorted((number[v], count) for v, count in e.items())): multiplicity
        for e, multiplicity in g.items()
    }
    incidence: list[list[tuple[int, int]]] = [[] for _ in names]
    for i, members in enumerate(edges):
        for v, count in members:
            incidence[v].append((i, count))
    return names, _Indexed(len(names), edges, incidence)


def _ranks(keys: Sequence[_Key]) -> list[int]:
    """Replace each key by its place among the distinct keys, in sorted order."""
    place: dict[_Key, int] = {key: i for i, key in enumerate(sorted(set(keys)))}
    return [place[key] for key in keys]


def _refine(g: _Indexed, colors: list[int]) -> list[int]:
    """Split colors by the edges of each vertex, until no more vertices can be told apart.

    A new color sorts by the old color first, so vertices never change their order.
    """
    count: int = max(colors) + 1
    while count < g.size:
        edge_colors: list[int] = _ranks(
            [
                (multiplicity, tuple(sorted((colors[v], n) for v, n in members)))
                for members, multiplicity in g.edges.items()
            ]
        )
        new: list[int] = _ranks(
            [
                (color, tuple(sorted((edge_colors[i], n) for i, n in incident)))
                for color, incident in zip(colors, g.incidence, strict=True)
            ]
        )
        new_count: int = max(new) + 1
        if new_count == count:
            break
        colors, count = new, new_count
    return colors


def _swappable(g: _Indexed, u: int, v: int) -> bool:
    """Check if swapping two vertices, and leaving the rest, gives the same graph."""
    swap: dict[int, int] = {u: v, v: u}
    members: list[_Members] = list(g.edges)
    return all(
        g.edges.get(tuple(sorted((swap.get(w, w), n) for w, n in members[i])))
        == g.edges[members[i]]
        for i, _ in it.chain(g.incidence[u], g.incidence[v])
    )


def _split_twins(g: _Indexed, colors: list[int]) -> list[int]:
    """Give different colors to vertices that can be swapped without changing the graph.

    Such twins can be numbered in any order, so there is nothing to search. Without this, a
    graph with many of them, such as a star, would take much longer.
    """
    classes: list[list[int]] = []
    of_color: dict[int, list[list[int]]] = {}
    for v, color in enumerate(colors):
        same: list[list[int]] = of_color.setdefault(color, [])
        twins: list[int] | None = next((c for c in same if _swappable(g, c[0], v)), None)
        if twins is None:
            twins = []
            same.append(twins)
            classes.append(twins)
        twins.append(v)
    position: dict[int, int] = {v: i for twins in classes for i, v in enumerate(twins)}
    return _ranks([(color, position[v]) for v, color in enumerate(colors)])


def _node(colors: list[int]) -> _Node:
    """Start a node, on the smallest shared color with the fewest vertices."""
    cells: list[list[int]] = [[] for _ in range(max(colors) + 1)]
    for v, color in enumerate(colors):
        cells[color].append(v)
    return _Node(colors, min((c for c in cells if len(c) > 1), key=len))


def _next_vertex(node: _Node, automorphisms: list[list[int]], path: list[int]) -> int | None:
    """Return the next vertex to try, or ``None`` if the rest would add nothing.

    A vertex adds nothing if an automorphism that keeps the earlier choices sends a vertex
    that was tried to it.
    """
    keeping: list[list[int]] = [a for a in automorphisms if all(a[v] == v for v in path)]
    seen: set[int] = set(node.tried)
    frontier: list[int] = list(seen)
    while frontier:
        v: int = frontier.pop()
        image: int
        for image in (a[v] for a in keeping):
            if image not in seen:
                seen.add(image)
                frontier.append(image)
    return next((v for v in node.cell if v not in seen), None)


def _certificate(g: _Indexed, labels: list[int]) -> _Certificate:
    """Return the edges of a graph after each vertex ``v`` becomes ``labels[v]``."""
    return tuple(
        sorted(
            (tuple(sorted((labels[v], n) for v, n in members)), multiplicity)
            for members, multiplicity in g.edges.items()
        )
    )


def _search(g: _Indexed) -> _Leaf:
    """Find the numbering of the vertices with the certificate that sorts first.

    The search is a depth-first walk without recursion, so large graphs don't hit Python's
    recursion limit.
    """
    colors: list[int] = _split_twins(g, _refine(g, [0] * g.size))
    colors = _refine(g, colors)
    if max(colors) + 1 == g.size:
        return _Leaf(_certificate(g, colors), colors, ())

    first: _Leaf | None = None
    best: _Leaf | None = None
    automorphisms: list[list[int]] = []
    stack: list[_Node] = [_node(colors)]
    path: list[int] = []
    while stack:
        node: _Node = stack[-1]
        v: int | None = _next_vertex(node, automorphisms, path)
        if v is None:
            stack.pop()
            del path[-1:]
            continue
        node.tried.append(v)
        cell_color: int = node.colors[v]
        child: list[int] = _refine(
            g, _ranks([(c, c == cell_color and u != v) for u, c in enumerate(node.colors)])
        )
        if max(child) + 1 < g.size:
            stack.append(_node(child))
            path.append(v)
            continue

        leaf: _Leaf = _Leaf(_certificate(g, child), child, (*path, v))
        if first is None or best is None:
            first = best = leaf
            continue
        same: _Leaf | None = next(
            (old for old in (first, best) if old.certificate == leaf.certificate), None
        )
        if same is None:
            best = min(best, leaf, key=lambda x: x.certificate)
            continue
        # Two numberings give the same graph, so going from one to the other is an
        # automorphism. It maps the choices of the old leaf to those of this one, so the
        # rest of this branch repeats a branch that is done. Go back to where they part.
        vertex_of: list[int] = sorted(range(g.size), key=child.__getitem__)
        automorphisms.append([vertex_of[label] for label in same.labels])
        shared: int = next(
            i for i, (a, b) in enumerate(zip(same.path, leaf.path, strict=False)) if a != b
        )
        del stack[shared + 1 :]
        del path[shared:]
    assert best is not None
    return best


def _canonize(g: Graph[V]) -> tuple[dict[V, int], _Certificate]:
    """Return the canonical labeling of a graph, and the graph with those labels."""
    names: list[V]
    indexed: _Indexed
    names, indexed = _index(g)
    leaf: _Leaf = _search(indexed)
    return dict(zip(names, leaf.labels, strict=True)), leaf.certificate


def canonical_labeling(g: Graph[V]) -> dict[V, int]:
    """Number the vertices of a graph in a way that depends only on its structure.

    Returns:
       The new name of each vertex, from ``0`` to one less than the number of vertices.
       Renaming the vertices of ``g`` this way gives `canonical_form`.
    """
    return _canonize(g)[0]


def canonical_form(g: Graph[V]) -> Graph[int]:
    """Return the graph that stands for all graphs that are isomorphic to this one.

    Two graphs are isomorphic if and only if their canonical forms are equal. So a
    dictionary with canonical forms as keys groups many graphs by class, without comparing
    them in pairs. A later version may choose a different form, so don't store one and
    compare it with the result of another version.

    Returns:
       The graph with the vertices ``0``, ``1``, ``2`` and so on.
    """
    return graph(
        [v for v, n in members for _ in range(n)]
        for members, multiplicity in _canonize(g)[1]
        for _ in range(multiplicity)
    )
