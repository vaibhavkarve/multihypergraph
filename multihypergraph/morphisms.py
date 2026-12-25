"""Maps between graphs, and searches for subgraphs and isomorphisms.

Think of these as the "morphisms" for the category of looped-multi-hyper-graphs.
"""

import itertools as it
from collections.abc import Iterator, Mapping
from typing import NewType

from .objects import Edge, EdgeCounter, Graph, Vertex, edge, edges, graph, vertices

# Define new types and type aliases.
VertexMap = NewType("VertexMap", dict[Vertex, Vertex])
InjectiveVertexMap = NewType("InjectiveVertexMap", VertexMap)
Morphism = NewType("Morphism", InjectiveVertexMap)


# Define constructors for each type.
def is_vertexmap(d: dict[Vertex, Vertex], g: Graph, h: Graph | None = None) -> bool:
    """Check if a dictionary is a vertexmap from one graph to another.

    If only one graph argument is provided then check whether the given
    dictionary is a vertexmap from the graph to itself.
    A dictionary is a vertexmap if keys are all the vertices of one graph and
    values are some or all vertices of the other.
    Think of the vertexmap as a translation table.
    """
    if h is None:
        h = g
    if frozenset(d.keys()) != vertices(g):
        return False
    if not frozenset(d.values()) <= vertices(h):
        return False
    return True


def is_injective(d: Mapping[Vertex, Vertex]) -> bool:
    """Check if a dictionary is injective."""
    return len(d) == len(frozenset(d.values()))


def is_morphism(d: dict[Vertex, Vertex], g: Graph, h: Graph | None = None) -> bool:
    """Check if a dictionary is a morphism from one graph to another.

    If second graph is not provided, then check whether the given dictionary
    is a morphism from the graph to itself.
    Check axioms that Morphism type must satisfy.
    By definition, a graph (homo)morphism is a VertexMap such that
    adjacent vertices are mapped to adjacent vertices.
    Injectivity ensures that edges do not get mapped to collapsed edges.
    Morphisms by our definition will ignore edge-multiplicities.
    Note that not every injective vertexmap is a morphism.
    """
    if not is_vertexmap(d, g, h):
        return False
    vm: VertexMap = VertexMap(d)

    if not is_injective(vm):
        return False
    ivm: InjectiveVertexMap = InjectiveVertexMap(vm)

    if h is None:
        h = g

    edge_g: Edge
    for edge_g in edges(g):
        mapped_edge1: Iterator[Vertex]
        mapped_edge1 = (ivm[vertex_g] for vertex_g in edge_g.elements())
        mapped_edge2: Edge = edge("".join(mapped_edge1))
        if mapped_edge2 not in edges(h):
            return False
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
