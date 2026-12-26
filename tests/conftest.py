"""Shared Hypothesis settings and strategies for the test suite."""

from hypothesis import settings
from hypothesis import strategies as st

from multihypergraph.objects import Graph, graph

# Hypothesis profiles. The default runs 100 examples per property. Pass
# `--hypothesis-profile=thorough` to try 50 times as many examples per property.
settings.register_profile("default", deadline=None)
settings.register_profile("thorough", deadline=None, max_examples=5_000)
settings.load_profile("default")

RESERVED: str = " ~,|"
# Every character that can be a vertex.
vertex_names: st.SearchStrategy[str] = st.characters(exclude_characters=RESERVED)


def graphs(
    names: st.SearchStrategy[str] = vertex_names,
    max_edge_size: int = 4,
    max_edges: int = 5,
) -> st.SearchStrategy[Graph[str]]:
    """Graphs of up to ``max_edges`` edges, each with up to ``max_edge_size`` vertices."""
    edges: st.SearchStrategy[str] = st.text(names, min_size=1, max_size=max_edge_size)
    return st.lists(edges, min_size=1, max_size=max_edges).map(",".join).map(graph)


# Graphs on so few vertices that every map between two of them can be tried.
small_graphs: st.SearchStrategy[Graph[str]] = graphs(
    st.sampled_from("abcd"), max_edge_size=3, max_edges=4
)


def as_ints(g: Graph[str]) -> Graph[int]:
    """The same graph with each character replaced by its code point."""
    return graph([ord(v) for v in e.elements()] for e in g.elements())
