from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np


@dataclass(frozen=True)
class ZeroCurve:
    """Zero-rate discount curve with linear interpolation on zero rates."""

    tenors: tuple[float, ...]  # Strictly increasing year fractions
    zero_rates: tuple[float, ...]  # Annualized zero rates (decimal)
    continuous: bool = True

    def __post_init__(self) -> None:
        if len(self.tenors) == 0 or len(self.tenors) != len(self.zero_rates):
            raise ValueError("tenors and zero_rates must be non-empty and equal length")
        if any(t < 0.0 for t in self.tenors):
            raise ValueError("tenors must be non-negative")
        for i in range(1, len(self.tenors)):
            if self.tenors[i] <= self.tenors[i - 1]:
                raise ValueError("tenors must be strictly increasing")

    @classmethod
    def from_sequences(
        cls,
        tenors: Sequence[float],
        zero_rates: Sequence[float],
        continuous: bool = True,
    ) -> "ZeroCurve":
        return cls(tuple(float(t) for t in tenors), tuple(float(r) for r in zero_rates), continuous)

    def zero_rate(self, t: float) -> float:
        """Linear interpolation on zero rates with flat extrapolation."""
        if t < 0.0:
            raise ValueError(f"tenor t must be non-negative, got {t}")
        if t <= self.tenors[0]:
            return self.zero_rates[0]
        if t >= self.tenors[-1]:
            return self.zero_rates[-1]
        return float(np.interp(t, self.tenors, self.zero_rates))

    def discount_factor(self, t: float) -> float:
        if t == 0.0:
            return 1.0
        r = self.zero_rate(t)
        if self.continuous:
            return math.exp(-r * t)
        if 1.0 + r <= 0.0:
            raise ValueError(f"Invalid discrete zero rate {r} <= -1.0")
        return (1.0 + r) ** (-t)