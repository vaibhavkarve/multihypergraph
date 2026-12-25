import random

import pytest
from hypothesis import given
from hypothesis import strategies as st

from multihypergraph import objects as G
from multihypergraph.hashable_counter import frozencounter
from tests.conftest import RESERVED, graphs, vertex_names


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
    def test_isolated_vertex_is_a_graph(self) -> None:
        assert G.graph("x") == "x"

    def test_isolated_vertex_with_multiplicity_is_a_graph(self) -> None:
        assert G.graph("x,x") == "x,x"

    def test_loop_is_a_graph(self) -> None:
        assert G.graph("xx") == "xx"

    def test_simple_edge_is_a_graph(self) -> None:
        assert G.graph("xy") in ["xy", "yx"]

    def test_hyper_edge_is_a_graph(self) -> None:
        assert G.graph("xyz") in ["xyz", "xzy", "yxz", "yzx", "zxy", "zyx"]

    def test_multi_edge_is_a_graph(self) -> None:
        assert G.graph("xy,xy") in ["xy,xy", "xy,yx", "yx,xy", "yx,yx"]

    def test_collapsed_edge_is_a_graph(self) -> None:
        assert G.graph("xyx") in ["xxy", "xyx", "yxx"]

    def test_multiplicity_is_preserved_in_hyperedges(self) -> None:
        assert G.graph("xyz,xyz") != G.graph("xyz")

    def test_empty_graph_raises_error(self) -> None:
        with pytest.raises(AssertionError):
            G.graph("")

    def test_empty_edge_raises_error(self) -> None:
        with pytest.raises(AssertionError):
            G.graph("xy,")


class TestEdges:
    def test_edges_of_a_single_vertex_graph(self) -> None:
        assert G.edges("x") == {frozencounter("x"): 1}

    def test_edges_of_a_self_loop_graph(self) -> None:
        assert G.edges("xx") == {frozencounter("xx"): 1}

    def test_edges_of_isolated_vertex_with_multiplicity(self) -> None:
        assert G.edges("x,x") == {frozencounter("x"): 2}

    def test_edges_of_simple_edge(self) -> None:
        assert G.edges("xy") == {frozencounter("xy"): 1}

    def test_edges_of_multi_simple_edge(self) -> None:
        assert G.edges("xy,yx") == {frozencounter("xy"): 2}

    def test_edges_of_multi_hyperedge(self) -> None:
        assert G.edges("xyz,zxy") == frozencounter({frozencounter("xyz"): 2})

    def test_edges_of_mixed_hyperness(self) -> None:
        assert G.edges("xyx,xy") == {frozencounter("xyx"): 1, frozencounter("xy"): 1}

    def test_empty_graph_raises_error(self) -> None:
        with pytest.raises(AssertionError):
            G.edges("")

    def test_empty_edge_raises_error(self) -> None:
        with pytest.raises(AssertionError):
            G.edges("xy,")


class TestVertices:
    def test_isolated_vertex_graph(self) -> None:
        assert G.vertices("x") == {"x"}

    def test_vertices_ignores_multiplicity(self) -> None:
        assert G.vertices("x,x") == {"x"}
        assert G.vertices("xx") == {"x"}
        assert G.vertices("xx,x") == {"x"}
        assert G.vertices("xy,yx") == set("xy")

    def test_empty_graph_raises_error(self) -> None:
        with pytest.raises(AssertionError):
            G.vertices("")

    def test_empty_edge_raises_error(self) -> None:
        with pytest.raises(AssertionError):
            G.vertices("xy,")


@given(vertex_names)
def test_any_other_character_is_a_vertex(name: str) -> None:
    assert G.vertex(name) == name


@given(st.text(), st.sampled_from(RESERVED), st.text())
def test_no_edge_has_a_reserved_character(before: str, reserved: str, after: str) -> None:
    with pytest.raises(AssertionError):
        G.edge(before + reserved + after)


@given(graphs())
def test_graph_keeps_edges_and_vertices(g: str) -> None:
    assert G.graph(G.graph(g)) == G.graph(g)
    assert G.edges(G.graph(g)) == G.edges(g)
    assert G.vertices(g) == set(g) - {","}
    assert G.edges(g).total() == g.count(",") + 1


@given(graphs(), st.randoms())
def test_edges_ignore_order(g: str, random: random.Random) -> None:
    edges: list[str] = ["".join(random.sample(e, len(e))) for e in g.split(",")]
    random.shuffle(edges)
    assert G.edges(",".join(edges)) == G.edges(g)
