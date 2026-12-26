"""Move the unreleased entries of CHANGELOG.md under the version that releases them.

The Release workflow runs it as ``python scripts/changelog.py VERSION DATE``.
"""

import sys
from pathlib import Path

CHANGELOG: Path = Path(__file__).resolve().parents[1] / "CHANGELOG.md"
UNRELEASED: str = "## Unreleased"
NO_ENTRIES: str = "- No changes to the library."


def release(changelog: str, version: str, date: str) -> str:
    """Return the changelog with its unreleased entries under ``version``.

    If the version already has a section, because an earlier release of it failed, then
    the entries go to the top of that section.
    """
    intro: str
    sections: list[str]
    # The leading newline lets a heading on the first line count as a heading too.
    intro, *sections = f"\n{changelog.strip()}".split("\n## ")
    if not sections or sections[0].partition("\n")[0] != UNRELEASED.removeprefix("## "):
        raise ValueError(f"The first section of the changelog is not {UNRELEASED!r}.")
    entries: str = sections[0].partition("\n")[2].strip()
    older: list[str] = sections[1:]

    if older and older[0].split()[0] == version:
        heading: str
        released: str
        heading, _, released = older[0].partition("\n")
        entries = "\n\n".join(filter(None, [entries, released.strip()]))
        older = older[1:]
    else:
        heading = f"{version} ({date})"
        entries = entries or NO_ENTRIES

    parts: list[str] = [
        intro.strip(),
        UNRELEASED,
        f"## {heading}",
        entries,
        *[f"## {section.strip()}" for section in older],
    ]
    return "\n\n".join(filter(None, parts)) + "\n"


def main(version: str, date: str, *, path: Path = CHANGELOG) -> None:
    """Release ``version`` in the changelog file at ``path``."""
    path.write_text(release(path.read_text(), version, date))


if __name__ == "__main__":
    main(*sys.argv[1:])
