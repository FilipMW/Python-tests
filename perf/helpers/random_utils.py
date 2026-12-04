"""Randomness for the journeys."""
import random


def chance(probability: float) -> bool:
    """True with the given probability: chance(0.3) is true about 30% of the time."""
    return random.random() < probability
