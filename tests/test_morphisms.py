import itertools as it
from collections import Counter
from typing import Literal

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from multihypergraph import morphisms as G
from multihypergraph.objects import Edge, EdgeCounter, Graph, edge, edges, graph, vertices
from tests.conftest import as_ints, small_graphs


def rename(g: Graph[str], names: dict[str, str]) -> Graph[str]:
    return graph([names.get(v, v) for v in e.elements()] for e in g.elements())


def edges_fit(g: Graph[str], h: Graph[str]) -> bool:
    """Whether h has every edge of g, at least as many times."""
    edges_h: EdgeCounter = edges(h)
    return all(edges_h[edge] >= count for edge, count in edges(g).items())


def is_subgraph_by_brute_force(g: Graph[str], h: Graph[str]) -> bool:
    names: str = "".join(sorted(vertices(g)))
    return any(
        edges_fit(rename(g, dict(zip(names, image, strict=True))), h)
        for image in it.permutations(vertices(h), len(names))
    )


class TestIsVertexmap:
    def test_isolated_vertex_graph(self) -> None:
        assert G.is_vertexmap({"a": "x"}, graph("a"), graph("xyz,db"))

    def test_isolated_vertex_graph_with_multiplicity(self) -> None:
        assert G.is_vertexmap({"a": "x"}, graph("a,a"), graph("xyz,db"))

    def test_self_loop_graph(self) -> None:
        assert G.is_vertexmap({"a": "x"}, graph("aa"), graph("xyz,db"))

    def test_simple_edge_graph(self) -> None:
        assert G.is_vertexmap({"a": "x", "b": "y"}, graph("ab"), graph("xyz,db"))

    def test_hyperedge_graph(self) -> None:
        assert G.is_vertexmap({"a": "x", "b": "y", "c": "x"}, graph("abc"), graph("xyz,db"))

    def test_not_covering_all_domain_vertices(self) -> None:
        assert not G.is_vertexmap({"a": "x", "b": "y"}, graph("abc"), graph("xyz,db"))

    def test_covering_more_than_domain_vertices(self) -> None:
        assert not G.is_vertexmap({"a": "x", "b": "y"}, graph("a"), graph("xyz,db"))

    def test_covering_more_than_codomain_vertices(self) -> None:
        assert not G.is_vertexmap({"a": "a"}, graph("a"), graph("xyz,db"))

    def test_no_second_argument(self) -> None:
        assert G.is_vertexmap({"a": "b", "b": "a"}, graph("aab"))
        assert G.is_vertexmap({"a": "a", "b": "b"}, graph("aab"))

    def test_empty_dictionary(self) -> None:
        assert not G.is_vertexmap({}, graph("a"))


class TestIsInjective:
    def test_dictionary_with_different_keys_and_values(self) -> None:
        assert G.is_injective({"a": "x", "b": "y"})

    def test_dictionary_with_same_keys_and_values(self) -> None:
        assert G.is_injective({"a": "b", "b": "a"})

    def test_identity(self) -> None:
        assert G.is_injective({"a": "a"})

    def test_two_keys_mapping_to_the_same_value(self) -> None:
        assert not G.is_injective({"a": "c", "b": "c"})

    def test_empty_dictionary_is_injective(self) -> None:
        assert G.is_injective({})


def test_is_morphism() -> None:
    assert G.is_morphism({"x": "a", "y": "b"}, graph("xy"), graph("ab"))
    assert G.is_morphism({"x": "a", "y": "b"}, graph("xy,xy"), graph("ab"))
    assert G.is_morphism({"x": "a", "y": "b", "z": "c"}, graph("xy,yz"), graph("ab,bc"))
    assert not G.is_morphism({"x": "a", "y": "c", "z": "b"}, graph("xy,yz"), graph("ab,bc"))
    assert not G.is_morphism({"x": "a", "y": "c"}, graph("xy,yz"), graph("ac,cz"))
    assert not G.is_morphism({"x": "a", "y": "a"}, graph("xy"), graph("aa"))


def test_empty_morphism() -> None:
    assert G.empty_morphism() == {}


def test_translate_graph() -> None:
    names: dict[str, str] = {"x": "a", "y": "b", "z": "c"}
    assert G.translate_graph(graph("xy"), names) == graph("ab")
    assert G.translate_graph(graph("xyz"), names) == graph("abc")
    assert G.translate_graph(graph("xy,xy"), names) == graph("ab,ab")


def test_morphism() -> None:
    assert G.morphism({"x": "a", "y": "b"}, graph("xy"), graph("ab")) == {"x": "a", "y": "b"}
    assert G.morphism({"x": "a", "y": "b", "z": "c"}, graph("xy,yz"), graph("ab,bc")) == {
        "x": "a",
        "y": "b",
        "z": "c",
    }
    assert G.morphism({"x": "a", "y": "c", "z": "b"}, graph("xy,yz"), graph("ab,bc")) == {}
    assert G.morphism({"x": "a", "y": "c"}, graph("xy,yz"), graph("ac,cz")) == {}


def test_generate_vertexmaps() -> None:
    assert {"a": "x", "b": "y"} in G.generate_vertexmaps(graph("ab,ab"), graph("xy,yx"))
    assert {"a": "y", "b": "x"} in G.generate_vertexmaps(graph("ab,ab"), graph("xy,yx"))
    assert {"a": "x", "b": "x"} not in G.generate_vertexmaps(graph("ab,ab"), graph("xy,yx"))
    assert {"a": "x", "b": "x"} in G.generate_vertexmaps(
        graph("ab,ab"), graph("xy,yx"), injective=False
    )


def test_subgraph() -> None:
    assert G.subgraph(graph("ab"), graph("xy")) in [{"a": "x", "b": "y"}, {"a": "y", "b": "x"}]
    assert G.subgraph(graph("ab"), graph("xy,xy")) in [
        {"a": "x", "b": "y"},
        {"a": "y", "b": "x"},
    ]
    assert G.subgraph(graph("ab,ab"), graph("xy,xy")) in [
        {"a": "x", "b": "y"},
        {"a": "y", "b": "x"},
    ]
    assert G.subgraph(graph("ab"), graph("xy,pq")) in [
        {"a": "x", "b": "y"},
        {"a": "y", "b": "x"},
        {"a": "p", "b": "q"},
        {"a": "q", "b": "p"},
    ]
    assert G.subgraph(graph("ab"), graph("xyz")) == {}


def test_isomorphism() -> None:
    assert G.isomorphism(graph("ab"), graph("xy")) in [
        {"a": "x", "b": "y"},
        {"a": "y", "b": "x"},
    ]
    assert G.subgraph(graph("ab,ab"), graph("xy,yx")) in [
        {"a": "x", "b": "y"},
        {"a": "y", "b": "x"},
    ]
    assert G.isomorphism(graph("ab"), graph("xy,pq")) == {}
    assert G.isomorphism(graph("ab"), graph("xy,yx")) == {}
    assert G.isomorphism(graph("ab"), graph("xyz")) == {}


def test_subgraphs_lists_every_match() -> None:
    found: list[G.Morphism[int]] = list(G.subgraphs(graph([[1, 2]]), graph([[3, 4], [3, 4]])))
    assert sorted(sorted(m.items()) for m in found) == [[(1, 3), (2, 4)], [(1, 4), (2, 3)]]
    assert not list(G.subgraphs(graph([[1, 2], [1, 2]]), graph([[3, 4]])))


@given(small_graphs, small_graphs)
def test_int_vertices_behave_like_characters(g: Graph[str], h: Graph[str]) -> None:
    found: set[tuple[tuple[int, int], ...]] = {
        tuple(sorted(m.items())) for m in G.subgraphs(as_ints(g), as_ints(h))
    }
    assert found == {
        tuple(sorted((ord(a), ord(b)) for a, b in m.items())) for m in G.subgraphs(g, h)
    }


def test_injective_is_keyword_only() -> None:
    with pytest.raises(TypeError, match="positional argument"):
        G.generate_vertexmaps(graph("ab,ab"), graph("xy,yx"), False)  # ty: ignore[too-many-positional-arguments]


def test_is_morphism_keeps_repeated_vertices() -> None:
    assert G.is_morphism({"a": "x"}, graph("aa"), graph("xx"))
    assert not G.is_morphism({"a": "x"}, graph("aa"), graph("x"))
    assert G.is_morphism({"a": "x", "b": "y"}, graph("aab"), graph("xyx"))
    assert not G.is_morphism({"a": "x", "b": "y"}, graph("aab"), graph("xyy"))


@given(small_graphs, small_graphs)
def test_subgraph_agrees_with_brute_force(g: Graph[str], h: Graph[str]) -> None:
    m: G.Morphism = G.subgraph(g, h)
    assert bool(m) == is_subgraph_by_brute_force(g, h)
    if m:
        assert G.is_morphism(m, g, h)
        assert edges_fit(rename(g, m), h)


@given(small_graphs, st.permutations("wxyz"))
def test_renamed_graph_is_isomorphic(g: Graph[str], names: list[str]) -> None:
    m: G.Morphism = G.isomorphism(g, rename(g, dict(zip("abcd", names, strict=True))))
    assert edges(rename(g, m)) == edges(rename(g, dict(zip("abcd", names, strict=True))))


@given(small_graphs, small_graphs)
def test_isomorphism_is_symmetric(g: Graph[str], h: Graph[str]) -> None:
    assert bool(G.isomorphism(g, h)) == bool(G.isomorphism(h, g))


@given(small_graphs, st.data())
def test_part_of_a_graph_is_a_subgraph(g: Graph[str], data: st.DataObject) -> None:
    part: list[Edge[str]] = data.draw(
        st.lists(st.sampled_from(sorted(g.elements(), key=str)), min_size=1)
    )
    # An edge may be drawn more often than the graph has it, so keep only as many.
    assert G.subgraph(graph(Counter(part) & g), g)


@given(small_graphs, small_graphs, st.booleans())
def test_generate_vertexmaps_returns_every_map_once(
    g: Graph[str], h: Graph[str], injective: bool
) -> None:
    maps: list[G.VertexMap] = list(G.generate_vertexmaps(g, h, injective=injective))
    domain: list[str] = sorted(vertices(g))
    images: set[tuple[str, ...]] = {tuple(m[v] for v in domain) for m in maps}
    assert len(images) == len(maps)
    assert images == {
        image
        for image in it.product(vertices(h), repeat=len(domain))
        if not injective or len(set(image)) == len(domain)
    }
    assert all(G.is_vertexmap(m, g, h) for m in maps)


@given(small_graphs)
def test_default_codomain_is_the_graph_itself(g: Graph[str]) -> None:
    identity: dict[str, str] = {v: v for v in vertices(g)}
    assert G.is_morphism(identity, g)
    assert G.morphism(identity, g) == identity
    assert identity in G.generate_vertexmaps(g)


@given(small_graphs, st.permutations("abcd"))
def test_translate_graph_renames_the_vertices(g: Graph[str], names: list[str]) -> None:
    m: dict[str, str] = dict(zip("abcd", names, strict=True))
    back: dict[str, str] = {new: old for old, new in m.items()}
    assert edges(G.translate_graph(g, m)) == edges(rename(g, m))
    assert edges(G.translate_graph(G.translate_graph(g, m), back)) == edges(g)


@pytest.mark.parametrize(
    ("d", "g", "h", "reason"),
    [
        ({"a": "x"}, "abc", "xyz", G.MissingVertex("b")),
        ({"b": "x", "q": "y"}, "cba", "xyz", G.MissingVertex("c")),
        ({"a": "x", "q": "y", "p": "z"}, "a", "xyz", G.UnknownVertex("q")),
        ({"a": "x", "b": "q", "c": "p"}, "abc", "xyz", G.UnknownImage("b", "q")),
        ({"a": "b"}, "a", None, G.UnknownImage("a", "b")),
    ],
)
def test_first_reason_not_a_vertexmap(
    d: dict[str, str], g: str, h: str | None, reason: G.VertexMapFailure[str]
) -> None:
    codomain: Graph[str] | None = None if h is None else graph(h)
    assert G.is_vertexmap(d, graph(g), codomain) == reason
    assert G.is_morphism(d, graph(g), codomain) == reason


def test_first_reason_not_injective() -> None:
    d: dict[str, str] = {"a": "x", "b": "y", "c": "y", "d": "x"}
    assert G.is_injective(d) == G.SharedImage(("a", "d"), "x")
    assert G.is_morphism(d, graph("abcd"), graph("xy")) == G.SharedImage(("a", "d"), "x")


def test_first_edge_not_mapped_to_an_edge() -> None:
    assert G.is_morphism(
        {"a": "x", "b": "y", "c": "z"}, graph("ab,bc,ca"), graph("xy,xyz")
    ) == G.UnmatchedEdge(edge("bc"), edge("yz"))


@given(
    small_graphs,
    small_graphs,
    st.dictionaries(st.sampled_from("abcde"), st.sampled_from("abcde")),
)
# One example of each result, since every branch must run each time.
@example(graph("a"), graph("b"), {"a": "b"})
@example(graph("a"), graph("b"), {})
@example(graph("a"), graph("b"), {"a": "b", "c": "b"})
@example(graph("a"), graph("b"), {"a": "c"})
@example(graph("ab"), graph("a"), {"a": "a", "b": "a"})
@example(graph("ab"), graph("a,b"), {"a": "a", "b": "b"})
def test_checks_return_true_or_a_valid_reason(
    g: Graph[str], h: Graph[str], d: dict[str, str]
) -> None:
    result: Literal[True] | G.MorphismFailure[str] = G.is_morphism(d, g, h)
    assert bool(result) == (result is True)
    match result:
        case G.MissingVertex(vertex):
            assert vertex in vertices(g) and vertex not in d
        case G.UnknownVertex(vertex):
            assert vertex in d and vertex not in vertices(g)
        case G.UnknownImage(vertex, image):
            assert d[vertex] == image and image not in vertices(h)
        case G.SharedImage((vertex1, vertex2), image):
            assert vertex1 != vertex2 and d[vertex1] == d[vertex2] == image
        case G.UnmatchedEdge(edge_g, image):
            assert edge_g in edges(g) and image not in edges(h)
            assert edge(d[vertex] for vertex in edge_g.elements()) == image
        case _:
            assert set(d) == vertices(g)
            assert len(set(d.values())) == len(d)
            assert set(edges(rename(g, d))) <= set(edges(h))
