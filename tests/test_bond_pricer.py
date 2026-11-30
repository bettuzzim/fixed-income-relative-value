"""
Tests for src/bond_pricer.py

Covers the closed-form and well-known properties of standard fixed-income
bond math: par pricing, the inverse price/yield relationship, YTM
round-tripping through fair_value(), and the Macaulay/modified duration
relationships.
"""

import numpy as np
import pytest

from src.bond_pricer import (
    _cash_flows,
    fair_value,
    macaulay_duration,
    modified_duration,
    yield_to_maturity,
)


# ---------------------------------------------------------------------------
# fair_value
# ---------------------------------------------------------------------------

def test_fair_value_par_bond_equals_face_value():
    """A bond priced at a discount rate equal to its coupon rate is a par
    bond: fair value should equal face value."""
    fv = fair_value(coupon_rate=0.05, face_value=1000, years_to_maturity=10,
                     discount_rate=0.05)
    assert fv == pytest.approx(1000, abs=1e-6)


@pytest.mark.parametrize("coupon_rate,face_value,years", [
    (0.05, 1000, 10),
    (0.03, 1000, 5),
    (0.07, 100, 20),
])
def test_fair_value_par_bond_various_params(coupon_rate, face_value, years):
    fv = fair_value(coupon_rate, face_value, years, discount_rate=coupon_rate)
    assert fv == pytest.approx(face_value, abs=1e-6)


def test_fair_value_decreases_as_discount_rate_increases():
    """Inverse price/yield relationship: raising the discount rate must
    lower the present value of the bond's cash flows."""
    low_rate_price = fair_value(0.05, 1000, 10, discount_rate=0.03)
    high_rate_price = fair_value(0.05, 1000, 10, discount_rate=0.08)
    assert high_rate_price < low_rate_price


def test_fair_value_monotonic_across_several_rates():
    rates = [0.01, 0.03, 0.05, 0.07, 0.10]
    prices = [fair_value(0.05, 1000, 10, r) for r in rates]
    assert prices == sorted(prices, reverse=True)


def test_fair_value_premium_and_discount_bonds():
    """Coupon above the discount rate trades above par; coupon below
    trades below par."""
    premium = fair_value(0.06, 1000, 10, discount_rate=0.04)
    discount = fair_value(0.03, 1000, 10, discount_rate=0.05)
    assert premium > 1000
    assert discount < 1000


# ---------------------------------------------------------------------------
# yield_to_maturity
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("true_rate", [0.02, 0.05, 0.08, 0.12])
@pytest.mark.parametrize("years", [3, 10, 30])
def test_yield_to_maturity_round_trips_with_fair_value(true_rate, years):
    """Feeding fair_value()'s own output back into yield_to_maturity()
    should recover the original discount rate (numerically, since YTM is
    solved via root-finding)."""
    coupon_rate = 0.05
    face_value = 1000
    market_price = fair_value(coupon_rate, face_value, years, true_rate)
    recovered_rate = yield_to_maturity(market_price, coupon_rate, face_value, years)
    assert recovered_rate == pytest.approx(true_rate, abs=1e-6)


def test_yield_to_maturity_par_bond_recovers_coupon_rate():
    market_price = 1000
    ytm = yield_to_maturity(market_price, coupon_rate=0.05, face_value=1000,
                             years_to_maturity=10)
    assert ytm == pytest.approx(0.05, abs=1e-6)


# ---------------------------------------------------------------------------
# macaulay_duration
# ---------------------------------------------------------------------------

def test_macaulay_duration_zero_coupon_equals_years_to_maturity():
    """In the zero-coupon limit, all value is returned at maturity, so
    Macaulay duration should equal years_to_maturity exactly."""
    dur = macaulay_duration(coupon_rate=0.0, face_value=1000,
                             years_to_maturity=10, discount_rate=0.05)
    assert dur == pytest.approx(10.0, abs=1e-9)


@pytest.mark.parametrize("coupon_rate,years", [
    (0.03, 10), (0.05, 10), (0.08, 10), (0.05, 5), (0.05, 30),
])
def test_macaulay_duration_never_exceeds_years_to_maturity(coupon_rate, years):
    dur = macaulay_duration(coupon_rate, face_value=1000,
                             years_to_maturity=years, discount_rate=0.05)
    assert dur <= years


def test_macaulay_duration_decreases_as_coupon_rate_increases():
    """Higher coupons return more value earlier, so duration should fall
    as the coupon rate rises, holding maturity and discount rate fixed."""
    low_coupon_dur = macaulay_duration(0.02, 1000, 10, discount_rate=0.05)
    high_coupon_dur = macaulay_duration(0.08, 1000, 10, discount_rate=0.05)
    assert high_coupon_dur < low_coupon_dur


def test_macaulay_duration_monotonic_across_several_coupons():
    coupons = [0.0, 0.02, 0.04, 0.06, 0.08, 0.10]
    durations = [macaulay_duration(c, 1000, 10, 0.05) for c in coupons]
    assert durations == sorted(durations, reverse=True)


# ---------------------------------------------------------------------------
# modified_duration
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("discount_rate,freq", [(0.05, 2), (0.03, 2), (0.08, 1), (0.06, 4)])
def test_modified_duration_matches_standard_formula(discount_rate, freq):
    mac_dur = macaulay_duration(0.05, 1000, 10, discount_rate, freq=freq)
    mod_dur = modified_duration(mac_dur, discount_rate, freq=freq)
    expected = mac_dur / (1 + discount_rate / freq)
    assert mod_dur == pytest.approx(expected, rel=1e-12)


def test_modified_duration_is_less_than_macaulay_duration_for_positive_rate():
    mac_dur = macaulay_duration(0.05, 1000, 10, discount_rate=0.05)
    mod_dur = modified_duration(mac_dur, discount_rate=0.05)
    assert mod_dur < mac_dur


# ---------------------------------------------------------------------------
# _cash_flows
# ---------------------------------------------------------------------------

def test_cash_flows_count_matches_years_times_freq():
    flows = _cash_flows(coupon_rate=0.05, face_value=1000, years_to_maturity=5, freq=2)
    assert len(flows) == 10


@pytest.mark.parametrize("years,freq,expected_n", [
    (5, 2, 10), (10, 2, 20), (1, 12, 12), (10, 1, 10),
])
def test_cash_flows_count_various(years, freq, expected_n):
    flows = _cash_flows(0.05, 1000, years, freq)
    assert len(flows) == expected_n


def test_cash_flows_intermediate_flows_equal_periodic_coupon():
    coupon_rate, face_value, freq = 0.05, 1000, 2
    flows = _cash_flows(coupon_rate, face_value, years_to_maturity=5, freq=freq)
    periodic_coupon = coupon_rate * face_value / freq
    np.testing.assert_allclose(flows[:-1], periodic_coupon)


def test_cash_flows_last_flow_is_coupon_plus_face_value():
    coupon_rate, face_value, freq = 0.05, 1000, 2
    flows = _cash_flows(coupon_rate, face_value, years_to_maturity=5, freq=freq)
    periodic_coupon = coupon_rate * face_value / freq
    assert flows[-1] == pytest.approx(periodic_coupon + face_value)
