"""Randomness for the journey: probabilities, picking items, weighted choices."""
import random
from collections.abc import Sequence


def chance(probability: float) -> bool:
    """True with the given probability: chance(0.3) is true about 30% of the time."""
    return random.random() < probability


def pick_some[T](items: Sequence[T], low: int, high: int) -> list[T]:
    """Between low and high distinct items (fewer if there aren't enough)."""
    count = min(len(items), random.randint(low, high))
    return random.sample(list(items), count)


def weighted_choice[T](options: dict[T, float]) -> T:
    """weighted_choice({"card": 0.9, "voucher": 0.1}) -> "card" about 90% of the time."""
    return random.choices(list(options), weights=list(options.values()), k=1)[0]
