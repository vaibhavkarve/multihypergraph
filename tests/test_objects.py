import pickle
import random
from collections import Counter

import pytest
from hypothesis import given
from hypothesis import strategies as st

from multihypergraph import objects as G
from tests.conftest import RESERVED, as_ints, graphs, vertex_names


class TestVertex:
    def test_characters_are_vertices(self) -> None:
        assert G.vertex("x") == "x"

    def test_reserved_characters_raise_error(self) -> None:
        with pytest.raises(AssertionError):
            G.vertex("")
        with pytest.raises(AssertionError):
            G.vertex(" ")
        with pytest.raises(AssertionError):
            G.vertex("~")
        with pytest.raises(AssertionError):
            G.vertex("|")
        with pytest.raises(AssertionError):
            G.vertex(",")

    def test_strings_of_length_more_than_one_raise_error(self) -> None:
        with pytest.raises(AssertionError):
            G.vertex("xy")


class TestEdge:
    def test_simple_edge(self) -> None:
        assert G.edge("xy") == {"x": 1, "y": 1}

    def test_hyper_edge(self) -> None:
        assert G.edge("xyz") == {"x": 1, "y": 1, "z": 1}

    def test_collapsed_edge(self) -> None:
        assert G.edge("xyx") == {"x": 2, "y": 1}

    def test_isolated_vertex(self) -> None:
        assert G.edge("x") == {"x": 1}

    def test_self_loop(self) -> None:
        assert G.edge("xx") == {"x": 2}

    def test_empty_edge_raises_error(self) -> None:
        with pytest.raises(AssertionError):
            G.edge("")


class TestGraph:
    @pytest.mark.parametrize("text", ["x", "x,x", "xx", "xy", "xyz", "xy,xy", "xxy"])
    def test_text_of_a_graph(self, text: str) -> None:
        assert str(G.graph(text)) == text

    def test_order_does_not_matter(self) -> None:
        assert G.graph("cab,ba,ab") == G.graph("ab,abc,ab")
        assert G.graph([[12, 3], [2, 1]]) == G.graph([[1, 2], [3, 12]])

    def test_multiplicity_is_preserved_in_hyperedges(self) -> None:
        assert G.graph("xyz,xyz") != G.graph("xyz")

    def test_edges_of_a_string_graph(self) -> None:
        assert G.graph("xyx,xy,yx") == {G.edge("xxy"): 1, G.edge("xy"): 2}

    def test_counters_give_their_counts(self) -> None:
        assert G.edge(Counter({1: 2})) == G.edge([1, 1])
        assert G.graph(Counter({G.edge([1, 2]): 2})) == G.graph([[1, 2], [1, 2]])

    def test_graph_of_ints(self) -> None:
        g: G.Graph[int] = G.graph([[12, 1, 1], [2, -3], [2, -3]])
        assert G.vertices(g) == {-3, 1, 2, 12}
        assert str(g) == "(-3,2),(-3,2),(1,1,12)"
        assert repr(g) == "graph([[-3, 2], [-3, 2], [1, 1, 12]])"

    def test_reprs_make_the_same_values(self) -> None:
        assert repr(G.graph("ba,c")) == "graph('ab,c')"
        assert repr(G.edge("ba")) == "edge('ab')"
        assert repr(G.edge([2, 1])) == "edge([1, 2])"

    @pytest.mark.parametrize("expression", ["", "xy,", [], [[]], [[1], []]])
    def test_empty_graph_or_edge_raises_error(self, expression: str | list[list[int]]) -> None:
        with pytest.raises(AssertionError):
            G.graph(expression)

    def test_mixed_vertex_types_raise_error(self) -> None:
        with pytest.raises(AssertionError):
            G.edge([1, "a"])
        with pytest.raises(AssertionError):
            G.graph([["a"], [1]])  # ty: ignore[no-matching-overload]

    @pytest.mark.parametrize("bad", [True, 1.5, None])
    def test_other_types_are_not_vertices(self, bad: object) -> None:
        with pytest.raises(AssertionError):
            G.vertex(bad)


class TestVertices:
    def test_vertices_ignores_multiplicity(self) -> None:
        assert G.vertices(G.graph("x,x")) == {"x"}
        assert G.vertices(G.graph("xx,x")) == {"x"}
        assert G.vertices(G.graph("xy,yx")) == set("xy")


@given(st.integers())
def test_any_integer_is_a_vertex(name: int) -> None:
    assert G.vertex(name) == name


@given(vertex_names)
def test_any_other_character_is_a_vertex(name: str) -> None:
    assert G.vertex(name) == name


@given(st.text(), st.sampled_from(RESERVED), st.text())
def test_no_edge_has_a_reserved_character(before: str, reserved: str, after: str) -> None:
    with pytest.raises(AssertionError):
        G.edge(before + reserved + after)


@given(graphs())
def test_text_and_edges_describe_the_same_graph(g: G.Graph[str]) -> None:
    assert G.graph(str(g)) == g
    assert G.graph(g) == g
    assert G.edges(g) == g
    assert G.vertices(g) == set(str(g)) - {","}


@given(graphs(), st.randoms())
def test_edges_ignore_order(g: G.Graph[str], random: random.Random) -> None:
    edges: list[str] = ["".join(random.sample(e, len(e))) for e in str(g).split(",")]
    random.shuffle(edges)
    assert G.graph(",".join(edges)) == g


@given(graphs())
def test_int_graphs_survive_pickling_and_repr(g: G.Graph[str]) -> None:
    ints: G.Graph[int] = as_ints(g)
    assert pickle.loads(pickle.dumps(ints)) == ints
    assert eval(repr(ints), {"graph": G.graph}) == ints
