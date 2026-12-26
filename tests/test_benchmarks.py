import json
import re
import runpy
from collections.abc import Callable
from pathlib import Path

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

BENCHMARKS: Path = Path(__file__).resolve().parents[1] / "benchmarks"
SCRIPT: dict[str, Callable[..., object]] = runpy.run_path(str(BENCHMARKS / "compare.py"))
times: st.SearchStrategy[float] = st.floats(1e-9, 1e3)
results: st.SearchStrategy[dict[str, float]] = st.dictionaries(
    st.sampled_from(["f.py::a", "f.py::b", "g.py::c"]), times
)


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [(2.0, "2 s"), (1.0, "1 s"), (0.0123, "12.3 ms"), (4.56e-6, "4.56 µs")],
)
def test_format_seconds(seconds: float, expected: str) -> None:
    assert SCRIPT["format_seconds"](seconds) == expected


@given(st.floats(0.01, 100), st.floats(0.01, 1))
def test_verdict_is_symmetric(ratio: float, threshold: float) -> None:
    opposite: dict[object, str] = {"slower": "faster", "faster": "slower", "": ""}
    assume(abs(max(ratio, 1 / ratio) - (1 + threshold)) > 1e-9)
    assert (
        SCRIPT["verdict"](1 / ratio, threshold)
        == (opposite[SCRIPT["verdict"](ratio, threshold)])
    )


@given(results, results)
def test_every_benchmark_has_one_row(base: dict[str, float], head: dict[str, float]) -> None:
    lines: list[str]
    warnings: list[str]
    lines, warnings = SCRIPT["compare"](base, head, 0.2)  # ty: ignore[not-iterable]
    rows: list[str] = [line for line in lines if line.startswith("| `")]
    assert len(rows) == len(base.keys() | head.keys())
    assert sum("| new |" in row for row in rows) == len(head.keys() - base.keys())
    assert sum("| removed |" in row for row in rows) == len(base.keys() - head.keys())
    assert sum("slower" in row for row in rows) == len(warnings)


@pytest.fixture
def files(tmp_path: Path) -> list[str]:
    """The results of a base where ``a`` takes 1 ms, and of a change where it takes 2 ms."""
    paths: list[Path] = [tmp_path / "base.json", tmp_path / "head.json"]
    for path, seconds in zip(paths, [1e-3, 2e-3], strict=True):
        benchmark: dict[str, object] = {"fullname": "f.py::a", "stats": {"min": seconds}}
        path.write_text(json.dumps({"benchmarks": [benchmark]}))
    return [str(path) for path in paths]


def test_main_prints_the_report(files: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    SCRIPT["main"](files)
    printed: str = capsys.readouterr().out
    assert "| `a` | 1 ms | 2 ms | 2.00x | :red_circle: slower |" in printed
    assert "::warning" not in printed


def test_main_ignores_changes_below_the_threshold(
    files: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    SCRIPT["main"]([*files, "--threshold", "1.5"])
    assert "0 slower and 0 faster by more than 150%" in capsys.readouterr().out


def test_main_reports_to_github(
    files: list[str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    summary: Path = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    SCRIPT["main"]([*files, "--github"])
    assert re.search(r"^::warning .*a is 2\.00x slower$", capsys.readouterr().out, re.M)
    assert summary.read_text().startswith("## Benchmarks")


def test_header_shows_the_hash_seed(monkeypatch: pytest.MonkeyPatch) -> None:
    header: Callable[[], list[str]] = runpy.run_path(str(BENCHMARKS / "conftest.py"))[
        "pytest_report_header"
    ]
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    assert header()[-1] == "PYTHONHASHSEED=0"
