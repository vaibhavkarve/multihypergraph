"""Pictures of graphs, as SVG.

`plot` takes a `Graph` and returns a `Plot`, which a notebook shows by itself. Elsewhere,
save it with ``plot(g).save("graph.svg")``.

- A vertex is a dot with its name in it. An edge of that vertex alone, such as ``a``, is a
  tinted loop with the vertex on its circumference. A vertex that is in no other edge shows
  one copy of ``a`` as the dot alone, and each further copy as a loop.
- An edge of two different vertices is a line. Repeated edges are curves side by side.
- A loop is a circle with the vertex on its circumference. Repeated loops are nested.
- A hyper-edge is a tinted region around its vertices. Repeated hyper-edges are nested
  outlines.
- A vertex that occurs more than once in a hyper-edge, as ``a`` does in ``aab`` and ``aaa``,
  has a tinted loop with one small dot for each extra time.

Under the picture, the edges are listed in exponent notation. An edge that occurs more
than once is written once, in parentheses, with the number of copies as an exponent. For
example, the graph ``ab,ab,bc`` is listed as ``(ab)², bc``. Exponents count only copies of
an edge: the edge ``aaaa`` is written ``aaaa``, and two copies of it are ``(aaaa)²``.

With ``repeats=Repeats.LABELED``, an edge that occurs more than once is drawn once, with a
label such as ``×4``. A vertex alone with such an edge gets one loop for the label to
count.

The vertices sit on a circle, so no three of them are on one line. The layout depends only
on the graph, so the same graph gives the same SVG on every run.

The picture has its own background, and follows the light or dark preference of the reader.
A web page that includes the SVG inline can set the colors with the CSS variables
``--mhg-surface``, ``--mhg-line``, ``--mhg-tint``, ``--mhg-vertex`` and ``--mhg-label``.

The names of vertices are drawn with the glyphs of TeX's fonts for the letters a to z and A
to Z, for digits, parentheses, commas and ``×``. Other characters use the reader's font.
"""

import functools
import itertools as it
import json
import math
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import Enum
from html import escape
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import NamedTuple, TypeAlias

from .objects import Edge, Graph, V, sorted_edges, vertices

Point: TypeAlias = tuple[float, float]

LIGHT: dict[str, str] = {
    "surface": "#ffffff",
    "line": "#1f69c4",
    "tint": "#d6e4f7",
    "vertex": "#b8480a",
    "label": "#ffffff",
}
"""The colors in light mode. Lines and dots have a contrast of at least 3:1 with what they
are on, and names at least 4.5:1 (WCAG 2.2, level AA)."""

DARK: dict[str, str] = {
    "surface": "#1e2129",
    "line": "#4a9bf0",
    "tint": "#1d3a5f",
    "vertex": "#ea7436",
    "label": "#12161c",
}
"""The colors in dark mode."""

# Lengths are in SVG units, which are pixels at the picture's natural size.
RADIUS: float = 13  # Of a vertex.
MIN_LAYOUT_RADIUS: float = 70
HALF_CHORD: float = 38  # Half the least distance between neighbors on the circle.
EDGE_GAP: float = 17  # Between repeated edges, at their middles.
LOOP_RADIUS: float = 19
LOOP_STEP: float = 9  # How much larger each further loop at a vertex is.
CROWDED_STEP: float = 3  # How much larger a loop is for each dot after the third.
MARK_RADIUS: float = 4.5  # Of the small dot that shows that a vertex occurs again.
PADDING: float = 21  # How far a region reaches from its vertices.
PADDING_STEP: float = 7  # How much farther each further copy of a region reaches.
MARGIN: float = 8
GLYPH_SCALE: float = 0.019  # From thousandths of an em to SVG units.
BADGE_SCALE: float = 0.015  # The same, for the smaller text of a `×4` label.
BADGE_HEIGHT: float = 17
# How far along a line its label sits. Not halfway, so that the labels of two lines that
# cross at their middles stay apart.
BADGE_PLACE: float = 0.4
LINE_WIDTH: float = 3
LIST_SCALE: float = 0.016  # The same as GLYPH_SCALE, for the list of edges.
EXPONENT_SCALE: float = 0.7  # The size of an exponent, relative to the text.
EXPONENT_RAISE: float = 7  # How far above the text an exponent sits.
LINE_HEIGHT: float = 22  # Of the list of edges.
LIST_WIDTH: float = 130  # The least width that the list of edges may wrap at.
SPACE: float = 6  # Between two edges in the list.
SUPERSCRIPTS: dict[int, int] = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
MAX_EXHAUSTIVE: int = 8
"""The most vertices for which every order around the circle is tried."""


@functools.cache
def glyphs() -> dict[str, list]:
    """Return the width, height, depth and outline of each character that has a glyph."""
    source: Traversable = resources.files("multihypergraph").joinpath("tex_glyphs.json")
    return json.loads(source.read_text(encoding="utf-8"))["glyphs"]


class Repeats(Enum):
    """How `plot` draws an edge that occurs more than once."""

    SEPARATE = "separate"
    """Every copy is drawn: curves side by side, nested loops or nested outlines."""
    LABELED = "labeled"
    """The edge is drawn once, with a label such as ``×4``."""


@dataclass(frozen=True)
class Plot:
    """The picture of a graph. Make one with `plot`."""

    svg: str

    def _repr_svg_(self) -> str:
        """Return the SVG, which is how a notebook shows the plot."""
        return self.svg

    def save(self, path: str | Path) -> None:
        """Write the picture to an SVG file.

        Args:
            path: the file to write.
        """
        Path(path).write_text(self.svg, encoding="utf-8")


class Shape(NamedTuple):
    """An SVG element, and two opposite corners of a box around it."""

    element: str
    low: Point
    high: Point


def printable(text: str) -> str:
    """Escape text for SVG, and replace characters that XML doesn't allow."""
    unknown: str = "\N{REPLACEMENT CHARACTER}"
    return escape("".join(c if c in "\t\n\r" or c.isprintable() else unknown for c in text))


def number(x: float) -> str:
    """Write a coordinate with at most one decimal."""
    return f"{round(x, 1) + 0.0:.1f}".removesuffix(".0")


def pair(p: Point) -> str:
    """Write a point as two coordinates."""
    return f"{number(p[0])} {number(p[1])}"


def along(p: Point, direction: Point, distance: float) -> Point:
    """Return the point at a distance from ``p`` in the direction of a unit vector."""
    return (p[0] + distance * direction[0], p[1] + distance * direction[1])


def unit(angle: float) -> Point:
    """Return the unit vector at an angle. The y axis of SVG points down."""
    return (math.cos(angle), math.sin(angle))


def box(points: list[Point], reach: float) -> tuple[Point, Point]:
    """Return the corners of a box around every point, ``reach`` away from each."""
    xs: tuple[float, ...]
    ys: tuple[float, ...]
    xs, ys = zip(*points, strict=True)
    return (min(xs) - reach, min(ys) - reach), (max(xs) + reach, max(ys) + reach)


# Layout
# ======
def dot_radius(v: V) -> float:
    """Return the radius of the dot of a vertex. A long name gets a wider dot."""
    known: dict[str, list] = glyphs()
    width: float = sum(known[c][0] if c in known else 600 for c in str(v)) * GLYPH_SCALE
    return max(RADIUS, width / 2 + 5)


def extra_radius(v: V) -> float:
    """Return how much wider the dot of a vertex is than the usual one."""
    return dot_radius(v) - RADIUS


def circular_order(g: Graph[V]) -> list[V]:
    """Return the vertices in the order in which they go around the circle.

    Vertices that share an edge are put near each other. Of the equally good orders, the
    first in sorted order is taken. Graphs with many vertices keep the sorted order.
    """
    names: list[V] = sorted(vertices(g))
    if len(names) > MAX_EXHAUSTIVE:
        return names
    joined: list[tuple[V, V]] = [p for e in g for p in it.combinations(sorted(e), 2)]

    def distance(order: tuple[V, ...]) -> int:
        place: dict[V, int] = {v: i for i, v in enumerate(order)}
        steps: list[int] = [abs(place[u] - place[v]) for u, v in joined]
        return sum(min(s, len(order) - s) for s in steps)

    rest: Iterator[tuple[V, ...]] = it.permutations(names[1:])
    return list(min(((names[0], *tail) for tail in rest), key=distance))


def layout(g: Graph[V]) -> dict[V, tuple[Point, float]]:
    """Return the place of each vertex, and its direction from the center, as an angle."""
    order: list[V] = circular_order(g)
    count: int = len(order)
    if count == 1:
        return {order[0]: ((0.0, 0.0), -math.pi / 2)}
    half_chord: float = HALF_CHORD + max(map(extra_radius, order))
    radius: float = max(MIN_LAYOUT_RADIUS, half_chord / math.sin(math.pi / count))
    # Clockwise from the top. An even number of vertices is turned by half a step, so
    # that two vertices are side by side and four make an upright square.
    start: float = -math.pi / 2 - (math.pi / count if count % 2 == 0 else 0)
    angles: list[float] = [start + 2 * math.pi * i / count for i in range(count)]
    return {v: (along((0, 0), unit(a), radius), a) for v, a in zip(order, angles, strict=True)}


# Shapes
# ======
def region(corners: list[Point], padding: float) -> Shape:
    """Return the region around points in clockwise order, ``padding`` away from them.

    Two points give a region with the shape of a capsule.
    """
    sides: list[tuple[Point, Point]] = list(
        zip(corners, corners[1:] + corners[:1], strict=True)
    )

    def outward(side: tuple[Point, Point]) -> Point:
        dx: float = side[1][0] - side[0][0]
        dy: float = side[1][1] - side[0][1]
        length: float = math.hypot(dx, dy)
        return (dy / length, -dx / length)

    normals: list[Point] = [outward(side) for side in sides]
    radius: str = number(padding)
    commands: list[str] = [f"M{pair(along(corners[0], normals[0], padding))}"]
    for i, (_, end) in enumerate(sides):
        following: Point = normals[(i + 1) % len(sides)]
        commands.append(f"L{pair(along(end, normals[i], padding))}")
        commands.append(f"A{radius} {radius} 0 0 1 {pair(along(end, following, padding))}")
    element: str = f'<path class="mhg-region" d="{"".join(commands)}Z"/>'
    return Shape(element, *box(corners, padding))


def disc(center: Point, radius: float, css: str) -> Shape:
    """Return a circle."""
    element: str = (
        f'<circle class="{css}" cx="{number(center[0])}" cy="{number(center[1])}" '
        f'r="{number(radius)}"/>'
    )
    return Shape(element, *box([center], radius))


def loop(at: Point, angle: float, size: float, css: str) -> Shape:
    """Return a loop of radius ``size`` with the vertex ``at`` on its circumference."""
    return disc(along(at, unit(angle), size), size, css)


def line(start: Point, end: Point, offset: float) -> Shape:
    """Return a curve between two points, whose middle is ``offset`` away from straight."""
    dx: float = end[0] - start[0]
    dy: float = end[1] - start[1]
    length: float = math.hypot(dx, dy)
    normal: Point = (dy / length, -dx / length)
    middle: Point = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    # The middle of a quadratic curve is half as far out as its control point.
    control: Point = along(middle, normal, 2 * offset)
    element: str = f'<path class="mhg-edge" d="M{pair(start)}Q{pair(control)} {pair(end)}"/>'
    return Shape(element, *box([start, along(middle, normal, offset), end], LINE_WIDTH))


class Drawing(NamedTuple):
    """The shapes of one edge, and where a label of it goes."""

    regions: list[Shape]
    lines: list[Shape]
    marks: list[Shape]
    anchor: Point


def reserve(used: dict[frozenset, float], key: frozenset, least: float, step: float) -> float:
    """Return a size for a loop or a region that no other one with the same key has.

    Args:
        used: the largest size taken so far for each key, which this function updates.
        key: the vertices that the shape goes around.
        least: the smallest size that the shape may have.
        step: how much larger than the largest one so far the shape has to be.
    """
    size: float = max(least, used.get(key, least - step) + step)
    used[key] = size
    return size


def single_vertex_shapes(
    e: Edge[V],
    copies: int,
    places: dict[V, tuple[Point, float]],
    used: dict[frozenset, float],
) -> Drawing:
    """Return the shapes of an edge ``a`` or ``aa``, which occurs ``copies`` times."""
    v: V = next(iter(e))
    at: Point
    angle: float
    at, angle = places[v]
    # A loop for `a` is tinted, like every edge that is not of two vertices. The loop for
    # `aa` is a line.
    single: bool = sum(e.values()) == 1
    css: str = "mhg-region" if single else "mhg-edge"
    least: float = LOOP_RADIUS + extra_radius(v)
    sizes: list[float] = [
        reserve(used, frozenset([v]), least, LOOP_STEP) for _ in range(copies)
    ]
    loops: list[Shape] = [loop(at, angle, size, css) for size in sizes]
    anchor: Point = along(at, unit(angle), 2 * sizes[-1]) if sizes else at
    return Drawing(loops if single else [], [] if single else loops, [], anchor)


def collapsed_loop(
    v: V, extra: int, place: tuple[Point, float], used: dict[frozenset, float]
) -> tuple[Shape, list[Shape], Point]:
    """Return the tinted loop of a vertex that occurs ``extra`` more times in an edge.

    The loop has a small dot for each of those times, spread evenly with the vertex. Also
    return a place on the loop that is free of dots, for a label.
    """
    at: Point
    angle: float
    at, angle = place
    least: float = LOOP_RADIUS + extra_radius(v) + CROWDED_STEP * max(0, extra - 2)
    size: float = reserve(used, frozenset([v]), least, LOOP_STEP)
    center: Point = along(at, unit(angle), size)
    turn: float = 2 * math.pi / (extra + 1)
    marks: list[Shape] = [
        disc(along(center, unit(angle + math.pi + i * turn), size), MARK_RADIUS, "mhg-mark")
        for i in range(1, extra + 1)
    ]
    # The point opposite the vertex has a dot if the vertex occurs an even number of times.
    free: float = angle + (turn / 2 if extra % 2 else 0)
    return loop(at, angle, size, "mhg-region"), marks, along(center, unit(free), size)


def clockwise_sides(
    names: Iterable[V], places: dict[V, tuple[Point, float]]
) -> list[tuple[V, V]]:
    """Return the sides of the region around vertices, each from its first end clockwise."""
    around: list[V] = sorted(names, key=lambda v: places[v][1])
    return list(zip(around, around[1:] + around[:1], strict=True))


def side_middle(
    names: list[V], others: list[Edge[V]], places: dict[V, tuple[Point, float]], padding: float
) -> Point:
    """Return the middle of a side of a region, on its outline.

    Take a side that no other region runs along, if there is one.

    Args:
        names: the vertices of the region, in clockwise order.
        others: the other edges of three or more vertices, counted with repeats.
        places: the place and direction of each vertex.
        padding: how far the region reaches from its vertices.
    """
    around: list[tuple[V, V]] = clockwise_sides(names, places)
    # A side has a direction: a region on two vertices has a side on each side of its middle.
    taken: set[tuple[V, V]] = {
        side for other in others for side in clockwise_sides(other, places)
    }
    free: list[tuple[V, V]] = [side for side in around if side not in taken]
    u: V
    w: V
    u, w = (free or around)[0]
    first: Point = places[u][0]
    second: Point = places[w][0]
    dx: float = second[0] - first[0]
    dy: float = second[1] - first[1]
    length: float = math.hypot(dx, dy)
    middle: Point = ((first[0] + second[0]) / 2, (first[1] + second[1]) / 2)
    return along(middle, (dy / length, -dx / length), padding)


def edge_shapes(
    e: Edge[V],
    copies: int,
    others: list[Edge[V]],
    places: dict[V, tuple[Point, float]],
    used: dict[frozenset, float],
) -> Drawing:
    """Return the shapes of one edge that occurs ``copies`` times.

    Args:
        e: the edge.
        copies: how many times to draw it.
        others: the other edges of three or more vertices, counted with repeats.
        places: the place and direction of each vertex.
        used: the sizes of the loops and regions drawn so far, as `reserve` keeps them.
    """
    names: list[V] = sorted(e, key=lambda v: places[v][1])
    total: int = sum(e.values())
    if total <= 2 and len(names) == 1:
        return single_vertex_shapes(e, copies, places, used)
    if total == 2:
        start: Point = places[sorted(e)[0]][0]
        end: Point = places[sorted(e)[1]][0]
        offsets: list[float] = [EDGE_GAP * (i - (copies - 1) / 2) for i in range(copies)]
        anchor: Point = (
            start[0] + BADGE_PLACE * (end[0] - start[0]),
            start[1] + BADGE_PLACE * (end[1] - start[1]),
        )
        return Drawing([], [line(start, end, offset) for offset in offsets], [], anchor)
    regions: list[Shape] = []
    marks: list[Shape] = []
    anchor = (0.0, 0.0)
    if len(names) > 1:
        corners: list[Point] = [places[v][0] for v in names]
        least: float = PADDING + max(map(extra_radius, names))
        paddings: list[float] = [
            reserve(used, frozenset(names), least, PADDING_STEP) for _ in range(copies)
        ]
        regions = [region(corners, padding) for padding in paddings]
        anchor = side_middle(names, others, places, paddings[-1])
    for v in names:
        for _ in range(copies if e[v] > 1 else 0):
            tinted: Shape
            new_marks: list[Shape]
            free: Point
            tinted, new_marks, free = collapsed_loop(v, e[v] - 1, places[v], used)
            regions.append(tinted)
            marks += new_marks
            if len(names) == 1:
                anchor = free
    return Drawing(regions, [], marks, anchor)


def outlines(word: str, at: Point, scale: float, fill: str) -> str:
    """Return characters that have glyphs as paths, centered on ``at``."""
    known: dict[str, list] = glyphs()
    drawn: list[list] = [known[character] for character in word]
    width: float = sum(g[0] for g in drawn)
    height: float = max(g[1] for g in drawn)
    depth: float = max(g[2] for g in drawn)
    baseline: float = at[1] + (height - depth) * scale / 2
    left: float = at[0] - width * scale / 2
    paths: list[str] = []
    for advance, _, _, outline in drawn:
        # TeX's y axis points up.
        paths.append(
            f'<path {fill} d="{outline}" '
            f'transform="translate({left:.2f} {baseline:.2f}) scale({scale} -{scale})"/>'
        )
        left += advance * scale
    return "".join(paths)


def badge(copies: int, at: Point) -> Shape:
    """Return a label such as ``×4``, which says how often an edge occurs."""
    word: str = f"×{copies}"
    width: float = sum(glyphs()[c][0] for c in word) * BADGE_SCALE + 10
    low: Point = (at[0] - width / 2, at[1] - BADGE_HEIGHT / 2)
    element: str = (
        f'<rect class="mhg-badge" x="{number(low[0])}" y="{number(low[1])}" '
        f'width="{number(width)}" height="{number(BADGE_HEIGHT)}" '
        f'rx="{number(BADGE_HEIGHT / 2)}" fill="{LIGHT["surface"]}" stroke="{LIGHT["line"]}"/>'
    ) + outlines(word, at, BADGE_SCALE, f'class="mhg-count" fill="{LIGHT["line"]}"')
    return Shape(element, low, (low[0] + width, low[1] + BADGE_HEIGHT))


def label(name: str, at: Point) -> str:
    """Return the name of a vertex, centered on it."""
    known: dict[str, list] = glyphs()
    if any(character not in known for character in name):
        return (
            f'<text class="mhg-name" fill="{LIGHT["label"]}" '
            f'x="{number(at[0])}" y="{number(at[1])}" '
            f'text-anchor="middle" dominant-baseline="central">{printable(name)}</text>'
        )
    return outlines(name, at, GLYPH_SCALE, f'class="mhg-name" fill="{LIGHT["label"]}"')


def vertex_shape(v: V, at: Point) -> Shape:
    """Return the dot of a vertex and its name."""
    dot: Shape = disc(at, dot_radius(v), "mhg-vertex")
    return Shape(dot.element + label(str(v), at), dot.low, dot.high)


# List of edges
# =============
class Term(NamedTuple):
    """One edge in the list under a picture: its name, and its exponent if it has one."""

    base: str
    exponent: str


def terms(g: Graph[V]) -> list[Term]:
    """Return each edge of a graph once, with the number of copies as its exponent."""
    found: list[Term] = []
    for e, copies in Counter(sorted_edges(g)).items():
        name: str = str(e)
        if copies == 1:
            found.append(Term(name, ""))
            continue
        # The name of an edge of numbers, such as `(1,2)`, already has parentheses.
        base: str = name if isinstance(next(iter(e)), int) else f"({name})"
        found.append(Term(base, str(copies)))
    return found


def text_width(word: str, scale: float) -> float:
    """Return the width of a word. A character without a glyph counts as a wide letter."""
    known: dict[str, list] = glyphs()
    return sum(known[c][0] if c in known else 600 for c in word) * scale


def term_width(term: Term) -> float:
    """Return the width of an edge in the list, without the comma after it."""
    return text_width(term.base, LIST_SCALE) + text_width(
        term.exponent, LIST_SCALE * EXPONENT_SCALE
    )


def rows_of_terms(listed: list[Term], width: float) -> list[list[Term]]:
    """Break the list of edges into lines that are at most ``width`` wide, if they can be."""
    comma: float = text_width(",", LIST_SCALE)
    rows: list[list[Term]] = []
    used: float = 0
    for term in listed:
        size: float = term_width(term) + comma
        if rows and used + SPACE + size <= width:
            rows[-1].append(term)
            used += SPACE + size
        else:
            rows.append([term])
            used = size
    return rows


def word_shape(word: str, left: float, baseline: float, scale: float) -> str:
    """Return a word that starts at ``left``: as glyphs if it has them, else as text."""
    known: dict[str, list] = glyphs()
    fill: str = f'fill="{LIGHT["line"]}"'
    if any(character not in known for character in word):
        return (
            f'<text class="mhg-list" {fill} x="{number(left)}" y="{number(baseline)}" '
            f'font-size="{number(1000 * scale)}" '
            f'textLength="{number(text_width(word, scale))}" '
            f'lengthAdjust="spacingAndGlyphs">{printable(word)}</text>'
        )
    paths: list[str] = []
    for character in word:
        advance: float
        outline: str
        advance, _, _, outline = known[character]
        # TeX's y axis points up.
        paths.append(
            f'<path class="mhg-list" {fill} d="{outline}" '
            f'transform="translate({left:.2f} {baseline:.2f}) scale({scale} -{scale})"/>'
        )
        left += advance * scale
    return "".join(paths)


def edge_list(g: Graph[V], low: Point, high: Point) -> Shape:
    """Return the list of edges, centered under the box from ``low`` to ``high``."""
    listed: list[Term] = terms(g)
    rows: list[list[Term]] = rows_of_terms(listed, max(high[0] - low[0], LIST_WIDTH))
    comma: float = text_width(",", LIST_SCALE)
    center: float = (low[0] + high[0]) / 2
    parts: list[str] = []
    widest: float = 0
    remaining: int = len(listed)
    for i, row in enumerate(rows):
        baseline: float = high[1] + LINE_HEIGHT * (i + 0.8)
        width: float = sum(map(term_width, row)) + SPACE * (len(row) - 1)
        # Every edge but the last one of the list has a comma after it.
        width += comma * (len(row) if remaining > len(row) else len(row) - 1)
        widest = max(widest, width)
        left: float = center - width / 2
        for term in row:
            parts.append(word_shape(term.base, left, baseline, LIST_SCALE))
            left += text_width(term.base, LIST_SCALE)
            if term.exponent:
                small: float = LIST_SCALE * EXPONENT_SCALE
                parts.append(word_shape(term.exponent, left, baseline - EXPONENT_RAISE, small))
                left += text_width(term.exponent, small)
            remaining -= 1
            if remaining:
                parts.append(word_shape(",", left, baseline, LIST_SCALE))
                left += comma + SPACE
    written: str = ", ".join(t.base + t.exponent.translate(SUPERSCRIPTS) for t in listed)
    element: str = (
        f'<g class="list" data-edges="{printable(written)}">' + "".join(parts) + "</g>"
    )
    bottom: float = high[1] + LINE_HEIGHT * len(rows)
    return Shape(element, (center - widest / 2, high[1]), (center + widest / 2, bottom))


# Picture
# =======
def style() -> str:
    """Return the style sheet of a plot.

    The colors are CSS variables whose values depend on the reader's color scheme.
    """

    def color(role: str, scheme: dict[str, str]) -> str:
        return f"var(--mhg-{role},{scheme[role]})"

    def rules(scheme: dict[str, str]) -> str:
        return (
            f".mhg .mhg-surface{{fill:{color('surface', scheme)}}}"
            f".mhg .mhg-region{{fill:{color('tint', scheme)};stroke:{color('line', scheme)}}}"
            f".mhg .mhg-edge{{stroke:{color('line', scheme)}}}"
            f".mhg .mhg-vertex,.mhg .mhg-mark{{fill:{color('vertex', scheme)}}}"
            f".mhg .mhg-name{{fill:{color('label', scheme)}}}"
            f".mhg .mhg-badge{{fill:{color('surface', scheme)};"
            f"stroke:{color('line', scheme)}}}"
            f".mhg .mhg-count,.mhg .mhg-list{{fill:{color('line', scheme)}}}"
        )

    return f"<style>{rules(LIGHT)}@media (prefers-color-scheme:dark){{{rules(DARK)}}}</style>"


def group(css: str, shapes: list[Shape], **attributes: str) -> str:
    """Wrap shapes in a group. Its attributes are for viewers that ignore the style sheet."""
    text: str = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attributes.items())
    return f'<g class="{css}"{text}>' + "".join(s.element for s in shapes) + "</g>"


def plot(g: Graph[V], *, repeats: Repeats = Repeats.SEPARATE) -> Plot:
    """Draw a graph, with its edges listed under the picture.

    Args:
        g: the graph.
        repeats: how to draw an edge that occurs more than once.

    Returns:
        The picture, which a notebook shows by itself.
    """
    places: dict[V, tuple[Point, float]] = layout(g)
    counts: Counter[Edge[V]] = Counter(sorted_edges(g))
    occurrences: Counter[V] = Counter(v for e in counts for v in e)
    used: dict[frozenset, float] = {}
    regions: list[Shape] = []
    lines: list[Shape] = []
    marks: list[Shape] = []
    badges: list[Shape] = []
    for e, copies in counts.items():
        drawn: int = 1 if repeats is Repeats.LABELED else copies
        # The dot of a vertex stands for one `a`, unless the vertex is in another edge. A
        # label needs a loop to count, so a labeled `a` keeps its loop.
        labeled: bool = repeats is Repeats.LABELED and copies > 1
        if sum(e.values()) == 1 and occurrences[next(iter(e))] == 1 and not labeled:
            drawn -= 1
        others: list[Edge[V]] = [f for f in counts if f != e and sum(f.values()) > 2]
        drawing: Drawing = edge_shapes(e, drawn, others, places, used)
        regions += drawing.regions
        lines += drawing.lines
        marks += drawing.marks
        if labeled:
            badges.append(badge(copies, drawing.anchor))
    dots: list[Shape] = [vertex_shape(v, places[v][0]) for v in sorted(places)]
    shapes: list[Shape] = regions + lines + marks + dots + badges
    low: Point
    high: Point
    low, high = box([p for s in shapes for p in (s.low, s.high)], 0)
    listing: Shape = edge_list(g, low, high)
    low, high = box([low, high, listing.low, listing.high], MARGIN)
    width: str = number(high[0] - low[0])
    height: str = number(high[1] - low[1])
    title: str = printable(f"The graph {g}")
    # Tinted regions are see-through, so that a region under another one still shows.
    body: str = "".join(
        [
            f"<title>{title}</title>",
            style(),
            f'<rect class="mhg-surface" x="{number(low[0])}" y="{number(low[1])}" '
            f'width="{width}" height="{height}" rx="8" fill="{LIGHT["surface"]}"/>',
            group(
                "regions",
                [
                    s._replace(
                        element=s.element.replace(
                            "/>",
                            f' fill="{LIGHT["tint"]}" fill-opacity="0.6" '
                            f'stroke="{LIGHT["line"]}" stroke-width="{LINE_WIDTH}"/>',
                        )
                    )
                    for s in regions
                ],
            ),
            group(
                "edges",
                lines,
                fill="none",
                stroke=LIGHT["line"],
                stroke_width=str(LINE_WIDTH),
            ),
            group("marks", marks, fill=LIGHT["vertex"]),
            group("vertices", dots, fill=LIGHT["vertex"]),
            group("badges", badges),
            listing.element,
        ]
    )
    return Plot(
        f'<svg xmlns="http://www.w3.org/2000/svg" class="mhg" role="img" width="{width}" '
        f'height="{height}" viewBox="{pair(low)} {width} {height}">{body}</svg>\n'
    )
