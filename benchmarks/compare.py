"""Compare two pytest-benchmark JSON files and report the changes as Markdown.

Usage::

    python benchmarks/compare.py BASE.json HEAD.json [--threshold 0.2] [--github]

``just bench-compare`` runs both sides and calls this script.

Each benchmark is compared by its fastest round (``min``), which is the statistic
least affected by other work on a shared machine. A benchmark counts as a
regression or an improvement only when it changes by more than ``--threshold``;
smaller changes are treated as noise. The script always exits with status 0, so
it reports changes without failing a build.
"""

import argparse
import json
import os
from collections.abc import Sequence
from pathlib import Path
from typing import TypedDict


class Benchmark(TypedDict):
    """The part of a benchmark's results that this script reads."""

    fullname: str
    stats: dict[str, float]


def load_minimums(path: Path) -> dict[str, float]:
    """Read a pytest-benchmark JSON file.

    Args:
       path: a file written by ``pytest --benchmark-json``.

    Return:
       A dict from each benchmark's full name to its fastest time in seconds.

    """
    benchmarks: list[Benchmark] = json.loads(path.read_text())["benchmarks"]
    return {bench["fullname"]: bench["stats"]["min"] for bench in benchmarks}


def format_seconds(seconds: float) -> str:
    """Format a duration with a unit that keeps three significant figures.

    Args:
       seconds: the duration.

    Return:
       The duration in s, ms or µs, such as ``"12.3 ms"``.

    """
    for unit, scale in (("s", 1.0), ("ms", 1e-3)):
        if seconds >= scale:
            return f"{seconds / scale:.3g} {unit}"
    return f"{seconds / 1e-6:.3g} µs"


def verdict(ratio: float, threshold: float) -> str:
    """Classify the change from base to head.

    Args:
       ratio: head time divided by base time.
       threshold: the relative change below which a difference is noise.

    Return:
       ``"slower"``, ``"faster"`` or ``""`` (no significant change).

    """
    if ratio > 1 + threshold:
        return "slower"
    if ratio < 1 / (1 + threshold):
        return "faster"
    return ""


def compare(
    base: dict[str, float], head: dict[str, float], threshold: float
) -> tuple[list[str], list[str]]:
    """Build the Markdown report.

    Args:
       base: fastest times on the base branch.
       head: fastest times with the change applied.
       threshold: the relative change below which a difference is noise.

    Return:
       The lines of a Markdown report (a summary, then a table of every benchmark), and
       one warning line per benchmark that got slower.

    """
    rows: list[str] = []
    slower: list[str] = []
    faster: list[str] = []
    warnings: list[str] = []
    mark: dict[str, str] = {
        "slower": ":red_circle: slower",
        "faster": ":green_circle: faster",
    }
    for name in sorted(base.keys() | head.keys()):
        short: str = name.split("::", 1)[-1]
        if name not in head:
            rows.append(f"| `{short}` | {format_seconds(base[name])} | removed | | |")
            continue
        if name not in base:
            rows.append(f"| `{short}` | new | {format_seconds(head[name])} | | |")
            continue
        ratio: float = head[name] / base[name]
        change: str = verdict(ratio, threshold)
        if change == "slower":
            slower.append(short)
            warnings.append(
                f"::warning title=Benchmark regression::{short} is {ratio:.2f}x slower"
            )
        elif change == "faster":
            faster.append(short)
        rows.append(
            f"| `{short}` | {format_seconds(base[name])} | {format_seconds(head[name])} "
            f"| {ratio:.2f}x | {mark.get(change, '')} |"
        )

    summary: list[str] = [
        "## Benchmarks",
        "",
        f"{len(slower)} slower and {len(faster)} faster by more than "
        f"{threshold:.0%}, comparing the fastest round of each benchmark.",
        "",
    ]
    table: list[str] = [
        "| Benchmark | Base | Head | Head / base | |",
        "| --- | ---: | ---: | ---: | --- |",
        *rows,
    ]
    return summary + table, warnings


def main(arguments: Sequence[str] | None = None) -> None:
    """Parse the arguments, by default those of the command line, and print the report."""
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0]
    )
    parser.add_argument("base", type=Path, help="pytest-benchmark JSON of the base branch")
    parser.add_argument("head", type=Path, help="pytest-benchmark JSON of the change")
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.2,
        help="relative change below which a difference is noise (default: 0.2)",
    )
    parser.add_argument(
        "--github",
        action="store_true",
        help="in GitHub Actions: append the report to the job summary and print a "
        "warning for every regression",
    )
    args: argparse.Namespace = parser.parse_args(arguments)

    base: dict[str, float] = load_minimums(args.base)
    head: dict[str, float] = load_minimums(args.head)
    lines: list[str]
    warnings: list[str]
    lines, warnings = compare(base, head, args.threshold)
    report: str = "\n".join(lines) + "\n"
    print(report)
    if args.github:
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as summary_file:
            summary_file.write(report)
        for warning in warnings:
            print(warning)


if __name__ == "__main__":
    main()
