"""A `collections.Counter` that can be hashed.

So the keys of a counter can themselves be counters. A graph uses this: its edges are a
counter of edges, and each edge is a counter of vertices.

Immutability is not enforced. Do not change a counter after it is used as a key.
"""

from collections import Counter
from typing import TypeAlias, TypeVar

T = TypeVar("T")


class FrozenCounter(Counter[T]):
    """A `collections.Counter` with a hash, to be treated as immutable."""

    def __hash__(self) -> int:
        """Return a hash that is the same for equal counters.

        Like `==`, the hash ignores the order of the keys, and the keys with count zero.
        """
        return hash(frozenset((key, count) for key, count in self.items() if count))


frozencounter: TypeAlias = FrozenCounter
