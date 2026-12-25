"""Check that every variable in the repository has a type annotation.

ruff's ANN rules cover function parameters and return types, but no linter checks
variables, so this test does. A name bound by a plain assignment (``x = ...``, or
``a, b = ...``) must be declared with an annotation (``x: int = ...``, or ``x: int``
on an earlier line) earlier in the same scope.

Exempt, because Python's syntax cannot annotate them where they are bound: ``for``
targets, comprehension variables, ``with ... as``, ``except ... as``, ``:=``, ``match``
captures, imports and lambda parameters. Also exempt: ``_``, Enum members (which must
not be annotated), and ``NewType``/``TypeVar`` definitions.

Run it on its own with ``just lint`` or
``uv run pytest tests/test_variable_annotations.py --no-cov``.
"""

import ast
from collections.abc import Iterator
from pathlib import Path
from typing import TypeAlias

import pytest

REPO_ROOT: Path = Path(__file__).resolve().parents[1]
SKIPPED_DIRS: frozenset[str] = frozenset({".venv", ".git", "site", "build", "dist"})
TYPE_FACTORIES: frozenset[str] = frozenset(
    {"NewType", "TypeVar", "ParamSpec", "TypeVarTuple", "TypeAliasType"}
)
Scope: TypeAlias = ast.Module | ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef


def python_files() -> list[Path]:
    """Every Python file in the repository, outside virtualenvs and build output."""
    return sorted(
        path
        for path in REPO_ROOT.rglob("*.py")
        if not SKIPPED_DIRS.intersection(path.relative_to(REPO_ROOT).parts)
    )


def bound_names(target: ast.expr) -> Iterator[ast.Name]:
    """The plain names an assignment target binds (not attributes or subscripts)."""
    match target:
        case ast.Name():
            yield target
        case ast.Tuple(elts=elements) | ast.List(elts=elements):
            for element in elements:
                yield from bound_names(element)
        case ast.Starred(value=value):
            yield from bound_names(value)


def is_type_factory_call(value: ast.expr) -> bool:
    """Whether ``value`` is a call like ``NewType(...)`` or ``typing.TypeVar(...)``."""
    if not isinstance(value, ast.Call):
        return False
    func: ast.expr = value.func
    name: str | None = (
        func.id
        if isinstance(func, ast.Name)
        else func.attr
        if isinstance(func, ast.Attribute)
        else None
    )
    return name in TYPE_FACTORIES


def is_enum_class(node: ast.ClassDef) -> bool:
    """Whether a class derives from something named ``*Enum`` (Enum, IntEnum, ...)."""
    return any(
        (isinstance(base, ast.Name) and base.id.endswith("Enum"))
        or (isinstance(base, ast.Attribute) and base.attr.endswith("Enum"))
        for base in node.bases
    )


def parameter_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    """Names of all of a function's parameters (ruff's ANN rules check their types)."""
    arguments: ast.arguments = node.args
    every: list[ast.arg] = [
        *arguments.posonlyargs,
        *arguments.args,
        *arguments.kwonlyargs,
        *([arguments.vararg] if arguments.vararg else []),
        *([arguments.kwarg] if arguments.kwarg else []),
    ]
    return {argument.arg for argument in every}


def unannotated_in_scope(scope: Scope) -> Iterator[tuple[int, str]]:
    """Yield ``(line, name)`` for each unannotated binding in ``scope`` and nested scopes."""
    declared: set[str] = (
        parameter_names(scope)
        if isinstance(scope, ast.FunctionDef | ast.AsyncFunctionDef)
        else set()
    )
    exempt_scope: bool = isinstance(scope, ast.ClassDef) and is_enum_class(scope)
    # Statements of this scope in source order, including those nested in if/for/with/try
    # blocks, but not those of nested functions or classes, which are scopes of their own.
    pending: list[ast.AST] = list(reversed(scope.body))
    while pending:
        node: ast.AST = pending.pop()
        match node:
            case ast.FunctionDef() | ast.AsyncFunctionDef() | ast.ClassDef():
                yield from unannotated_in_scope(node)
                continue
            case ast.AnnAssign(target=ast.Name(id=name)):
                declared.add(name)
            case ast.Global(names=names) | ast.Nonlocal(names=names):
                declared.update(names)
            case ast.Assign(targets=targets, value=value):
                if not exempt_scope and not is_type_factory_call(value):
                    for target in targets:
                        for name_node in bound_names(target):
                            if name_node.id != "_" and name_node.id not in declared:
                                yield name_node.lineno, name_node.id
                                declared.add(name_node.id)
        pending.extend(
            reversed(
                [
                    child
                    for child in ast.iter_child_nodes(node)
                    if isinstance(child, ast.stmt | ast.match_case | ast.excepthandler)
                ]
            )
        )


def unannotated_variables(source: str) -> list[tuple[int, str]]:
    """``(line, name)`` for each variable that is assigned without being annotated first."""
    return sorted(unannotated_in_scope(ast.parse(source)))


@pytest.mark.parametrize(
    "path", python_files(), ids=lambda path: str(path.relative_to(REPO_ROOT))
)
def test_every_variable_is_annotated(path: Path) -> None:
    problems: list[str] = [
        f"{path.relative_to(REPO_ROOT)}:{line}: `{name}` has no type annotation"
        for line, name in unannotated_variables(path.read_text())
    ]
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("x = 1", [(1, "x")]),
        ("x: int = 1\nx = 2", []),
        ("x: int\nif True:\n    x = 2", []),
        ("a, (b, *c) = 1, (2, 3)", [(1, "a"), (1, "b"), (1, "c")]),
        ("a: int\nb: int\na, b = 1, 2", []),
        ("_, x = f()", [(1, "x")]),
        ("obj.attr = 1\nd[k] = 2", []),
        ("x = y = 1", [(1, "x"), (1, "y")]),
        ("x = 1\nx = 2", [(1, "x")]),
        ("def f(x: int) -> None:\n    x = 2\n    y = 3", [(3, "y")]),
        ("def f(*a: int, **k: int) -> None:\n    a = k = ()", []),
        ("x: int = 1\ndef f() -> None:\n    x = 2", [(3, "x")]),
        ("def f() -> None:\n    global g\n    g = 1", []),
        ("class C:\n    x = 1\n    y: int = 2", [(2, "x")]),
        ("class B(Enum):\n    X = 1", []),
        ("class B(enum.IntEnum):\n    X = 1", []),
        ("T = TypeVar('T')\nV = typing.NewType('V', int)\nW = make()", [(3, "W")]),
        ("for i in range(3):\n    j = i", [(2, "j")]),
        ("try:\n    x = 1\nexcept E as e:\n    y = e", [(2, "x"), (4, "y")]),
        ("match v:\n    case 1:\n        x = 1", [(3, "x")]),
        ("with f() as h:\n    x = [i for i in h]\n(z := 1)", [(2, "x")]),
        ("async def f() -> None:\n    x = 1", [(2, "x")]),
    ],
)
def test_unannotated_variables(source: str, expected: list[tuple[int, str]]) -> None:
    assert unannotated_variables(source) == expected
