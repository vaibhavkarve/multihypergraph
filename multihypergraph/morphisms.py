"""Maps between graphs, and searches for subgraphs and isomorphisms.

Think of these as the "morphisms" for the category of looped-multi-hyper-graphs.
"""

import itertools as it
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Literal, NewType, TypeAlias

from .objects import Edge, EdgeCounter, Graph, Vertex, VertexSet, edge, edges, graph, vertices

# Define new types and type aliases.
VertexMap = NewType("VertexMap", dict[Vertex, Vertex])
InjectiveVertexMap = NewType("InjectiveVertexMap", VertexMap)
Morphism = NewType("Morphism", InjectiveVertexMap)


# Define the reasons why a check can fail.
@dataclass(frozen=True)
class CheckFailure:
    """The reason why a dictionary fails a check. It counts as false."""

    def __bool__(self) -> Literal[False]:
        """Return ``False``, since the check failed."""
        return False


@dataclass(frozen=True)
class MissingVertex(CheckFailure):
    """The dictionary does not map a vertex of the first graph.

    Attributes:
       vertex: the vertex of the first graph that is not a key.
    """

    vertex: Vertex


@dataclass(frozen=True)
class UnknownVertex(CheckFailure):
    """The dictionary maps something that is not a vertex of the first graph.

    Attributes:
       vertex: the key that is not a vertex of the first graph.
    """

    vertex: Vertex


@dataclass(frozen=True)
class UnknownImage(CheckFailure):
    """The dictionary maps a vertex to something outside the second graph.

    Attributes:
       vertex: the key with this image.
       image: the value that is not a vertex of the second graph.
    """

    vertex: Vertex
    image: Vertex


@dataclass(frozen=True)
class SharedImage(CheckFailure):
    """The dictionary maps two different vertices to the same one.

    Attributes:
       vertices: the two keys, in the order of the dictionary.
       image: the value of both keys.
    """

    vertices: tuple[Vertex, Vertex]
    image: Vertex


@dataclass(frozen=True)
class UnmatchedEdge(CheckFailure):
    """The dictionary maps an edge of the first graph to something that is not an edge.

    Attributes:
       edge: the edge of the first graph.
       image: what the edge is mapped to, which is not an edge of the second graph.
    """

    edge: Edge
    image: Edge


VertexMapFailure: TypeAlias = MissingVertex | UnknownVertex | UnknownImage
MorphismFailure: TypeAlias = VertexMapFailure | SharedImage | UnmatchedEdge


# Define constructors for each type.
def is_vertexmap(
    d: dict[Vertex, Vertex], g: Graph, h: Graph | None = None
) -> Literal[True] | VertexMapFailure:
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
    vertices_g: VertexSet = vertices(g)
    if frozenset(d.keys()) != vertices_g:
        # `vertices_g` has no fixed order, so look through the edges instead.
        for vertex_g in it.chain.from_iterable(edges(g)):
            if vertex_g not in d:
                return MissingVertex(vertex_g)
        return UnknownVertex(next(key for key in d if key not in vertices_g))

    vertices_h: VertexSet = vertices(h)
    if not frozenset(d.values()) <= vertices_h:
        return next(
            UnknownImage(key, image) for key, image in d.items() if image not in vertices_h
        )
    return True


def is_injective(d: Mapping[Vertex, Vertex]) -> Literal[True] | SharedImage:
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
    d: dict[Vertex, Vertex], g: Graph, h: Graph | None = None
) -> Literal[True] | MorphismFailure:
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
    vertexmap_check: Literal[True] | VertexMapFailure = is_vertexmap(d, g, h)
    if not vertexmap_check:
        return vertexmap_check
    vm: VertexMap = VertexMap(d)

    injective_check: Literal[True] | SharedImage = is_injective(vm)
    if not injective_check:
        return injective_check
    ivm: InjectiveVertexMap = InjectiveVertexMap(vm)

    if h is None:
        h = g

    edge_g: Edge
    for edge_g in edges(g):
        mapped_edge1: Iterator[Vertex]
        mapped_edge1 = (ivm[vertex_g] for vertex_g in edge_g.elements())
        mapped_edge2: Edge = edge("".join(mapped_edge1))
        if mapped_edge2 not in edges(h):
            return UnmatchedEdge(edge_g, mapped_edge2)
    return True


def empty_morphism() -> Morphism:
    """Return an empty morphism."""
    return Morphism(InjectiveVertexMap(VertexMap({})))


def translate_graph(g: Graph, ivm: InjectiveVertexMap) -> Graph:
    """Return the image of a graph under an injective vertexmap.

    Note that translation is guaranteed to always return a graph if the
    input itself is a graph because --
    1. vertexmap ensures that all vertices of the domain graph are mapped.
    2. injectivity of the vertexmap prevents repetition of vertex in any
    single edge.
    """
    ivm2: dict[str, str]
    ivm2 = {str(key): str(value) for (key, value) in ivm.items()}
    translation_table: dict[int, str] = str.maketrans(ivm2)
    return graph(g.translate(translation_table))


def morphism(d: dict[Vertex, Vertex], g: Graph, h: Graph | None = None) -> Morphism:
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
    g: Graph, h: Graph | None = None, *, injective: bool = True
) -> Iterator[InjectiveVertexMap] | Iterator[VertexMap]:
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

    domain: tuple[Vertex, ...] = tuple(vertices(g))
    images: Iterator[tuple[Vertex, ...]]
    if injective:
        # Pick a vertex of h for each vertex of g, without replacement.
        images = it.permutations(vertices(h), len(domain))
    else:
        # Pick a vertex of h for each vertex of g, with replacement.
        images = it.product(vertices(h), repeat=len(domain))

    vertexmaps: Iterator[VertexMap]
    vertexmaps = (VertexMap(dict(zip(domain, image, strict=True))) for image in images)
    if injective:
        return map(InjectiveVertexMap, vertexmaps)
    return vertexmaps


def subgraph(g: Graph, h: Graph) -> Morphism:
    """Bruteforce subgraph search algorithm.

    Graph1 is a subgraph of Graph2 if there is a morphism from the vertexset of
    Graph1 to the vertexset of Graph2 such that every edge of Graph1 maps to a
    unique edge of Graph2 (including multiplicities) under the map on edgesets
    induced by the morphism.
    If Graph1 is indeed a subgraph of Graph2, then return the corresponding
    relabling from vertices of g to vertices of copy of g in h.
    Else return an empty morphism.
    """
    # Perform basic checks.
    if len(vertices(g)) > len(vertices(h)):
        # Subgraph must have fewer vertices than its supergraph.
        return empty_morphism()

    if len(edges(g)) > len(edges(h)):
        # Subgraph must have fewer edges than its supergraph,
        # (counted without multiplicities).
        return empty_morphism()

    if sum(edges(g).values()) > sum(edges(h).values()):
        # Subgraph must have fewer edges than its supergraph,
        # (counted with multiplicities).
        return empty_morphism()

    vm: VertexMap  # injective must always be set to True
    for vm in generate_vertexmaps(g, h, injective=True):
        m: Morphism = morphism(vm, g, h)
        if not m:
            continue

        edges_h: EdgeCounter = edges(h).copy()
        edges_h.subtract(edges(translate_graph(g, m)))
        negative_edges: EdgeCounter = -edges_h
        if not negative_edges:
            return m
    return empty_morphism()


def isomorphism(g: Graph, h: Graph) -> Morphism:
    """Return an isomorphism from g to h, or an empty morphism if there is none."""
    if subgraph(h, g):
        return subgraph(g, h)
    return empty_morphism()
