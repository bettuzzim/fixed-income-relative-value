"""
curve_history.py
------------------
Weekly history of the U.S. Treasury par curve (FRED, public CSV) plus the
NBER recession indicator (FRED `USREC`), used for the 3D yield-curve
surface and the 2s10s spread chart.

The network loader (`load_curve_history`) is thin; the analytical helpers
(`compute_2s10s`, `find_inversions`, `recession_spans`, `decimal_year`) are
pure functions so they can be unit-tested offline.
"""

import numpy as np
import pandas as pd

from src.treasury_curve import TENORS, _fetch_series

HISTORY_START = "2005-01-01"
MIN_INVERSION_WEEKS = 4


def load_curve_history(start=HISTORY_START):
    """Returns (curve_df, recession) or raises on network failure.

    curve_df: weekly (W-FRI, last observation of the week) par yields in %,
              columns = tenor in years (sorted), index = week-ending date.
    recession: monthly 0/1 NBER indicator (USREC) as a Series.
    """
    cols = {}
    for series_id, tenor in TENORS.items():
        s = _fetch_series(series_id, timeout=30)
        cols[tenor] = s[s.index >= start].resample("W-FRI").last()
    curve = pd.DataFrame(cols).sort_index(axis=1)
    curve = curve.dropna(how="all").ffill(limit=2).dropna()
    rec = _fetch_series("USREC", timeout=30)
    rec = rec[rec.index >= start]
    return curve, rec


def compute_2s10s(curve_df):
    """10y minus 2y par yield, in percentage points."""
    return (curve_df[10.0] - curve_df[2.0]).rename("spread_2s10s")


def find_inversions(spread, min_weeks=MIN_INVERSION_WEEKS):
    """Spans where the spread is strictly negative for at least `min_weeks`
    consecutive observations. Returns a list of dicts sorted by start date:
    start, end, weeks, min_spread, min_date."""
    neg = (spread < 0).to_numpy()
    out, i, n = [], 0, len(neg)
    while i < n:
        if neg[i]:
            j = i
            while j + 1 < n and neg[j + 1]:
                j += 1
            if j - i + 1 >= min_weeks:
                seg = spread.iloc[i:j + 1]
                out.append({"start": seg.index[0], "end": seg.index[-1],
                            "weeks": j - i + 1,
                            "min_spread": float(seg.min()),
                            "min_date": seg.idxmin()})
            i = j + 1
        else:
            i += 1
    return out


def recession_spans(rec):
    """Converts a monthly 0/1 indicator into (start, end) timestamps, the
    end being the end of the last flagged month."""
    flag = (rec > 0.5).to_numpy()
    spans, i, n = [], 0, len(flag)
    while i < n:
        if flag[i]:
            j = i
            while j + 1 < n and flag[j + 1]:
                j += 1
            spans.append((rec.index[i], rec.index[j] + pd.offsets.MonthEnd(0)))
            i = j + 1
        else:
            i += 1
    return spans


def decimal_year(dates):
    """DatetimeIndex -> float years (2022-07-02 -> ~2022.5). Used as the
    surface's date axis so plotly gets plain numbers, not datetimes."""
    idx = pd.DatetimeIndex(dates)
    start = pd.to_datetime(idx.year.astype(str) + "-01-01")
    end = pd.to_datetime((idx.year + 1).astype(str) + "-01-01")
    frac = (idx - start) / (end - start)
    return np.asarray(idx.year + np.asarray(frac), dtype=float)
