"""Weekly pass-through model: how deposit rates follow the CBRT funding cost.

See notebooks/04_pass_through_model.ipynb for how this model was chosen.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

TARGET = "deposit_rate_3m"
DRIVER = "funding_cost"
LAGS = 4
START = "2011-01-01"
# Regulation-driven period in which deposit rates did not follow funding costs (notebook 02).
EXCLUDED_PERIOD = ("2021-09-24", "2023-06-23")
WEEKLY_PATH = Path("data") / "weekly_market.csv"


@dataclass
class PassThroughModel:
    """A fitted pass-through model. `betas[k]` is the effect of a driver change k weeks ago."""

    target: str
    driver: str
    intercept: float
    betas: np.ndarray
    r_squared: float
    n_weeks: int

    @property
    def lags(self) -> int:
        return len(self.betas) - 1

    def cumulative(self) -> pd.Series:
        """Share of a driver change passed on after 0, 1, ... weeks (1.0 = 100%)."""
        return pd.Series(np.cumsum(self.betas), index=range(len(self.betas)), name="pass_through")

    def predict_change(self, driver_changes: np.ndarray) -> float:
        """Expected target change this week.

        `driver_changes` holds the driver's weekly changes for this week and the
        previous `lags` weeks, most recent first.
        """
        return float(self.intercept + np.dot(self.betas, driver_changes))

    def scenario(self, shock: float, weeks: int = 8) -> pd.Series:
        """Expected target change after a permanent `shock` (in points) to the driver."""
        cumulative = np.cumsum(self.betas)
        path = [shock * cumulative[min(week, self.lags)] for week in range(weeks + 1)]
        return pd.Series(path, index=range(weeks + 1), name="change")


def build_dataset(
    weekly: pd.DataFrame,
    target: str = TARGET,
    driver: str = DRIVER,
    lags: int = LAGS,
    start: str = START,
    excluded: tuple[str, str] | None = EXCLUDED_PERIOD,
) -> pd.DataFrame:
    """Weekly changes of the target (`y`) and of the driver this week and in past weeks."""
    changes = weekly[[target, driver]].diff()
    lagged = pd.concat({f"lag_{k}": changes[driver].shift(k) for k in range(lags + 1)}, axis=1)
    data = pd.concat([changes[target].rename("y"), lagged], axis=1).loc[start:].dropna()

    if excluded is not None:
        # Also drop the weeks right after the period whose lags still reach into it.
        first = pd.Timestamp(excluded[0])
        last = pd.Timestamp(excluded[1]) + pd.Timedelta(weeks=lags)
        data = data[~data.index.to_series().between(first, last)]
    return data


def fit(
    weekly: pd.DataFrame,
    target: str = TARGET,
    driver: str = DRIVER,
    lags: int = LAGS,
    start: str = START,
    excluded: tuple[str, str] | None = EXCLUDED_PERIOD,
) -> PassThroughModel:
    """Fit the model with ordinary least squares."""
    data = build_dataset(weekly, target, driver, lags, start, excluded)
    if len(data) <= lags + 1:
        raise ValueError(f"Not enough weeks to fit the model ({len(data)}).")

    y = data["y"].to_numpy()
    X = np.column_stack([np.ones(len(data)), data.drop(columns="y").to_numpy()])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)

    residuals = y - X @ coef
    r_squared = 1 - (residuals**2).sum() / ((y - y.mean()) ** 2).sum()
    return PassThroughModel(target, driver, float(coef[0]), coef[1:], float(r_squared), len(data))


def nowcast(model: PassThroughModel, weekly: pd.DataFrame) -> tuple[pd.Timestamp, float]:
    """Estimate the target for the latest week, which EVDS may not have published yet."""
    latest = weekly.index[-1]
    if not np.isnan(weekly.loc[latest, model.target]):
        return latest, float(weekly.loc[latest, model.target])

    previous = weekly[model.target].iloc[-2]
    if np.isnan(previous):
        raise ValueError("The target is missing for the last two weeks; cannot nowcast.")

    recent_changes = weekly[model.driver].diff().iloc[::-1].iloc[: model.lags + 1].to_numpy()
    if np.isnan(recent_changes).any():
        raise ValueError("The driver has missing values in the recent weeks; cannot nowcast.")
    return latest, float(previous + model.predict_change(recent_changes))


if __name__ == "__main__":
    weekly = pd.read_csv(WEEKLY_PATH, parse_dates=["week_end"], index_col="week_end")
    model = fit(weekly)

    print(f"Model: {model.driver} -> {model.target}, {model.n_weeks} weeks, R² = {model.r_squared:.2f}")
    print("Cumulative pass-through (%):")
    print((model.cumulative() * 100).round(0).to_string())

    week, value = nowcast(model, weekly)
    print(f"Nowcast for week ending {week.date()}: {value:.2f}%")

    print("Scenario: funding cost +2.5 points, expected deposit rate change (points):")
    print(model.scenario(2.5, weeks=4).round(2).to_string())