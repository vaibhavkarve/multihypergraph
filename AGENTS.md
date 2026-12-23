# Agent instructions

How to work on `multihypergraph`. These rules apply to every change, whoever or
whatever makes it.

## Code

- Avoid boolean blindness: a bare `True` or `False` at a call site must say
  what it means.
  - Every `bool` parameter is keyword-only (after `*`), in public and private
    functions alike, so calls read `f(g, h, injective=False)`, never
    `f(g, h, False)`. ruff's `FBT` rules enforce this. Tests may take positional
    bools (pytest passes parametrized values by name) and may pass them to check
    that they are refused. Add a test that a new public `bool` option is
    keyword-only.
  - When a value has more than two cases, or a `bool` would hide what it stands
    for, use an `Enum`, a `Literal` or a named type instead.
  - Where the bool is the data itself, such as a truth value being converted,
    silence `FBT001` on that line with a `noqa` that says why.
