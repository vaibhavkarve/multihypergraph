# Agent instructions

How to work on `multihypergraph`. These rules apply to every change, whoever or
whatever makes it.

## Workflow

- One pull request per change.
- After every change, run these three in this order, and fix each before moving on:

  ```shell
  just lint       # ruff check (docstring and annotation rules), ruff format --check,
                  # and the variable-annotation check
  just typecheck  # ty only
  just test       # pytest on Python 3.11 and 3.14, fails below 100% coverage
  ```

  Keep `lint` and `typecheck` as separate recipes. If `just` is missing, install
  it with `uv tool install rust-just`. `just fmt` applies ruff's fixes and
  formatting.
- Test only the oldest and newest supported Python versions (3.11 and 3.14),
  locally and in CI.
- To run a subset of tests, pass `--no-cov`, for example
  `uv run pytest tests/test_objects.py --no-cov`.
- For a change that may affect speed, run `just bench-compare` and put its table in
  the pull request. Add a benchmark to `benchmarks/` for new code that is likely
  to be slow. See `docs/performance.md`.
- Add an entry to the "Unreleased" section of `CHANGELOG.md` for every change that a user of
  the package can notice, under "Added", "Changed", "Deprecated", "Removed" or "Fixed". The
  release moves the entries under its version, with `scripts/changelog.py`.
- Every merge to `master` releases a new patch version automatically. For a minor
  or major release, run `just bump minor` (or `major`) and merge that PR.

## Code

- Every module, class and function outside `tests/` has a
  Google-style docstring. ruff enforces this for public names only.
- Prefer small functions composed with `map`, `filter` and `itertools` over
  classes, as the README's Principles section describes.
- Avoid boolean blindness: a bare `True` or `False` at a call site must say
  what it means.
  - Every `bool` parameter is keyword-only (after `*`), in public and private
    functions alike, so calls read `f(g, h, injective=False)`, never `f(g, h, False)`.
    ruff's `FBT` rules enforce this. Tests may take positional bools (pytest passes
    parametrized values by name) and may pass them to check that they are refused.
    Add a test that a new public `bool` option is keyword-only.
  - When a value has more than two cases, or a `bool` would hide what it stands
    for, use an `Enum`, a `Literal` or a named type instead.
  - Where the bool is the data itself, such as a truth value being converted,
    silence `FBT001` on that line with a `noqa` that says why.
- Annotate every variable, parameter and return type, everywhere: the library,
  tests, benchmarks and scripts. This is enforced, and ty checks the types:
  - ruff's `ANN` rules require annotated parameters and return types (tests
    return `-> None`), and forbid `Any` in them; use `object` for "anything".
  - `tests/test_variable_annotations.py` (run by `just lint` and
    `just test`) requires every name bound by `=` to be annotated where it is
    first assigned in its scope: `x: int = 1`. For tuple unpacking, declare the
    names first (`head: str` and `rest: list[str]` on their own lines, then
    `head, *rest = ...`). Type aliases use `X: TypeAlias = ...`.
  - Exempt, because Python can't annotate them where they are bound: `for`
    targets, comprehension variables, `with ... as`, `except ... as`, `:=`,
    `match` captures, lambda parameters and `_`. Also exempt: Enum members,
    which must not be annotated, and `NewType`/`TypeVar` definitions.
- `# pragma: no cover` has no effect here. Only `@overload` stubs, which never run, and
  `if __name__ == "__main__":` blocks are excluded from coverage, so keep those to one call.

## Spelling

- Use American spelling in code, comments and docs: "color", "behavior", "center".

## Tests

- Test public behavior and invariants.
- 100% line and branch coverage of all Python code is enforced on every run: the library, the
  tests, the benchmarks, the scripts and the code that draws the figures. New code needs
  a test for every branch.
- Consider a [Hypothesis](https://hypothesis.readthedocs.io/) property first
  for every new test. Use fixed examples only when a property doesn't fit:
  too slow per example, or a fixed table that reads better.
- `tests/conftest.py` has the strategies for graphs, and registers the Hypothesis profiles.
  Use `graphs()` for graphs with any vertices, and `small_graphs` where a test tries every
  map between two graphs.
- Cap a slow property at a share of the profile's examples, such as
  `settings(max_examples=max(10, settings().max_examples // 10))`, not at a
  fixed number. A fixed number would also cap the thorough profile.
- Search harder with `uv run pytest --no-cov --hypothesis-profile=thorough`
  (5,000 examples per property).
- Warnings are errors in tests (`filterwarnings = ["error"]`).

## Docs

- Write simple sentences, and show a figure where it helps. Say what the package does, without
  claims about other packages or about the present day.
- `README.md` is the single source for the docs home page (`docs/index.md` includes it, except
  the banner). Change the banner in both files.
- A new module needs a page: run `just _write_md` and add it to the API Reference in
  `mkdocs.yml`. CI builds the docs with `mkdocs build --strict`, which fails on a link to a
  heading that doesn't exist.
- `tests/test_docs.py` runs the examples of the README and the guide: `python` blocks are run,
  and `pycon` blocks (with `>>>`) also have their output checked. Add a new page with examples
  to `PAGES` there. Annotate variables in them too. Sets have no fixed order, so sort what
  you print.
- `docs/assets/figures/generate.py` draws the figures. After you change it, run `just figures`
  and commit the SVG files. A test fails if they are out of date.

## Contributions

Outside contributions come as issues only. See [CONTRIBUTING.md](CONTRIBUTING.md).
