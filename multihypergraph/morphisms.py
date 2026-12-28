"""Maps between graphs, and searches for subgraphs and isomorphisms.

Think of these as the "morphisms" for the category of looped-multi-hyper-graphs.
"""

import itertools as it
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Generic, Literal, TypeAlias

from .canonical import canonical_form, canonical_labeling
from .objects import Edge, Graph, V, VertexSet, edge, edges, graph, vertices


# Define new types.
class VertexMap(dict[V, V]):
    """A map from the vertices of one graph to the vertices of another."""


class InjectiveVertexMap(VertexMap[V]):
    """A vertexmap that sends different vertices to different vertices."""


class Morphism(InjectiveVertexMap[V]):
    """An injective vertexmap that sends edges to edges. An empty one means "none"."""


# Define the reasons why a check can fail.
@dataclass(frozen=True)
class CheckFailure:
    """The reason why a dictionary fails a check. It counts as false."""

    def __bool__(self) -> Literal[False]:
        """Return ``False``, since the check failed."""
        return False


@dataclass(frozen=True)
class MissingVertex(CheckFailure, Generic[V]):
    """The dictionary does not map a vertex of the first graph.

    Attributes:
       vertex: the vertex of the first graph that is not a key.
    """

    vertex: V


@dataclass(frozen=True)
class UnknownVertex(CheckFailure, Generic[V]):
    """The dictionary maps something that is not a vertex of the first graph.

    Attributes:
       vertex: the key that is not a vertex of the first graph.
    """

    vertex: V


@dataclass(frozen=True)
class UnknownImage(CheckFailure, Generic[V]):
    """The dictionary maps a vertex to something outside the second graph.

    Attributes:
       vertex: the key with this image.
       image: the value that is not a vertex of the second graph.
    """

    vertex: V
    image: V


@dataclass(frozen=True)
class SharedImage(CheckFailure, Generic[V]):
    """The dictionary maps two different vertices to the same one.

    Attributes:
       vertices: the two keys, in the order of the dictionary.
       image: the value of both keys.
    """

    vertices: tuple[V, V]
    image: V


@dataclass(frozen=True)
class UnmatchedEdge(CheckFailure, Generic[V]):
    """The dictionary maps an edge of the first graph to something that is not an edge.

    Attributes:
       edge: the edge of the first graph.
       image: what the edge is mapped to, which is not an edge of the second graph.
    """

    edge: Edge[V]
    image: Edge[V]


VertexMapFailure: TypeAlias = MissingVertex[V] | UnknownVertex[V] | UnknownImage[V]
MorphismFailure: TypeAlias = VertexMapFailure[V] | SharedImage[V] | UnmatchedEdge[V]


# Define constructors for each type.
def is_vertexmap(
    d: dict[V, V], g: Graph[V], h: Graph[V] | None = None
) -> Literal[True] | VertexMapFailure[V]:
    """Check if a dictionary is a vertexmap from one graph to another.

    If only one graph argument is provided then check whether the given
    dictionary is a vertexmap from the graph to itself.
    A dictionary is a vertexmap if keys are all the vertices of one graph and
    values are some or all vertices of the other.
    Think of the vertexmap as a translation table.

    Returns:
       ``True``, or the first reason why the dictionary is not a vertexmap. The reason
       counts as false. Missing vertices come first, in the order of the graph, then
       unknown vertices and then unknown images, in the order of the dictionary.
    """
    if h is None:
        h = g
    vertices_g: VertexSet[V] = vertices(g)
    if frozenset(d.keys()) != vertices_g:
        # `vertices_g` has no fixed order, so look through the edges instead.
        for vertex_g in it.chain.from_iterable(edges(g)):
            if vertex_g not in d:
                return MissingVertex(vertex_g)
        return UnknownVertex(next(key for key in d if key not in vertices_g))

    vertices_h: VertexSet[V] = vertices(h)
    if not frozenset(d.values()) <= vertices_h:
        return next(
            UnknownImage(key, image) for key, image in d.items() if image not in vertices_h
        )
    return True


def is_injective(d: Mapping[V, V]) -> Literal[True] | SharedImage[V]:
    """Check if a dictionary is injective.

    Returns:
       ``True``, or the first two keys with the same value. These count as false.
    """
    if len(d) == len(frozenset(d.values())):
        return True
    return next(
        SharedImage((key1, key2), d[key1])
        for key1, key2 in it.combinations(d, 2)
        if d[key1] == d[key2]
    )


def is_morphism(
    d: dict[V, V], g: Graph[V], h: Graph[V] | None = None
) -> Literal[True] | MorphismFailure[V]:
    """Check if a dictionary is a morphism from one graph to another.

    If second graph is not provided, then check whether the given dictionary
    is a morphism from the graph to itself.
    Check axioms that Morphism type must satisfy.
    By definition, a graph (homo)morphism is a VertexMap such that
    adjacent vertices are mapped to adjacent vertices.
    Injectivity ensures that edges do not get mapped to collapsed edges.
    Morphisms by our definition will ignore edge-multiplicities.
    Note that not every injective vertexmap is a morphism.

    Returns:
       ``True``, or the first reason why the dictionary is not a morphism. The reason
       counts as false. It is the reason from `is_vertexmap` or `is_injective` if one of
       these fails, and otherwise the first edge that is not mapped to an edge.
    """
    vertexmap_check: Literal[True] | VertexMapFailure[V] = is_vertexmap(d, g, h)
    if not vertexmap_check:
        return vertexmap_check
    vm: VertexMap[V] = VertexMap(d)

    injective_check: Literal[True] | SharedImage[V] = is_injective(vm)
    if not injective_check:
        return injective_check
    ivm: InjectiveVertexMap[V] = InjectiveVertexMap(vm)

    if h is None:
        h = g

    edge_g: Edge[V]
    for edge_g in edges(g):
        mapped_edge: Edge[V] = edge(ivm[vertex_g] for vertex_g in edge_g.elements())
        if mapped_edge not in edges(h):
            return UnmatchedEdge(edge_g, mapped_edge)
    return True


def empty_morphism() -> Morphism:
    """Return an empty morphism."""
    return Morphism(InjectiveVertexMap(VertexMap({})))


def translate_graph(g: Graph[V], ivm: Mapping[V, V]) -> Graph[V]:
    """Return the image of a graph under an injective vertexmap.

    Vertices that are not in the map keep their name.

    Note that translation is guaranteed to always return a graph if the
    input itself is a graph because --
    1. vertexmap ensures that all vertices of the domain graph are mapped.
    2. injectivity of the vertexmap prevents repetition of vertex in any
    single edge.
    """
    return graph([ivm.get(v, v) for v in edge_.elements()] for edge_ in g.elements())


def morphism(d: dict[V, V], g: Graph[V], h: Graph[V] | None = None) -> Morphism[V]:
    """Convert dictionary to morphism between two graphs.

    If all morphism-axioms are not satisfied, then return empty morphism.
    If only one graph argument is provided, then return a morphism from a graph
    to itself.
    """
    if is_morphism(d, g, h):
        return Morphism(InjectiveVertexMap(VertexMap(d)))
    return empty_morphism()


# Define graph methods.
def generate_vertexmaps(
    g: Graph[V], h: Graph[V] | None = None, *, injective: bool = True
) -> Iterator[InjectiveVertexMap[V]] | Iterator[VertexMap[V]]:
    """Generate all (injective) vertexmaps from one graph to another, once each.

    A vertexmap is a map from the entire vertexset of one
    graph to (possibly a subset of) the vertexset of another.
    An injective vertexmap is a vertexmap that is also injective.
    Vertexmaps ignore edge-multiplicities.
    By default, return only injective vertexmaps.
    If optional argument 'injective' is set to False, then return all
    vertexmaps (not just the injective ones).
    If only one graph argument is provided, then return (injective) vertexmaps
    from a graph to itself.
    """
    if h is None:
        h = g

    domain: tuple[V, ...] = tuple(vertices(g))
    images: Iterator[tuple[V, ...]]
    if injective:
        # Pick a vertex of h for each vertex of g, without replacement.
        images = it.permutations(vertices(h), len(domain))
    else:
        # Pick a vertex of h for each vertex of g, with replacement.
        images = it.product(vertices(h), repeat=len(domain))

    vertexmaps: Iterator[VertexMap[V]]
    vertexmaps = (VertexMap(dict(zip(domain, image, strict=True))) for image in images)
    if injective:
        return map(InjectiveVertexMap, vertexmaps)
    return vertexmaps


def subgraphs(g: Graph[V], h: Graph[V]) -> Iterator[Morphism[V]]:
    """Generate every way to find one graph in another, by brute force.

    Graph1 is a subgraph of Graph2 if there is a morphism from the vertexset of
    Graph1 to the vertexset of Graph2 such that every edge of Graph1 maps to a
    unique edge of Graph2 (including multiplicities) under the map on edgesets
    induced by the morphism.

    Returns:
       Each such morphism, once. None if Graph1 is not a subgraph of Graph2.
    """
    # Perform basic checks.
    if len(vertices(g)) > len(vertices(h)):
        # Subgraph must have fewer vertices than its supergraph.
        return

    if len(edges(g)) > len(edges(h)):
        # Subgraph must have fewer edges than its supergraph,
        # (counted without multiplicities).
        return

    if sum(edges(g).values()) > sum(edges(h).values()):
        # Subgraph must have fewer edges than its supergraph,
        # (counted with multiplicities).
        return

    vm: VertexMap[V]  # injective must always be set to True
    for vm in generate_vertexmaps(g, h, injective=True):
        m: Morphism[V] = morphism(vm, g, h)
        if m and all(
            count <= edges(h)[edge_h] for edge_h, count in edges(translate_graph(g, m)).items()
        ):
            yield m


def subgraph(g: Graph[V], h: Graph[V]) -> Morphism[V]:
    """Find one graph in another.

    If Graph1 is a subgraph of Graph2, as `subgraphs` defines it, then return the
    corresponding relabling from vertices of g to vertices of copy of g in h.
    Else return an empty morphism.
    """
    return next(subgraphs(g, h), empty_morphism())


def _profile(g: Graph[V]) -> list[list[tuple[int, int, tuple[int, ...]]]]:
    """Describe the edges of each vertex, without any names.

    For each vertex, list its edges: how often the graph has the edge, how often the vertex
    occurs in it, and how often each vertex of the edge does. Isomorphic graphs have the
    same profile. Some graphs that are not isomorphic share one too.
    """
    profile: dict[V, list[tuple[int, int, tuple[int, ...]]]] = {}
    for edge_, multiplicity in g.items():
        shape: tuple[int, ...] = tuple(sorted(edge_.values()))
        for v, count in edge_.items():
            profile.setdefault(v, []).append((multiplicity, count, shape))
    return sorted(map(sorted, profile.values()))


def isomorphism(g: Graph[V], h: Graph[V]) -> Morphism[V]:
    """Return an isomorphism from g to h, or an empty morphism if there is none.

    An isomorphism renames the vertices of g to those of h, and gives exactly the edges of
    h, each the same number of times. This compares the canonical forms of the two graphs,
    as `multihypergraph.canonical` computes them.
    """
    # Most graphs that differ are told apart here, without any search.
    if _profile(g) != _profile(h):
        return empty_morphism()
    canonical_g: Graph[int] = canonical_form(g)
    if canonical_g != canonical_form(h):
        return empty_morphism()
    vertex_of: dict[int, V] = {label: v for v, label in canonical_labeling(h).items()}
    return Morphism(
        InjectiveVertexMap(
            VertexMap({v: vertex_of[label] for v, label in canonical_labeling(g).items()})
        )
    )
