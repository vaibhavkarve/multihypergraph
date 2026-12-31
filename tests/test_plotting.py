"""Tests of `multihypergraph.plotting`."""

import itertools as it
import math
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from random import Random

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from multihypergraph.objects import Graph, graph, vertices
from multihypergraph.plotting import DARK, LIGHT, Plot, Repeats, circular_order, plot
from tests.conftest import as_ints, graphs
from tests.test_docs import contrast

SVG: str = "{http://www.w3.org/2000/svg}"


def elements(picture: Plot, group: str, tag: str) -> list[ET.Element]:
    """The elements with a tag in one of the groups of a plot."""
    root: ET.Element = ET.fromstring(picture.svg)
    return root.findall(f"{SVG}g[@class='{group}']/{SVG}{tag}")


def counts(picture: Plot) -> tuple[int, int, int, int]:
    """The numbers of vertex dots, lines, circles that are edges, and tinted shapes."""
    tinted: int = len(elements(picture, "regions", "path")) + len(
        elements(picture, "regions", "circle")
    )
    return (
        len(elements(picture, "vertices", "circle")),
        len(elements(picture, "edges", "path")),
        len(elements(picture, "edges", "circle")),
        tinted,
    )


@pytest.mark.parametrize(
    ("string", "expected"),
    [
        ("a", (1, 0, 0, 0)),  # A vertex on its own.
        ("a,a,a", (1, 0, 0, 2)),  # A loop for each extra copy.
        ("ab,ab,ab,ab", (2, 4, 0, 0)),
        ("aa,aa", (1, 0, 2, 0)),
        ("abc,ab,ab,ac,cc", (3, 3, 1, 1)),
        ("abc,abc", (3, 0, 0, 2)),
        ("abcd", (4, 0, 0, 1)),
        ("aab", (2, 0, 0, 2)),  # A region and one tinted loop.
        ("aab,aab", (2, 0, 0, 4)),
        ("aaaa", (1, 0, 0, 1)),  # One tinted loop, however often the vertex occurs.
        ("aaa,aaa", (1, 0, 0, 2)),
        ("a,ab", (2, 1, 0, 1)),  # A loop, since the dot of a is also an end of ab.
    ],
)
def test_each_kind_of_edge_has_its_shapes(
    string: str, expected: tuple[int, int, int, int]
) -> None:
    assert counts(plot(graph(string))) == expected


@pytest.mark.parametrize(
    ("string", "labels", "expected"),
    [
        ("a,a,a", 1, (1, 0, 0, 1)),  # One loop for the label to count.
        ("ab,ab,ab,ab", 1, (2, 1, 0, 0)),
        ("aa,aa,aa", 1, (1, 0, 1, 0)),
        ("abc,abc,abd,abd", 2, (4, 0, 0, 2)),
        ("aab,aab", 1, (2, 0, 0, 2)),
        ("aaa,aaa", 1, (1, 0, 0, 1)),
        ("aaaa,aaaa", 1, (1, 0, 0, 1)),
        ("a,a,ab", 1, (2, 1, 0, 1)),
        ("abc,abc,abd,acd,bcd", 1, (4, 0, 0, 4)),  # No side is free for the label.
        ("abc,ab", 0, (3, 1, 0, 1)),
    ],
)
def test_labeled_repeats_are_drawn_once(
    string: str, labels: int, expected: tuple[int, int, int, int]
) -> None:
    picture: Plot = plot(graph(string), repeats=Repeats.LABELED)
    assert len(elements(picture, "badges", "rect")) == labels
    assert counts(picture) == expected


@given(graphs(st.sampled_from("abcd"), max_edges=6))
def test_labels_count_the_repeated_edges(g: Graph[str]) -> None:
    repeated: int = sum(copies > 1 for copies in g.values())
    picture: Plot = plot(g, repeats=Repeats.LABELED)
    assert len(elements(picture, "badges", "rect")) == repeated
    assert not elements(plot(g), "badges", "rect")
    root: ET.Element = ET.fromstring(picture.svg)
    left: float
    top: float
    width: float
    height: float
    left, top, width, height = map(float, root.attrib["viewBox"].split())
    for badge in elements(picture, "badges", "rect"):
        x: float = float(badge.attrib["x"])
        y: float = float(badge.attrib["y"])
        assert left <= x and x + float(badge.attrib["width"]) <= left + width
        assert top <= y and y + float(badge.attrib["height"]) <= top + height


@pytest.mark.parametrize(
    ("string", "group"), [("a,ab", "regions"), ("a,a", "regions"), ("aa", "edges")]
)
def test_every_loop_has_its_vertex_on_its_circumference(string: str, group: str) -> None:
    picture: Plot = plot(graph(string))
    circle: ET.Element = elements(picture, group, "circle")[0]
    dot: ET.Element = elements(picture, "vertices", "circle")[0]
    distance: float = math.dist(
        (float(circle.attrib["cx"]), float(circle.attrib["cy"])),
        (float(dot.attrib["cx"]), float(dot.attrib["cy"])),
    )
    assert distance == pytest.approx(float(circle.attrib["r"]), abs=0.1)


@pytest.mark.parametrize(
    ("string", "expected"),
    [("aa", 0), ("aab", 1), ("aaa", 2), ("aaaaa", 4), ("aaa,aaa", 4), ("aaabb", 3)],
)
def test_one_dot_for_each_extra_time(string: str, expected: int) -> None:
    assert len(elements(plot(graph(string)), "marks", "circle")) == expected


@pytest.mark.parametrize("repeats", list(Repeats))
@pytest.mark.parametrize(
    ("names", "max_size", "max_edges"), [("a", 6, 4), ("ab", 4, 3), ("abc", 3, 3)]
)
def test_different_graphs_look_different(
    names: str, max_size: int, max_edges: int, repeats: Repeats
) -> None:
    edges: list[str] = [
        "".join(e)
        for size in range(1, max_size + 1)
        for e in it.combinations_with_replacement(names, size)
    ]
    seen: dict[str, str] = {}
    for count in range(1, max_edges + 1):
        for chosen in it.combinations_with_replacement(edges, count):
            string: str = ",".join(chosen)
            # The title and the list name the graph, so compare only what is drawn.
            svg: str = plot(graph(string), repeats=repeats).svg
            drawn: str = re.sub('<title>.*</title>|<g class="list".*?</g>', "", svg)
            # The list widens some pictures, so leave out the size of the picture too.
            drawn = re.sub(r'<svg [^>]*>|<rect class="mhg-surface"[^>]*/>', "", drawn)
            assert seen.setdefault(drawn, string) == string


def test_repeats_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        plot(graph("ab"), Repeats.LABELED)  # ty: ignore[too-many-positional-arguments]


@given(graphs())
@example(graph("a\x00,\x00\x00"))  # XML has no way to write this character.
@example(graph('<&,&>"'))
@example(graph("αβ,αα,a"))
def test_every_graph_gives_svg_with_every_vertex(g: Graph[str]) -> None:
    picture: Plot = plot(g)
    picture.svg.encode("utf-8")
    assert len(elements(picture, "vertices", "circle")) == len(vertices(g))


@given(graphs())
def test_every_circle_is_inside_the_picture(g: Graph[str]) -> None:
    root: ET.Element = ET.fromstring(plot(g).svg)
    left: float
    top: float
    width: float
    height: float
    left, top, width, height = map(float, root.attrib["viewBox"].split())
    for circle in root.iter(f"{SVG}circle"):
        x: float = float(circle.attrib["cx"])
        y: float = float(circle.attrib["cy"])
        r: float = float(circle.attrib["r"])
        assert left <= x - r and x + r <= left + width
        assert top <= y - r and y + r <= top + height


@given(graphs(st.sampled_from("abcdefghij")))
def test_vertices_do_not_overlap(g: Graph[str]) -> None:
    dots: list[tuple[float, float]] = [
        (float(c.attrib["cx"]), float(c.attrib["cy"]))
        for c in elements(plot(g), "vertices", "circle")
    ]
    for i, first in enumerate(dots):
        for second in dots[i + 1 :]:
            assert math.dist(first, second) >= 40


@given(graphs())
def test_long_names_stay_apart(g: Graph[str]) -> None:
    numbered: Graph[int] = as_ints(g)
    dots: list[ET.Element] = elements(plot(numbered), "vertices", "circle")
    for i, first in enumerate(dots):
        for second in dots[i + 1 :]:
            gap: float = math.dist(
                (float(first.attrib["cx"]), float(first.attrib["cy"])),
                (float(second.attrib["cx"]), float(second.attrib["cy"])),
            )
            assert gap > float(first.attrib["r"]) + float(second.attrib["r"])


@given(graphs(st.sampled_from("abcd")))
def test_loop_passes_through_its_vertex(g: Graph[str]) -> None:
    picture: Plot = plot(g)
    dots: list[tuple[float, float]] = [
        (float(c.attrib["cx"]), float(c.attrib["cy"]))
        for c in elements(picture, "vertices", "circle")
    ]
    loops: list[ET.Element] = elements(picture, "regions", "circle") + [
        circle
        for circle in elements(picture, "edges", "circle")
        if (float(circle.attrib["cx"]), float(circle.attrib["cy"])) not in dots
    ]
    for circle in loops:
        center: tuple[float, float] = (
            float(circle.attrib["cx"]),
            float(circle.attrib["cy"]),
        )
        radius: float = float(circle.attrib["r"])
        assert any(abs(math.dist(center, dot) - radius) < 0.2 for dot in dots)


@given(graphs(), st.randoms())
def test_order_of_edges_does_not_matter(g: Graph[str], random: Random) -> None:
    written: list[str] = ["".join(e.elements()) for e in g.elements()]
    random.shuffle(written)
    assert plot(graph([list(e) for e in written])) == plot(g)


def test_same_picture_in_every_process() -> None:
    code: str = (
        "from multihypergraph.objects import graph\n"
        "from multihypergraph.plotting import plot\n"
        "print(plot(graph('abc,ab,ab,ac,cc,de,aef')).svg)"
    )
    pictures: set[str] = {
        subprocess.run(
            [sys.executable, "-c", code],
            env={**os.environ, "PYTHONHASHSEED": seed},
            capture_output=True,
            check=True,
            text=True,
        ).stdout
        for seed in ("1", "2")
    }
    assert len(pictures) == 1


def test_joined_vertices_are_neighbors() -> None:
    order: list[str] = circular_order(graph("ac,bd,ab,cd"))
    assert order == ["a", "b", "d", "c"]
    # With more vertices than every order can be tried for, the order is sorted.
    assert circular_order(graph("aj,bcdefghi")) == sorted("abcdefghij")


def test_int_vertices_are_named() -> None:
    picture: Plot = plot(graph([[1, 2], [2, 300]]))
    assert "<title>The graph (1,2),(2,300)</title>" in picture.svg
    radii: Counter[str] = Counter(
        c.attrib["r"] for c in elements(picture, "vertices", "circle")
    )
    assert radii["13"] == 2 and radii.total() == 3


def test_notebooks_and_files_get_the_svg(tmp_path: Path) -> None:
    picture: Plot = plot(graph("ab"))
    assert picture._repr_svg_() == picture.svg
    picture.save(tmp_path / "graph.svg")
    assert (tmp_path / "graph.svg").read_text(encoding="utf-8") == picture.svg


def test_colors_follow_the_reader() -> None:
    style: str = re.findall(r"<style>(.*)</style>", plot(graph("ab")).svg)[0]
    light: str
    dark: str
    light, dark = style.split("@media (prefers-color-scheme:dark)")
    assert LIGHT["line"] in light and DARK["line"] in dark


@pytest.mark.parametrize("colors", [LIGHT, DARK], ids=["light", "dark"])
def test_colors_have_enough_contrast(colors: dict[str, str]) -> None:
    assert contrast(colors["label"], colors["vertex"]) >= 4.5
    assert contrast(colors["line"], colors["surface"]) >= 4.5  # The text of `×4`.
    for mark in ("line", "vertex"):
        assert contrast(colors[mark], colors["surface"]) >= 3
        assert contrast(colors[mark], colors["tint"]) >= 3


def listed(picture: Plot) -> str:
    """The list of edges under a picture, as text."""
    found: list[ET.Element] = ET.fromstring(picture.svg).findall(f"{SVG}g[@class='list']")
    return found[0].attrib["data-edges"]


@pytest.mark.parametrize(
    ("g", "expected"),
    [
        (graph("a"), "a"),
        (graph("ab,ab"), "(ab)²"),
        (graph("bc,ab,ab,c"), "(ab)², bc, c"),
        (graph("aab,aab,aab"), "(aab)³"),
        (graph("aaaa"), "aaaa"),  # A vertex that repeats in an edge gets no exponent.
        (graph("aaaa,aaaa"), "(aaaa)²"),
        (graph(",".join(["ab"] * 12)), "(ab)¹²"),
        (graph([[1, 2], [1, 2], [300]]), "(1,2)², (300)"),
        (graph("α,α"), "(α)²"),
    ],
)
def test_edges_are_listed_with_exponents(g: Graph, expected: str) -> None:
    for repeats in Repeats:
        assert listed(plot(g, repeats=repeats)) == expected


@given(graphs())
@example(graph("abc,abd,abe,acd,ace,ade,bcd,bce,bde,cde,abcde,abcd"))
def test_list_is_inside_the_picture(g: Graph[str]) -> None:
    root: ET.Element = ET.fromstring(plot(g).svg)
    left: float
    top: float
    width: float
    height: float
    left, top, width, height = map(float, root.attrib["viewBox"].split())
    for glyph in root.findall(f"{SVG}g[@class='list']/{SVG}path"):
        x: float
        y: float
        x, y = map(
            float,
            re.findall(r"translate\(([-\d.]+) ([-\d.]+)\)", glyph.attrib["transform"])[0],
        )
        assert left <= x < left + width and top <= y < top + height
