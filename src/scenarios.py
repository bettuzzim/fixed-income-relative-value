"""
scenarios.py
--------------
Rate-shock scenario math for the ETF universe. Pure functions, no I/O.

Price model (per fund, shock dy in decimals):

    dP/P ~= -D * dy + 0.5 * C * dy^2

D is the fund's approximate effective duration (etf_universe bucket).
Convexity proxy: C = D * (D + 1)  [years^2]. For a zero-coupon bond
C = T(T+1)/(1+y)^2 with D ~ T/(1+y), so D(D+1) is close to that; for coupon
bonds it is a reasonable first-order stand-in (a 10y par bond has D ~ 8,
C ~ 75, versus D(D+1) = 72). It is a bucket-based proxy, not a fund-level
figure. It gives the right sign (price gain on a rate fall exceeds the loss
on an equal rate rise) and scales with D^2.

Curve-shape scenarios apply a shock that varies with duration: `short_bp`
at or below SHORT_ANCHOR years of duration, `long_bp` at or above
LONG_ANCHOR years, linear in between.

Not modelled: credit-spread changes, prepayment/call optionality (negative
convexity in MBS, preferreds, callable corporates), FX (international and
local-currency funds), inflation breakevens for TIPS, fund fees, carry.
"""

import pandas as pd

SHORT_ANCHOR = 2.0
LONG_ANCHOR = 10.0

# name -> (short_bp, long_bp); parallel shocks have equal legs.
SCENARIOS = {
    "-200bp parallel": (-200, -200),
    "-100bp parallel": (-100, -100),
    "+100bp parallel": (100, 100),
    "+200bp parallel": (200, 200),
    "Bear steepener (0 short / +100 long)": (0, 100),
    "Bull flattener (-25 short / -100 long)": (-25, -100),
}


def convexity_proxy(duration):
    """C = D * (D + 1), in years^2."""
    return duration * (duration + 1.0)


def shock_at_duration(duration, short_bp, long_bp,
                      short_anchor=SHORT_ANCHOR, long_anchor=LONG_ANCHOR):
    """Yield shock (bp) applied to a fund of the given duration, linearly
    interpolated between the short and long anchors and flat outside."""
    if duration <= short_anchor:
        return float(short_bp)
    if duration >= long_anchor:
        return float(long_bp)
    w = (duration - short_anchor) / (long_anchor - short_anchor)
    return float(short_bp + w * (long_bp - short_bp))


def price_change_pct(duration, shock_bp):
    """Estimated price change in % for a yield shock in bp."""
    dy = shock_bp / 10_000.0
    c = convexity_proxy(duration)
    return 100.0 * (-duration * dy + 0.5 * c * dy ** 2)


def scenario_table(durations, scenarios=None):
    """durations: dict {ticker: duration}. Returns a DataFrame (rows =
    tickers sorted by duration, columns = scenario names) of estimated
    price changes in %."""
    scenarios = scenarios or SCENARIOS
    rows = {}
    for tkr, d in sorted(durations.items(), key=lambda kv: kv[1]):
        rows[tkr] = {name: price_change_pct(d, shock_at_duration(d, s, l))
                     for name, (s, l) in scenarios.items()}
    return pd.DataFrame.from_dict(rows, orient="index")
