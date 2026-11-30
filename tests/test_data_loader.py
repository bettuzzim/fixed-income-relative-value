"""
Tests for src/data_loader.py

Only the pure, deterministic helpers are tested here:
  - _trailing_yield_series: pure function of a prices/dividends series
  - _synthetic_fallback: deterministic given a fixed seed (no network)

load_etf_data()'s live yfinance path is network-dependent and out of
scope for unit tests (exercised manually via main.py).
"""

import numpy as np
import pandas as pd
import pytest

from src.data_loader import _synthetic_fallback, _trailing_yield_series


def test_trailing_yield_series_hand_computable_example():
    """Five consecutive days, two dividend payments within the window.
    Trailing yield on any given day = sum of dividends paid so far
    (all within 365 days here) / that day's price."""
    dates = pd.date_range("2024-01-01", periods=5, freq="D")
    prices = pd.Series([100, 101, 102, 103, 104], index=dates)
    dividends = pd.Series([0, 1, 0, 0, 2], index=dates)

    result = _trailing_yield_series(prices, dividends)

    expected = pd.Series(
        [0 / 100, 1 / 101, 1 / 102, 1 / 103, 3 / 104],
        index=dates,
    )
    pd.testing.assert_series_equal(result, expected, check_names=False)


def test_trailing_yield_series_excludes_dividends_older_than_365_days():
    """A dividend paid more than 365 days before a given date should drop
    out of that date's trailing-12-month window."""
    dates = pd.to_datetime(["2023-01-01", "2024-06-01"])
    prices = pd.Series([100, 110], index=dates)
    dividends = pd.Series([5, 0], index=dates)

    result = _trailing_yield_series(prices, dividends)

    # 2024-06-01 is more than 365 days after 2023-01-01, so the old
    # dividend has rolled out of the trailing window.
    assert result.iloc[-1] == pytest.approx(0.0)


def test_trailing_yield_series_zero_dividends_gives_zero_yield():
    dates = pd.date_range("2024-01-01", periods=3, freq="D")
    prices = pd.Series([50, 51, 52], index=dates)
    dividends = pd.Series([0, 0, 0], index=dates)

    result = _trailing_yield_series(prices, dividends)
    np.testing.assert_allclose(result.values, [0.0, 0.0, 0.0])


def test_synthetic_fallback_is_deterministic_given_seed():
    """The fallback sample uses a fixed default seed, so two calls with
    the same seed must produce identical results (needed so the pipeline
    is reproducible offline)."""
    result_a = _synthetic_fallback(seed=3)
    result_b = _synthetic_fallback(seed=3)

    assert set(result_a.keys()) == set(result_b.keys())
    for ticker in result_a:
        assert result_a[ticker]["current_yield"] == pytest.approx(
            result_b[ticker]["current_yield"]
        )


def test_synthetic_fallback_different_seeds_differ():
    result_a = _synthetic_fallback(seed=1)
    result_b = _synthetic_fallback(seed=2)

    yields_a = [result_a[t]["current_yield"] for t in result_a]
    yields_b = [result_b[t]["current_yield"] for t in result_b]
    assert yields_a != yields_b


def test_synthetic_fallback_contains_expected_shape_and_fields():
    result = _synthetic_fallback()
    assert len(result) == 5

    for ticker, d in result.items():
        assert "[SIMULATED]" in d["segment"]
        assert d["current_vol"] > 0
        assert 0 <= d["yield_percentile"] <= 100
        assert isinstance(d["yield_series"], pd.Series)
        assert not d["yield_series"].empty


def test_synthetic_fallback_yield_percentile_matches_own_series(seed=3):
    result = _synthetic_fallback(seed=seed)
    for ticker, d in result.items():
        series = d["yield_series"]
        expected_percentile = (series < d["current_yield"]).mean() * 100
        assert d["yield_percentile"] == pytest.approx(expected_percentile)
