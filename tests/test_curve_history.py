import numpy as np
import pandas as pd
import pytest

from src.curve_history import (compute_2s10s, find_inversions,
                               recession_spans, decimal_year)


def _weekly(values):
    idx = pd.date_range("2020-01-03", periods=len(values), freq="W-FRI")
    return pd.Series(values, index=idx, dtype=float)


def test_2s10s_is_10y_minus_2y():
    df = pd.DataFrame({2.0: [4.0, 3.0], 10.0: [3.5, 3.9]})
    assert compute_2s10s(df).tolist() == pytest.approx([-0.5, 0.9])


def test_inversion_needs_four_consecutive_weeks():
    s = _weekly([1, -1, -1, -1, 1, -1, -1, -1, -1, 1])
    inv = find_inversions(s)
    assert len(inv) == 1                      # the 3-week dip is ignored
    assert inv[0]["weeks"] == 4
    assert inv[0]["start"] == s.index[5] and inv[0]["end"] == s.index[8]


def test_inversion_depth_and_date():
    s = _weekly([1, -0.2, -0.9, -0.4, -0.1, 1])
    inv = find_inversions(s)[0]
    assert inv["min_spread"] == pytest.approx(-0.9)
    assert inv["min_date"] == s.index[2]


def test_inversion_at_end_of_series_and_zero_not_inverted():
    s = _weekly([1, 0, -1, -1, -1, -1])
    inv = find_inversions(s)
    assert len(inv) == 1 and inv[0]["weeks"] == 4   # 0 is not < 0


def test_no_inversion_returns_empty():
    assert find_inversions(_weekly([1, 2, 3, 4, 5])) == []


def test_recession_spans():
    idx = pd.date_range("2020-01-01", periods=6, freq="MS")
    rec = pd.Series([0, 1, 1, 0, 0, 1], index=idx)
    spans = recession_spans(rec)
    assert spans[0] == (idx[1], pd.Timestamp("2020-03-31"))
    assert spans[1] == (idx[5], pd.Timestamp("2020-06-30"))


def test_decimal_year_is_float_and_monotonic():
    d = decimal_year(pd.to_datetime(["2022-01-01", "2022-07-02", "2023-01-01"]))
    assert d.dtype == float
    assert d[0] == pytest.approx(2022.0)
    assert d[1] == pytest.approx(2022.5, abs=0.01)
    assert d[2] == pytest.approx(2023.0)
    assert np.all(np.diff(d) > 0)
