"""
Tests for src/analysis.py

build_summary() is pure once given a plain dict of per-ticker metrics (the
shape produced by data_loader.load_etf_data / _synthetic_fallback), so it
is tested directly against small, hand-constructed synthetic inputs with
known expected outputs.
"""

import math

import pytest

from src.analysis import build_summary


@pytest.fixture
def sample_data():
    """Four fake ETFs with known yield/vol combinations.

    yield_per_vol = current_yield / current_vol:
      HIGH: 0.08 / 0.02 = 4.0   (best risk-adjusted compensation)
      MID:  0.06 / 0.03 = 2.0
      LOW:  0.04 / 0.04 = 1.0
      ZERO_VOL: vol == 0 -> yield_per_vol should be NaN, not a crash
    """
    return {
        "HIGH": {
            "segment": "IG Corporate", "family": "IG Corporate",
            "approx_duration_yrs": 5.0,
            "current_yield": 0.08, "current_vol": 0.02, "yield_percentile": 80.0,
        },
        "MID": {
            "segment": "HY Corporate", "family": "HY Corporate",
            "approx_duration_yrs": 3.0,
            "current_yield": 0.06, "current_vol": 0.03, "yield_percentile": 50.0,
        },
        "LOW": {
            "segment": "US Treasury", "family": "US Treasury",
            "approx_duration_yrs": 10.0,
            "current_yield": 0.04, "current_vol": 0.04, "yield_percentile": 20.0,
        },
        "ZERO_VOL": {
            "segment": "US Treasury", "family": "US Treasury",
            "approx_duration_yrs": 1.0,
            "current_yield": 0.03, "current_vol": 0.0, "yield_percentile": 10.0,
        },
    }


def test_build_summary_ranks_by_yield_per_vol_descending(sample_data):
    df = build_summary(sample_data)
    # ZERO_VOL has a NaN yield_per_vol; pandas sorts NaNs to the end by
    # default, so the deterministic ordering among finite values is what
    # we assert on.
    finite_order = df.loc[df["yield_per_vol"].notna(), "ticker"].tolist()
    assert finite_order == ["HIGH", "MID", "LOW"]


def test_build_summary_yield_per_vol_values_are_correct(sample_data):
    df = build_summary(sample_data).set_index("ticker")
    assert df.loc["HIGH", "yield_per_vol"] == pytest.approx(4.0)
    assert df.loc["MID", "yield_per_vol"] == pytest.approx(2.0)
    assert df.loc["LOW", "yield_per_vol"] == pytest.approx(1.0)


def test_build_summary_zero_vol_yields_nan_not_error(sample_data):
    df = build_summary(sample_data).set_index("ticker")
    assert math.isnan(df.loc["ZERO_VOL", "yield_per_vol"])


def test_build_summary_percentages_are_scaled_and_rounded(sample_data):
    df = build_summary(sample_data).set_index("ticker")
    assert df.loc["HIGH", "current_yield_pct"] == pytest.approx(8.0)
    assert df.loc["HIGH", "current_vol_pct"] == pytest.approx(2.0)
    assert df.loc["HIGH", "yield_percentile_vs_own_history"] == pytest.approx(80.0)


def test_build_summary_without_treasury_curve_omits_spread_columns(sample_data):
    df = build_summary(sample_data)
    assert "spread_to_treasury_bps" not in df.columns
    assert "treasury_benchmark_pct" not in df.columns


def test_build_summary_with_treasury_curve_adds_spread_columns(sample_data):
    curve = {1: 4.0, 3: 3.8, 5: 3.9, 10: 4.3}
    df = build_summary(sample_data, treasury_curve=curve).set_index("ticker")

    assert "spread_to_treasury_bps" in df.columns
    # HIGH: duration 5y -> benchmark 3.9%; yield 8.0% -> spread = 410 bps
    assert df.loc["HIGH", "treasury_benchmark_pct"] == pytest.approx(3.9)
    assert df.loc["HIGH", "spread_to_treasury_bps"] == pytest.approx(410.0)


def test_build_summary_spread_is_negative_when_yield_below_curve(sample_data):
    # LOW: duration 10y -> benchmark 4.3%; yield 4.0% -> spread negative (rich)
    curve = {1: 4.0, 3: 3.8, 5: 3.9, 10: 4.3}
    df = build_summary(sample_data, treasury_curve=curve).set_index("ticker")
    assert df.loc["LOW", "spread_to_treasury_bps"] < 0


def test_build_summary_preserves_all_input_tickers(sample_data):
    df = build_summary(sample_data)
    assert set(df["ticker"]) == set(sample_data.keys())
    assert len(df) == len(sample_data)
