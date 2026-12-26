import re
import runpy
from collections.abc import Callable
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

ROOT: Path = Path(__file__).resolve().parents[1]
SCRIPT: dict[str, Callable[..., str]] = runpy.run_path(str(ROOT / "scripts/changelog.py"))
release: Callable[..., str] = SCRIPT["release"]
INTRO: str = "# Changelog\n\nAbout.\n\n"
OLD: str = "## 0.1.0 (2026-01-01)\n\n- Old.\n"
entry_lists: st.SearchStrategy[list[str]] = st.lists(
    st.sampled_from(["- A.", "- B.", "### C"])
)


def test_entries_move_under_the_version() -> None:
    assert release(f"{INTRO}## Unreleased\n\n- New.\n\n{OLD}", "0.1.1", "2026-02-01") == (
        f"{INTRO}## Unreleased\n\n## 0.1.1 (2026-02-01)\n\n- New.\n\n{OLD}"
    )


def test_a_release_without_entries_says_so() -> None:
    released: str = release(f"{INTRO}## Unreleased\n\n{OLD}", "0.1.1", "2026-02-01")
    assert "## 0.1.1 (2026-02-01)\n\n- No changes to the library.\n\n" in released


def test_entries_join_a_version_whose_release_failed() -> None:
    assert release(f"{INTRO}## Unreleased\n\n- New.\n\n{OLD}", "0.1.0", "2026-02-01") == (
        f"{INTRO}## Unreleased\n\n## 0.1.0 (2026-01-01)\n\n- New.\n\n- Old.\n"
    )


@given(entry_lists)
def test_releasing_a_version_again_changes_nothing(entries: list[str]) -> None:
    changelog: str = "\n\n".join([INTRO.strip(), "## Unreleased", *entries, OLD])
    once: str = release(changelog, "0.1.1", "2026-02-01")
    assert release(once, "0.1.1", "2026-02-02") == once
    assert all(entry in once for entry in entries)


@pytest.mark.parametrize(
    "changelog", ["", INTRO, INTRO + OLD, f"{INTRO}{OLD}\n## Unreleased\n"]
)
def test_unreleased_must_come_first(changelog: str) -> None:
    with pytest.raises(ValueError, match="Unreleased"):
        release(changelog, "0.1.1", "2026-02-01")


def test_the_real_changelog_can_be_released() -> None:
    changelog: str = (ROOT / "CHANGELOG.md").read_text()
    released: str = release(changelog, "999.0.0", "2026-02-01")
    assert re.findall("^## 999.0.0 ", released, re.MULTILINE)


def test_main_rewrites_the_file(tmp_path: Path) -> None:
    path: Path = tmp_path / "CHANGELOG.md"
    changelog: str = f"{INTRO}## Unreleased\n\n- New.\n\n{OLD}"
    path.write_text(changelog)
    SCRIPT["main"]("0.1.1", "2026-02-01", path=path)
    assert path.read_text() == release(changelog, "0.1.1", "2026-02-01")
