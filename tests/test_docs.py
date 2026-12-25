"""Run the Python examples of the README and the docs, so they can't drift from the code.

A ``python`` block is executed. A ``pycon`` block is run as a doctest, so its output is
checked too. The blocks of one page share a namespace and run in order.
"""

import doctest
import re
import runpy
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.test_variable_annotations import unannotated_variables

ROOT: Path = Path(__file__).resolve().parents[1]
DOCS: Path = ROOT / "docs"
PAGES: list[str] = ["README.md", "docs/user-guide.md"]
CODE_BLOCK: re.Pattern[str] = re.compile(
    r"^```(python|pycon)\n(.*?)^```$", re.DOTALL | re.MULTILINE
)


def code_blocks(page: str) -> list[tuple[str, str]]:
    """The ``(language, source)`` of each Python block of a page, in order."""
    return CODE_BLOCK.findall((ROOT / page).read_text())


def run_doctest(source: str, namespace: dict[str, object], name: str) -> None:
    """Run a ``pycon`` block in ``namespace``, and fail if its output differs."""
    test: doctest.DocTest = doctest.DocTestParser().get_doctest(
        source, namespace, name, None, None
    )
    report: list[str] = []
    result: doctest.TestResults = doctest.DocTestRunner(verbose=False).run(
        test, out=report.append, clear_globs=False
    )
    assert result.attempted, f"{name} has no >>> lines"
    assert not result.failed, "".join(report)
    namespace.update(test.globs)  # `get_doctest` runs in a copy of the namespace.


@pytest.mark.parametrize("page", PAGES)
def test_page_examples_run(page: str) -> None:
    blocks: list[tuple[str, str]] = code_blocks(page)
    assert blocks
    namespace: dict[str, object] = {"__name__": page}
    for number, (language, block) in enumerate(blocks, start=1):
        # A pseudo-filename: the block's line numbers don't match the page's, so tools
        # that read source (Hypothesis does) must not look in the page itself.
        name: str = f"<{page}, example {number}>"
        if language == "pycon":
            run_doctest(block, namespace, name)
        else:
            exec(compile(block, name, "exec"), namespace)


@pytest.mark.parametrize("page", PAGES)
def test_page_variables_are_annotated(page: str) -> None:
    # One module per page, since a name needs its annotation only once.
    parser: doctest.DocTestParser = doctest.DocTestParser()
    source: str = "\n".join(
        block
        if language == "python"
        else "".join(example.source for example in parser.get_examples(block))
        for language, block in code_blocks(page)
    )
    assert not unannotated_variables(source)


def test_figures_are_up_to_date() -> None:
    folder: Path = DOCS / "assets" / "figures"
    figures: dict[str, Callable[[], str]] = runpy.run_path(str(folder / "generate.py"))[
        "FIGURES"
    ]
    assert {path.stem for path in folder.glob("*.svg")} == set(figures)
    for name, draw in figures.items():
        assert (folder / f"{name}.svg").read_text() == draw(), "run `just figures`"


def luminance(colour: str) -> float:
    """The relative luminance of a ``#rrggbb`` colour, as WCAG defines it."""
    channels: list[float] = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    red: float
    green: float
    blue: float
    red, green, blue = (
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(colour1: str, colour2: str) -> float:
    """The WCAG contrast ratio of two colours, from 1 to 21."""
    dark: float
    light: float
    dark, light = sorted([luminance(colour1), luminance(colour2)])
    return (light + 0.05) / (dark + 0.05)


@pytest.mark.parametrize("selector", [":root", '[data-md-color-scheme="slate"]'])
def test_figure_colours_have_enough_contrast(selector: str) -> None:
    css: str = (DOCS / "stylesheets" / "figures.css").read_text()
    block: str = css[css.index(f"{selector} {{") :].split("}")[0]
    colour: dict[str, str] = dict(re.findall(r"--fig-([\w-]+): (#\w{6});", block))
    fills: list[str] = ["blue", "orange", "muted"]
    text_pairs: list[tuple[str, str]] = [
        ("ink", "surface"),
        ("muted", "surface"),
        *[("on", fill) for fill in fills],
    ]
    shape_pairs: list[tuple[str, str]] = [
        *[(mark, "surface") for mark in [*fills, "edge"]],
        *[(mark, "node") for mark in ["blue", "edge"]],
    ]
    for pairs, minimum in ((text_pairs, 4.5), (shape_pairs, 3.0)):
        for front, back in pairs:
            assert contrast(colour[front], colour[back]) >= minimum, (front, back)


def test_doctest_failures_are_reported() -> None:
    with pytest.raises(AssertionError, match="Expected"):
        run_doctest(">>> 1 + 1\n3\n", {}, "<wrong output>")
