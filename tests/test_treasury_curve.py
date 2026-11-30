"""
Tests for src/treasury_curve.py

Only the pure `interpolated_yield` helper is tested here. `_fetch_series`
and `load_treasury_curve`'s live path hit FRED over the network and are
out of scope for unit tests (exercised manually via main.py).
"""

import pytest

from src.treasury_curve import interpolated_yield


def test_interpolated_yield_exact_midpoint_between_two_tenors():
    """A synthetic curve with two known points: the interpolated yield at
    the exact midpoint tenor should be the average of the two yields for
    a straight line between them."""
    curve = {2: 3.0, 4: 5.0}
    assert interpolated_yield(curve, 3) == pytest.approx(4.0)


def test_interpolated_yield_linear_interpolation_is_correct():
    curve = {1: 2.0, 2: 3.0, 5: 4.0}
    # Midpoint between tenor=2 (3.0%) and tenor=5 (4.0%) is tenor=3.5
    expected = 3.0 + (4.0 - 3.0) * (3.5 - 2) / (5 - 2)
    assert interpolated_yield(curve, 3.5) == pytest.approx(expected)


def test_interpolated_yield_at_known_tenor_returns_exact_value():
    curve = {1: 2.0, 2: 3.0, 5: 4.0}
    assert interpolated_yield(curve, 2) == pytest.approx(3.0)


def test_interpolated_yield_clamps_below_minimum_tenor():
    """Duration shorter than the curve's shortest tenor: the function
    clamps to the shortest tenor's yield rather than extrapolating."""
    curve = {1: 2.0, 2: 3.0, 5: 4.0}
    assert interpolated_yield(curve, 0.1) == pytest.approx(2.0)


def test_interpolated_yield_clamps_above_maximum_tenor():
    """Duration longer than the curve's longest tenor: the function
    clamps to the longest tenor's yield rather than extrapolating."""
    curve = {1: 2.0, 2: 3.0, 5: 4.0}
    assert interpolated_yield(curve, 30) == pytest.approx(4.0)


def test_interpolated_yield_handles_unsorted_curve_dict():
    """Curve dict keys are not necessarily in tenor order; the function
    must sort them internally before interpolating."""
    curve = {5: 4.0, 1: 2.0, 2: 3.0}
    assert interpolated_yield(curve, 1.5) == pytest.approx(2.5)
