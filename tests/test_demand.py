"""Tests for models.demand."""

import numpy as np
import pytest

from models.demand import DemandCurve


def test_paying_the_market_rate_keeps_the_market_share():
    assert DemandCurve().capture_ratio(0.0) == pytest.approx(1.0)
    # also for an asymmetric curve
    assert DemandCurve(floor=0.2, cap=1.5, steepness=0.5).capture_ratio(0.0) == pytest.approx(1.0)


def test_higher_spread_captures_more_with_diminishing_effect():
    ratios = DemandCurve().capture_ratio([-2, -1, 0, 1, 2])

    assert np.all(np.diff(ratios) > 0)
    # the second extra point brings less than the first one
    assert ratios[4] - ratios[3] < ratios[3] - ratios[2]


def test_ratio_stays_between_floor_and_cap():
    curve = DemandCurve()
    assert curve.capture_ratio(-50) == pytest.approx(curve.floor, abs=1e-6)
    assert curve.capture_ratio(50) == pytest.approx(curve.cap, abs=1e-6)


def test_known_value_one_point_above_market():
    # floor 0.4 + 1.2 / (1 + e^-0.8) = 1.228
    assert DemandCurve().capture_ratio(1.0) == pytest.approx(1.228, abs=1e-3)


def test_volume_is_maturing_times_ratio():
    curve = DemandCurve()
    assert curve.volume(10.0, 45.0, 44.0) == pytest.approx(10.0 * curve.capture_ratio(1.0))


@pytest.mark.parametrize("floor, cap, steepness", [(1.2, 1.6, 0.8), (0.4, 0.9, 0.8), (0.4, 1.6, 0.0)])
def test_invalid_parameters_are_rejected(floor, cap, steepness):
    with pytest.raises(ValueError):
        DemandCurve(floor=floor, cap=cap, steepness=steepness)