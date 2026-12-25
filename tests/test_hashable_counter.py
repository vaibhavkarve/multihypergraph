import collections
import random

from hypothesis import given
from hypothesis import strategies as st

from multihypergraph.hashable_counter import FrozenCounter, frozencounter


def test_basic_properties() -> None:
    assert frozencounter("aab") == frozencounter("aab")
    assert frozencounter("aab") == frozencounter("aba")
    assert frozencounter("aab") != frozencounter("ab")
    assert frozencounter() == {}
    assert frozencounter() == collections.Counter()


def test_nested_properties() -> None:
    assert frozencounter([frozencounter("aab"), frozencounter("aba")]) == frozencounter(
        {frozencounter("aab"): 2}
    )
    assert frozencounter(frozencounter()) == {}
    assert frozencounter(frozencounter()) == collections.Counter()


def test_hash() -> None:
    assert hash(frozencounter("aab")) == hash(frozencounter("aba"))
    assert hash(frozencounter()) == hash(frozencounter(""))
    assert frozencounter([frozencounter(), frozencounter()]) == {frozencounter(): 2}


@given(st.lists(st.text("abc", max_size=3), max_size=5), st.randoms())
def test_hash_ignores_the_order_of_nested_counters(
    words: list[str], random: random.Random
) -> None:
    shuffled: list[str] = random.sample(words, len(words))
    counter1: FrozenCounter[FrozenCounter[str]] = frozencounter(map(frozencounter, words))
    counter2: FrozenCounter[FrozenCounter[str]] = frozencounter(map(frozencounter, shuffled))
    assert counter1 == counter2
    assert hash(counter1) == hash(counter2)


@given(st.dictionaries(st.sampled_from("abc"), st.integers(0, 2)))
def test_hash_ignores_zero_counts(counts: dict[str, int]) -> None:
    positive: dict[str, int] = {key: count for key, count in counts.items() if count}
    assert frozencounter(counts) == frozencounter(positive)
    assert hash(frozencounter(counts)) == hash(frozencounter(positive))


def test_keys_of_different_types_can_be_hashed() -> None:
    assert hash(frozencounter(["a", 1])) == hash(frozencounter([1, "a"]))
