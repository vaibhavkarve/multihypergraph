# Run `just` to list the recipes. Install just with `uv tool install rust-just`.

set shell := ["bash", "-uc"]

# List all recipes.
list:
    @just --list

# Install the project and all dev dependencies into .venv.
install:
    uv python pin 3.11  # Minimal supported python version.
    uv sync

# Update all packages and audit them for known vulnerabilities.
update:
    uv sync --upgrade
    uv audit --preview-features audit-command

# Lint and check formatting with ruff (including docstring and annotation rules), and
# check that every variable has a type annotation.
lint flags="":
    uv run ruff check {{ flags }} .
    uv run ruff format --check .
    uv run pytest tests/test_variable_annotations.py --no-cov -q

# Auto-fix lint issues and reformat the code with ruff.
fmt:
    uv run ruff check --fix .
    uv run ruff format .

# Typecheck the code using ty.
typecheck:
    uv run ty check

# Run tests on the oldest and newest supported Python versions, as CI does. Each
# version gets its own throwaway environment, so the project's .venv is untouched.
# Debug with: just test "-x --ff -v -s --pdb --no-cov"
test flags="-n auto":
    uv run --isolated --python 3.11 pytest {{ flags }}
    uv run --isolated --python 3.14 pytest {{ flags }}

# Run the benchmarks in `benchmarks/` once and print their timings. Set orders
# depend on string hashing, so the hash seed is fixed to make runs comparable.
# Example: just bench "-k isomorphism"
bench flags="":
    PYTHONHASHSEED=0 uv run pytest benchmarks --no-cov --benchmark-enable {{ flags }}

# Time the benchmarks on another git ref and on the working tree, then report
# what got slower or faster. Both sides run the working tree's benchmarks, so
# they time the same code paths; a benchmark of a function that the base ref
# lacks is reported as new. Example: just bench-compare origin/master --threshold 0.1
bench-compare base="origin/master" *compare_flags:
    #!/usr/bin/env bash
    set -euo pipefail
    export PYTHONHASHSEED=0
    head=$(pwd)
    git fetch --quiet origin master || echo "Could not fetch origin/master; using the local copy."
    mkdir -p .benchmarks
    worktree=$(mktemp -d)
    trap 'git worktree remove --force "$worktree"' EXIT
    git worktree add --quiet --detach "$worktree" "{{ base }}"
    echo "Timing {{ base }}..."
    (cd "$worktree" && uv run --quiet --no-group docs --with pytest-benchmark \
        pytest "$head/benchmarks" --no-cov --benchmark-enable -p no:cacheprovider -q \
        --continue-on-collection-errors --benchmark-json "$head/.benchmarks/base.json") \
        || echo "Some benchmarks failed on {{ base }}; they are reported as new."
    echo "Timing the working tree..."
    uv run pytest benchmarks --no-cov --benchmark-enable -q --benchmark-json .benchmarks/head.json
    uv run python benchmarks/compare.py .benchmarks/base.json .benchmarks/head.json {{ compare_flags }}

# Remove cache and build files.
clean:
    rm -rf .benchmarks .hypothesis .coverage* site dist
    find . -name __pycache__ -type d -prune -not -path "./.venv/*" -exec rm -rf {} +

# Redraw the figures of the docs' guide pages.
figures:
    uv run python docs/assets/figures/generate.py

# Create website docs and serve on localhost.
docs:
    just _write_md
    uv run mkdocs serve

# Push the docs to GitHub Pages. The Release workflow does this on every
# release; use this for manual redeploys.
publish:
    just _write_md
    uv run mkdocs gh-deploy --force

# Write an API reference page for each module that lacks one (add new ones to mkdocs.yml).
_write_md:
    #!/usr/bin/env bash
    for file in multihypergraph/*.py; do
      module=${file#multihypergraph/}
      module=${module%.py}
      page="docs/$module.md"
      if [ "$(basename -- "$module")" = "__init__" ] || [ -e "$page" ]; then
        continue
      fi
      echo "::: multihypergraph.$module" > "$page"
    done

# Every merge to master releases a new patch version automatically (see
# .github/workflows/release.yml). For a minor or major release instead, run
# this, open a PR from the new branch, and merge it: that version is
# released as is, with no extra patch bump.
bump type="minor":
    # Refuse to run with uncommitted changes.
    git diff --quiet && git diff --cached --quiet
    git fetch origin master
    git switch --detach origin/master
    uv version --bump {{ type }}
    git switch -c "release-`uv version --short`"
    git add pyproject.toml uv.lock
    git commit -m "Bump version to `uv version --short`"
    git push -u origin HEAD
