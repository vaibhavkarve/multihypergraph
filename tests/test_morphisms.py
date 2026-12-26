import itertools as it
from typing import Literal

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from multihypergraph import morphisms as G
from multihypergraph.objects import EdgeCounter, edge, edges, vertices
from tests.conftest import small_graphs


def rename(g: str, names: dict[str, str]) -> str:
    return g.translate(str.maketrans(names))


def edges_fit(g: str, h: str) -> bool:
    """Whether h has every edge of g, at least as many times."""
    edges_h: EdgeCounter = edges(h)
    return all(edges_h[edge] >= count for edge, count in edges(g).items())


def is_subgraph_by_brute_force(g: str, h: str) -> bool:
    names: str = "".join(sorted(vertices(g)))
    return any(
        edges_fit(rename(g, dict(zip(names, image, strict=True))), h)
        for image in it.permutations(vertices(h), len(names))
    )


class TestIsVertexmap:
    def test_isolated_vertex_graph(self) -> None:
        assert G.is_vertexmap({"a": "x"}, "a", "xyz,db")

    def test_isolated_vertex_graph_with_multiplicity(self) -> None:
        assert G.is_vertexmap({"a": "x"}, "a,a", "xyz,db")

    def test_self_loop_graph(self) -> None:
        assert G.is_vertexmap({"a": "x"}, "aa", "xyz,db")

    def test_simple_edge_graph(self) -> None:
        assert G.is_vertexmap({"a": "x", "b": "y"}, "ab", "xyz,db")

    def test_hyperedge_graph(self) -> None:
        assert G.is_vertexmap({"a": "x", "b": "y", "c": "x"}, "abc", "xyz,db")

    def test_not_covering_all_domain_vertices(self) -> None:
        assert not G.is_vertexmap({"a": "x", "b": "y"}, "abc", "xyz,db")

    def test_covering_more_than_domain_vertices(self) -> None:
        assert not G.is_vertexmap({"a": "x", "b": "y"}, "a", "xyz,db")

    def test_covering_more_than_codomain_vertices(self) -> None:
        assert not G.is_vertexmap({"a": "a"}, "a", "xyz,db")

    def test_no_second_argument(self) -> None:
        assert G.is_vertexmap({"a": "b", "b": "a"}, "aab")
        assert G.is_vertexmap({"a": "a", "b": "b"}, "aab")

    def test_empty_dictionary(self) -> None:
        assert not G.is_vertexmap({}, "a")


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
    assert G.is_morphism({"x": "a", "y": "b"}, "xy", "ab")
    assert G.is_morphism({"x": "a", "y": "b"}, "xy,xy", "ab")
    assert G.is_morphism({"x": "a", "y": "b", "z": "c"}, "xy,yz", "ab,bc")
    assert not G.is_morphism({"x": "a", "y": "c", "z": "b"}, "xy,yz", "ab,bc")
    assert not G.is_morphism({"x": "a", "y": "c"}, "xy,yz", "ac,cz")
    assert not G.is_morphism({"x": "a", "y": "a"}, "xy", "aa")


def test_empty_morphism() -> None:
    assert G.empty_morphism() == {}


def test_translate_graph() -> None:
    assert G.translate_graph("xy", {"x": "a", "y": "b"}) in ["ab", "ba"]
    assert G.translate_graph("xyz", {"x": "a", "y": "b", "z": "c"}) in [
        "abc",
        "acb",
        "bac",
        "bca",
        "cab",
        "cba",
    ]
    assert G.translate_graph("xy,xy", {"x": "a", "y": "b"}) in [
        "ab,ab",
        "ab,ba",
        "ba,ab",
        "ba,ba",
    ]


def test_morphism() -> None:
    assert G.morphism({"x": "a", "y": "b"}, "xy", "ab") == {"x": "a", "y": "b"}
    assert G.morphism({"x": "a", "y": "b", "z": "c"}, "xy,yz", "ab,bc") == {
        "x": "a",
        "y": "b",
        "z": "c",
    }
    assert G.morphism({"x": "a", "y": "c", "z": "b"}, "xy,yz", "ab,bc") == {}
    assert G.morphism({"x": "a", "y": "c"}, "xy,yz", "ac,cz") == {}


def test_generate_vertexmaps() -> None:
    assert {"a": "x", "b": "y"} in G.generate_vertexmaps("ab,ab", "xy,yx")
    assert {"a": "y", "b": "x"} in G.generate_vertexmaps("ab,ab", "xy,yx")
    assert {"a": "x", "b": "x"} not in G.generate_vertexmaps("ab,ab", "xy,yx")
    assert {"a": "x", "b": "x"} in G.generate_vertexmaps("ab,ab", "xy,yx", injective=False)


def test_subgraph() -> None:
    assert G.subgraph("ab", "xy") in [{"a": "x", "b": "y"}, {"a": "y", "b": "x"}]
    assert G.subgraph("ab", "xy,xy") in [{"a": "x", "b": "y"}, {"a": "y", "b": "x"}]
    assert G.subgraph("ab,ab", "xy,xy") in [{"a": "x", "b": "y"}, {"a": "y", "b": "x"}]
    assert G.subgraph("ab", "xy,pq") in [
        {"a": "x", "b": "y"},
        {"a": "y", "b": "x"},
        {"a": "p", "b": "q"},
        {"a": "q", "b": "p"},
    ]
    assert G.subgraph("ab", "xyz") == {}


def test_isomorphism() -> None:
    assert G.isomorphism("ab", "xy") in [{"a": "x", "b": "y"}, {"a": "y", "b": "x"}]
    assert G.subgraph("ab,ab", "xy,yx") in [{"a": "x", "b": "y"}, {"a": "y", "b": "x"}]
    assert G.isomorphism("ab", "xy,pq") == {}
    assert G.isomorphism("ab", "xy,yx") == {}
    assert G.isomorphism("ab", "xyz") == {}


def test_injective_is_keyword_only() -> None:
    with pytest.raises(TypeError, match="positional argument"):
        G.generate_vertexmaps("ab,ab", "xy,yx", False)  # ty: ignore[too-many-positional-arguments]


def test_is_morphism_keeps_repeated_vertices() -> None:
    assert G.is_morphism({"a": "x"}, "aa", "xx")
    assert not G.is_morphism({"a": "x"}, "aa", "x")
    assert G.is_morphism({"a": "x", "b": "y"}, "aab", "xyx")
    assert not G.is_morphism({"a": "x", "b": "y"}, "aab", "xyy")


@given(small_graphs, small_graphs)
def test_subgraph_agrees_with_brute_force(g: str, h: str) -> None:
    m: G.Morphism = G.subgraph(g, h)
    assert bool(m) == is_subgraph_by_brute_force(g, h)
    if m:
        assert G.is_morphism(m, g, h)
        assert edges_fit(rename(g, m), h)


@given(small_graphs, st.permutations("wxyz"))
def test_renamed_graph_is_isomorphic(g: str, names: list[str]) -> None:
    m: G.Morphism = G.isomorphism(g, rename(g, dict(zip("abcd", names, strict=True))))
    assert edges(rename(g, m)) == edges(rename(g, dict(zip("abcd", names, strict=True))))


@given(small_graphs, small_graphs)
def test_isomorphism_is_symmetric(g: str, h: str) -> None:
    assert bool(G.isomorphism(g, h)) == bool(G.isomorphism(h, g))


@given(small_graphs, st.data())
def test_part_of_a_graph_is_a_subgraph(g: str, data: st.DataObject) -> None:
    part: list[str] = data.draw(
        st.lists(st.sampled_from(g.split(",")), min_size=1, unique=True)
    )
    assert G.subgraph(",".join(part), g)


@given(small_graphs, small_graphs, st.booleans())
def test_generate_vertexmaps_returns_every_map_once(g: str, h: str, injective: bool) -> None:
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
def test_default_codomain_is_the_graph_itself(g: str) -> None:
    identity: dict[str, str] = {v: v for v in vertices(g)}
    assert G.is_morphism(identity, g)
    assert G.morphism(identity, g) == identity
    assert identity in G.generate_vertexmaps(g)


@given(small_graphs, st.permutations("abcd"))
def test_translate_graph_renames_the_vertices(g: str, names: list[str]) -> None:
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
    d: dict[str, str], g: str, h: str | None, reason: G.VertexMapFailure
) -> None:
    assert G.is_vertexmap(d, g, h) == reason
    assert G.is_morphism(d, g, h) == reason


def test_first_reason_not_injective() -> None:
    d: dict[str, str] = {"a": "x", "b": "y", "c": "y", "d": "x"}
    assert G.is_injective(d) == G.SharedImage(("a", "d"), "x")
    assert G.is_morphism(d, "abcd", "xy") == G.SharedImage(("a", "d"), "x")


def test_first_edge_not_mapped_to_an_edge() -> None:
    assert G.is_morphism(
        {"a": "x", "b": "y", "c": "z"}, "ab,bc,ca", "xy,xyz"
    ) == G.UnmatchedEdge(edge("bc"), edge("yz"))


@given(
    small_graphs,
    small_graphs,
    st.dictionaries(st.sampled_from("abcde"), st.sampled_from("abcde")),
)
# One example of each result, since every branch must run each time.
@example("a", "b", {"a": "b"})
@example("a", "b", {})
@example("a", "b", {"a": "b", "c": "b"})
@example("a", "b", {"a": "c"})
@example("ab", "a", {"a": "a", "b": "a"})
@example("ab", "a,b", {"a": "a", "b": "b"})
def test_checks_return_true_or_a_valid_reason(g: str, h: str, d: dict[str, str]) -> None:
    result: Literal[True] | G.MorphismFailure = G.is_morphism(d, g, h)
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
            assert edge("".join(d[vertex] for vertex in edge_g.elements())) == image
        case _:
            assert set(d) == vertices(g)
            assert len(set(d.values())) == len(d)
            assert set(edges(rename(g, d))) <= set(edges(h))
