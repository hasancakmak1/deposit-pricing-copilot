"""Demand model: how much of its maturing deposits a bank captures at a given rate.

Every parameter is an assumption. See docs/assumptions.md (A5-A8).
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class DemandCurve:
    """S-shaped (logistic) link between the bank's spread and the deposits it captures.

    The capture ratio is the volume the bank collects in a week divided by its
    maturing volume. At a spread of 0 (paying the market rate) the ratio is 1:
    the bank keeps its market share. Paying more attracts money from other banks,
    paying less loses customers, and both effects level off.
    """

    floor: float = 0.4  # ratio when the bank pays far below the market (loyal customers)
    cap: float = 1.6  # ratio when the bank pays far above the market
    steepness: float = 0.8  # how fast customers react, per point of spread

    def __post_init__(self):
        if not 0 <= self.floor < 1 < self.cap:
            raise ValueError("Need 0 <= floor < 1 < cap.")
        if self.steepness <= 0:
            raise ValueError("Steepness must be positive.")

    @property
    def center(self) -> float:
        """Spread at the middle of the S-curve, chosen so that a spread of 0 gives a ratio of 1."""
        return float(np.log((self.cap - 1) / (1 - self.floor)) / self.steepness)

    def capture_ratio(self, spread):
        """Captured volume / maturing volume. `spread` = bank rate - market rate, in points."""
        spread = np.asarray(spread, dtype=float)
        ratio = self.floor + (self.cap - self.floor) / (
            1 + np.exp(-self.steepness * (spread - self.center))
        )
        return ratio if ratio.ndim else float(ratio)

    def volume(self, maturing: float, bank_rate, market_rate):
        """Deposits captured this week, in the same unit as `maturing`."""
        return maturing * self.capture_ratio(np.asarray(bank_rate) - np.asarray(market_rate))


if __name__ == "__main__":
    import pandas as pd

    curve = DemandCurve()
    spreads = [-3, -2, -1, -0.5, 0, 0.5, 1, 2, 3]
    table = pd.DataFrame({"spread": spreads, "capture_ratio": curve.capture_ratio(spreads)})
    print(table.round(3).to_string(index=False))

    maturing_3m = 8.3  # TRY billion per week, from models.bank
    market_3m = 43.73
    print("\n3-month bucket, market rate 43.73%, maturing 8.3 bn TRY per week:")
    for rate in [42.73, 43.73, 44.73, 45.73]:
        print(f"  bank rate {rate:.2f}% -> {curve.volume(maturing_3m, rate, market_3m):.2f} bn TRY")