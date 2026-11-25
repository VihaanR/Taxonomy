"""Diversity metrics: Shannon, Simpson, Chao1, Pielou.

Input is a list of integer abundances (one per OTU).
"""

from __future__ import annotations

import math


def observed_richness(abundances: list[int]) -> int:
    return len(abundances)


def shannon(abundances: list[int]) -> float:
    total = sum(abundances)
    if total <= 0:
        return 0.0
    value = -sum((count / total) * math.log(count / total) for count in abundances if count > 0)
    return value if value != 0 else 0.0


def simpson(abundances: list[int]) -> float:
    """Simpson's index of diversity, 1 - D."""
    total = sum(abundances)
    if total <= 0:
        return 0.0
    return 1.0 - sum((count / total) ** 2 for count in abundances)


def chao1(abundances: list[int]) -> float:
    """Chao1 richness with the bias-corrected form when no doubletons exist."""
    observed = len(abundances)
    singletons = sum(1 for count in abundances if count == 1)
    doubletons = sum(1 for count in abundances if count == 2)
    if doubletons > 0:
        return observed + (singletons**2) / (2 * doubletons)
    return observed + singletons * (singletons - 1) / 2


def pielou(abundances: list[int], shannon_value: float) -> float | None:
    """Pielou evenness J' = H' / ln S; None when S <= 1."""
    observed = len(abundances)
    if observed <= 1:
        return None
    return shannon_value / math.log(observed)
