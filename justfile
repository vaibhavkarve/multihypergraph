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

# Remove cache and build files.
clean:
    rm -rf .hypothesis .coverage* site dist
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
