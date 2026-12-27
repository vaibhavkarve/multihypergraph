"""Draw the figures of the docs' user guide as SVG files, next to this script.

Run it with ``just figures``. The guide includes the SVG files inline, so the figures take
their fonts from the site and their colors from ``docs/stylesheets/figures.css``, in light
and in dark mode.

Every figure is 400 units wide, about the width of a phone. So text of 13.5 units is
still about 12 pixels tall there, and larger on a computer.
"""

import json
from collections.abc import Callable
from pathlib import Path
from typing import TypeAlias

from multihypergraph.objects import graph
from multihypergraph.plotting import Repeats, plot

HERE: Path = Path(__file__).resolve().parent
WIDTH: int = 400
RADIUS: int = 13
Point: TypeAlias = tuple[float, float]

# Vertices are drawn with the glyphs that MathJax uses for math, as outlines.
GLYPHS: dict[str, tuple[int, str]] = {
    symbol: (width, outline)
    for symbol, (width, outline) in json.loads((HERE / "tex-glyphs.json").read_text())[
        "italic"
    ].items()
}


# Building Blocks
# ===============
def svg(height: int, label: str, *parts: str) -> str:
    """Wrap SVG elements in an ``<svg>`` with a description for screen readers."""
    body: str = "\n".join(parts)
    return (
        f'<svg viewBox="0 0 {WIDTH} {height}" role="img" aria-label="{label}" '
        f'xmlns="http://www.w3.org/2000/svg">\n{body}\n</svg>\n'
    )


def text(x: float, y: float, words: str, css: str = "", anchor: str = "middle") -> str:
    """Draw a line of text that is centered vertically on ``y``."""
    return f'<text x="{x:g}" y="{y + 5:g}" text-anchor="{anchor}" class="{css}">{words}</text>'


def vertex(at: Point, name: str, css: str = "blue") -> str:
    """Draw a vertex: a filled circle with its name in TeX's font."""
    width: int
    outline: str
    width, outline = GLYPHS[name]
    scale: float = 0.018
    left: float = at[0] - width * scale / 2
    # These letters are 442 units tall, except b, which is 694. TeX's y axis points up.
    baseline: float = at[1] + (694 if name == "b" else 442) * scale / 2
    return (
        f'<circle cx="{at[0]:g}" cy="{at[1]:g}" r="{RADIUS}" class="{css}"/>'
        f'<path d="{outline}" class="on" '
        f'transform="translate({left:.1f} {baseline:.1f}) scale({scale:g} -{scale:g})"/>'
    )


def line(start: Point, end: Point, css: str = "link", bend: float = 0) -> str:
    """Draw an edge between two vertices, which bends away from a straight line."""
    middle: Point = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 2 * bend)
    return (
        f'<path d="M{start[0]:g} {start[1]:g} Q{middle[0]:g} {middle[1]:g} '
        f'{end[0]:g} {end[1]:g}" class="{css}"/>'
    )


def loop(at: Point, css: str = "link") -> str:
    """Draw a loop above a vertex."""
    x: float
    y: float
    x, y = at
    return (
        f'<path d="M{x:g} {y:g} C{x - 34:g} {y - 46:g} {x + 34:g} {y - 46:g} '
        f'{x:g} {y:g}" class="{css}"/>'
    )


def region(*corners: Point) -> str:
    """Draw an edge as a region around its vertices."""
    outline: str = " L".join(f"{x:g} {y:g}" for x, y in corners)
    # A wide border in the same shape makes the corners round.
    return (
        f'<path d="M{outline} Z" class="region-edge"/><path d="M{outline} Z" class="region"/>'
    )


# Figures
# =======
def kinds_of_edges() -> str:
    """Draw one example of each kind of edge, with its string."""

    def panel(x: float, top: int, name: str, string: str, *drawing: str) -> str:
        return (
            "".join(drawing)
            + text(x, top + 110, name, "bold")
            + text(x, top + 132, string, "code muted")
        )

    a: Point
    b: Point
    c: Point
    left: float = 66
    middle: float = 200
    right: float = 334
    low: int = 158
    a, b, c = (right - 28, 72), (right + 28, 72), (right, 28)
    return svg(
        304,
        "Six small graphs: a vertex a, an edge ab, a multi-edge ab,ab, a hyper-edge abc, "
        "a loop aa, and a collapsed edge aab.",
        panel(left, 0, "Vertex", "a", vertex((left, 50), "a")),
        panel(
            middle,
            0,
            "Edge",
            "ab",
            line((middle - 30, 50), (middle + 30, 50)),
            vertex((middle - 30, 50), "a"),
            vertex((middle + 30, 50), "b"),
        ),
        panel(
            right,
            0,
            "Hyper-edge",
            "abc",
            region(a, b, c),
            vertex(a, "a"),
            vertex(b, "b"),
            vertex(c, "c"),
        ),
        panel(
            left,
            low,
            "Multi-edge",
            "ab,ab",
            line((left - 30, low + 50), (left + 30, low + 50), bend=-17),
            line((left - 30, low + 50), (left + 30, low + 50), bend=17),
            vertex((left - 30, low + 50), "a"),
            vertex((left + 30, low + 50), "b"),
        ),
        panel(
            middle,
            low,
            "Loop",
            "aa",
            loop((middle, low + 58)),
            vertex((middle, low + 58), "a"),
        ),
        panel(
            right,
            low,
            "Collapsed edge",
            "aab",
            region((right - 28, low + 30), (right - 28, low + 66), (right + 28, low + 48)),
            vertex((right - 28, low + 32), "a"),
            vertex((right - 28, low + 64), "a"),
            vertex((right + 28, low + 48), "b"),
        ),
    )


def subgraph() -> str:
    """Show the morphism that finds a small graph in a larger one."""
    top: int = 58
    bottom: int = 172
    columns: list[float] = [130, 205, 280, 355]
    small: list[Point] = [(x, top) for x in columns[:3]]
    large: list[Point] = [(x, bottom) for x in columns]
    return svg(
        196,
        "The graph aa,ab,bc above the graph xx,xy,yz,zw. Arrows send a to x, b to y and "
        "c to z. The edge zw is not used.",
        text(8, top, "aa,ab,bc", "code", "start"),
        text(8, bottom, "xx,xy,yz,zw", "code", "start"),
        loop(small[0]),
        line(small[0], small[1]),
        line(small[1], small[2]),
        loop(large[0], "link-match"),
        line(large[0], large[1], "link-match"),
        line(large[1], large[2], "link-match"),
        line(large[2], large[3]),
        *[
            line((x, top + 18), (x, bottom - 56 if i == 0 else bottom - 26), "map")
            + f'<path d="M{x - 5:g} {end - 9:g} L{x + 5:g} {end - 9:g} L{x:g} {end:g} Z" '
            'class="head"/>'
            for i, x in enumerate(columns[:3])
            for end in [bottom - 46 if i == 0 else bottom - 18]
        ],
        *[vertex(at, name) for at, name in zip(small, "abc", strict=True)],
        *[vertex(at, name, "orange") for at, name in zip(large[:3], "xyz", strict=True)],
        vertex(large[3], "w", "neutral"),
    )


def plotted() -> str:
    """Draw a graph as `multihypergraph.plotting.plot` does."""
    return plot(graph("abc,ab,ab,ac,cc")).svg


def plotted_labeled() -> str:
    """Draw the same graph with its repeated edges labeled."""
    return plot(graph("abc,ab,ab,ac,cc"), repeats=Repeats.LABELED).svg


FIGURES: dict[str, Callable[[], str]] = {
    "kinds-of-edges": kinds_of_edges,
    "subgraph": subgraph,
    "plot": plotted,
    "plot-labeled": plotted_labeled,
}
"""The function that draws each figure, by file name."""


def main(folder: Path = HERE) -> None:
    """Write every figure to ``folder``."""
    for name, draw in FIGURES.items():
        (folder / f"{name}.svg").write_text(draw())


if __name__ == "__main__":
    main()
