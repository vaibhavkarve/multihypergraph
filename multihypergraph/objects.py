"""Vertices, edges and graphs that allow loops, multi-edges and hyper-edges.

Think of these as the "objects" for the category of looped-multi-hyper-graphs.

A vertex is an `int`, or a `str` of one character. An edge counts its vertices, and a graph
counts its edges. All vertices of a graph have the same type.
"""

import itertools as it
from collections import Counter
from collections.abc import Iterable
from typing import TypeAlias, TypeVar, overload

from .hashable_counter import FrozenCounter

V = TypeVar("V", int, str)
"""The type of the vertices: `int` or `str`."""

RESERVED: tuple[str, ...] = (" ", "~", ",", "|")
"""Characters that can't be vertices."""


class Edge(FrozenCounter[V]):
    """An edge: how many times each vertex occurs in it. Make one with `edge`."""

    def __str__(self) -> str:
        """Return the vertices as text, such as ``aab`` or ``(1,1,12)``."""
        ordered: list[V] = sorted(self.elements())
        if isinstance(ordered[0], str):
            return "".join(map(str, ordered))
        return f"({','.join(map(str, ordered))})"

    def __repr__(self) -> str:
        """Return the call of `edge` that makes this edge."""
        ordered: list[V] = sorted(self.elements())
        argument: str | list[V] = str(self) if isinstance(ordered[0], str) else ordered
        return f"edge({argument!r})"


class Graph(FrozenCounter[Edge[V]]):
    """A graph: how many times each edge occurs in it. Make one with `graph`.

    Two graphs are equal if they have the same edges, the same number of times.
    """

    def __str__(self) -> str:
        """Return the edges as text, such as ``ab,ab,bc`` or ``(1,2),(2,12)``."""
        return ",".join(map(str, sorted_edges(self)))

    def __repr__(self) -> str:
        """Return the call of `graph` that makes this graph."""
        ordered: list[list[V]] = [sorted(e.elements()) for e in sorted_edges(self)]
        argument: str | list[list[V]] = (
            str(self) if isinstance(ordered[0][0], str) else ordered
        )
        return f"graph({argument!r})"


Vertex: TypeAlias = int | str
VertexSet: TypeAlias = frozenset[V]
EdgeCounter: TypeAlias = Counter[Edge[V]]


def sorted_edges(g: Graph[V]) -> list[Edge[V]]:
    """Return the edges of a graph in a fixed order, each as often as it occurs."""
    return sorted(g.elements(), key=lambda e: sorted(e.elements()))


# Define constructors for each type.
def vertex(v: V) -> V:
    """Check axioms that Vertex type must satisfy.

    By definition, a vertex is an integer, or a character (length one string) that is
    not reserved.
    """
    if isinstance(v, str):
        assert len(v) == 1, "Vertex names must be strings of length one."
        assert v not in RESERVED, "Vertex equals a reserved symbol."
    else:
        assert type(v) is not bool and isinstance(v, int), "Vertices are ints or strings."
    return v


def edge(vertices_: Iterable[V]) -> Edge[V]:
    """Check axioms that Edge type must satisfy.

    By definition, an edge is a (frozen)counter of vertices.
    Isolated vertices are edges.
    Self-loops are edges.
    Collapsed edges are edges.

    Args:
       vertices_: the vertices, each as often as it occurs in the edge. A string such as
          ``"aab"`` is read as its characters. A `collections.Counter` gives each vertex
          with its count.
    """
    if isinstance(vertices_, Counter):
        vertices_ = vertices_.elements()
    result: Edge[V] = Edge(map(vertex, vertices_))
    assert result, "Empty edges not allowed."
    assert len({type(v) for v in result}) == 1, "Vertices must have the same type."
    return result


@overload
def graph(edges_: str) -> Graph[str]: ...
@overload
def graph(edges_: Iterable[Iterable[V]]) -> Graph[V]: ...
def graph(edges_: str | Iterable[Iterable[V]]) -> Graph:
    """Check axioms that Graph type must satisfy.

    By definition, a graph is a (frozen)counter of edges.
    Multiedges and hyperedges are allowed.
    Self-loops are allowed.
    Repetition of vertices in the same edge (collapsed edges) is allowed.
    Isolated vertices are allowed.
    Isolated vertices with multiplicity are allowed.
    Empty edges and empty graphs are not allowed.

    Args:
       edges_: either a string, with commas between the edges, such as ``"ab,bc"``, or
          the edges, such as ``[[1, 2], [2, 12]]``. A `collections.Counter` gives each
          edge with its count.
    """
    each: Iterable[Iterable] = edges_
    if isinstance(edges_, str):
        each = edges_.split(",")
    elif isinstance(edges_, Counter):
        each = edges_.elements()
    result: Graph = Graph(map(edge, each))
    assert result, "Empty graphs not allowed."
    types: set[type] = {type(v) for v in it.chain.from_iterable(result)}
    assert len(types) == 1, "Vertices must have the same type."
    return result


def edges(g: Graph[V]) -> EdgeCounter[V]:
    """Return edges of a graph as a (frozen)counter.

    Return edges as a frozencounter with edge-multiplicities as values.
    """
    return g


def vertices(g: Graph[V]) -> VertexSet[V]:
    """Return (frozen)set of all vertices of a graph."""
    return frozenset(it.chain.from_iterable(g))
