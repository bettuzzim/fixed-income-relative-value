# Fixed Income Relative Value Screener

[![tests](https://github.com/bettuzzim/fixed-income-relative-value/actions/workflows/tests.yml/badge.svg)](https://github.com/bettuzzim/fixed-income-relative-value/actions/workflows/tests.yml)

## Results at a glance

Numbers below come from a run of `main.py` on live data (FRED weekly history through 2026-11-27; ETF data as of the same run).

| Metric | Value |
|---|---|
| 2s10s spread (10y minus 2y), latest | +25 bp |
| Longest inversion since 2005 | Jul 2022 to Aug 2024: 112 weeks (about 26 months), trough -106 bp (Jun 2023) |
| Worst ETF under a +200 bp parallel shock | TLT, about -27% (duration 16.5y, convexity-adjusted) |
| Best yield per unit of volatility | SGOV, 16.8 (cash-like T-bill fund); next: FLOT 3.1, VTIP 2.5 |
| Widest spread to duration-matched Treasury | SHYG, +252 bp (yield 7.21% vs 4.69% on the curve at 2.0y); widest negative: CWB, -286 bp |

![U.S. Treasury yield-curve surface, 2005 to present](outputs/yield_curve_surface.png)

Interactive charts: https://bettuzzim.github.io/fixed-income-relative-value/

Systematic relative-value analysis across a live universe of approximately 30 exchange-traded fixed-income funds — U.S. Treasuries, TIPS, investment-grade and high-yield corporates, credit alternatives (bank loans, preferred securities, convertibles), emerging market debt, international and municipal bonds. The tool ranks the universe by risk-adjusted yield and identifies which segments are trading rich or cheap both against their own history and against the live Treasury curve today.

The analysis is fully data-driven and pulls from **two independent live sources**: no assumptions are hard-coded. Every execution retrieves current ETF prices and dividend distributions from Yahoo Finance, the live U.S. Treasury par curve from FRED, and recomputes all metrics from source.

## Methodology

1. **Data acquisition** — live price and dividend history for ~30 bond ETFs via `yfinance`, spanning ultra-short to long-duration Treasuries, TIPS, investment-grade and high-yield corporates (including fallen angels), bank loans, preferred securities, convertibles, USD- and local-currency emerging market debt (sovereign, corporate, and high yield), international government bonds, and investment-grade and high-yield municipals. Separately, the live U.S. Treasury par yield curve (1 month through 30 years) is pulled from FRED as a public CSV — a second, independent source.

2. **Derived metrics, recomputed on every run**
   - **Trailing twelve-month yield** — realized distributions over the preceding 365 days, divided by current price
   - **Realized volatility** — annualized standard deviation of daily returns
   - **Yield percentile versus own history** — the current yield's position within that fund's trailing distribution, benchmarked against itself
   - **Spread to duration-matched Treasury** — the fund's current yield minus the live Treasury curve interpolated at the fund's approximate effective duration (a published-factsheet-based bucket, not a daily figure — see limitations). This is the standard practitioner relative-value frame: rich/cheap against the actual risk-free curve today, not just against a fund's own past.

3. **Ranking** — the universe is ordered by yield per unit of volatility, a risk-adjusted compensation measure applied consistently across heterogeneous segments.

4. **Curve history and rate-shock scenarios** — the weekly par curve since 2005 (all FRED tenors) feeds a 3D yield-curve surface and a 2s10s spread chart with NBER recession shading (`USREC`); inversion spans (10y minus 2y below zero for at least 4 consecutive weeks) and their length and depth are measured from the data. Separately, each ETF's price response to six rate shocks is estimated from its duration bucket (see "Scenario model" below).

5. **Supplementary module** — a standalone discounted-cash-flow bond calculator (`src/bond_pricer.py`) values a hypothetical bond using a live long-term Treasury yield as the discount-rate proxy.

## Project structure

```
fixed-income-relative-value/
├── main.py                  # pipeline orchestration
├── app.py                   # Streamlit dashboard
├── requirements.txt
├── docs/                    # GitHub Pages site: index.html + interactive plotly HTML
├── src/
│   ├── etf_universe.py      # ETF universe, segment families, duration buckets
│   ├── treasury_curve.py    # live Treasury par curve (FRED) + interpolation
│   ├── data_loader.py       # ETF data acquisition, yield and volatility computation
│   ├── analysis.py          # ranked summary + spread-to-curve construction
│   ├── viz.py                # static matplotlib charts (shared style, fixed color system)
│   ├── curve_history.py     # weekly Treasury curve 2005+ and USREC (FRED), 2s10s and inversion helpers
│   ├── scenarios.py         # rate-shock math: duration + convexity proxy, curve-shape shocks
│   ├── viz_interactive.py   # plotly charts: 3D yield surface, 2s10s history, scenario heatmap
│   └── bond_pricer.py       # standalone DCF / YTM / duration calculator
├── tests/                   # pytest suite (offline, synthetic inputs)
└── outputs/                  # generated PNG charts (created at runtime)
```

## Execution

```bash
pip install -r requirements.txt
python main.py
```

Requires an active internet connection. Individual ticker failures (e.g., transient rate limiting) are handled gracefully and excluded without interrupting the run. If a data source is entirely unreachable, the pipeline falls back to a clearly labeled synthetic sample so the codebase remains reviewable end-to-end.

## Testing

```bash
pip install -r requirements.txt
pytest
```

The test suite (`tests/`) covers the bond pricing math, the scenario math (sign, convexity asymmetry, zero shock, floating-rate funds, curve-shape interpolation), the 2s10s and inversion-detection helpers, and analysis logic exhaustively — par pricing, the price/yield relationship, yield-to-maturity round-tripping, Macaulay/modified duration, treasury curve interpolation, and the yield-per-vol ranking in `analysis.py` — all against synthetic, hand-verifiable inputs. Live data-fetching functions (`load_etf_data`'s and `load_treasury_curve`'s network paths) are excluded from unit tests since they depend on Yahoo Finance and FRED being reachable; they are exercised manually by running `main.py`.

## Output

**U.S. Treasury par yield curve — the second live data source**

![Treasury Curve](outputs/treasury_curve.png)

**Yield versus volatility across the universe**

![Yield vs Vol](outputs/yield_vs_vol.png)

**Relative value versus the live Treasury curve**

![Spread to Treasury](outputs/spread_to_treasury.png)

**Current yield versus own trailing history**

![Yield Percentile](outputs/yield_percentile.png)

## Live dashboard

An interactive Streamlit dashboard (`app.py`) sits on top of the same pipeline — filterable ranking table by segment family, the Treasury curve, an interactive yield-vs-volatility scatter, the spread-to-curve and percentile charts, and a per-ticker trailing-yield drill-down.

```bash
streamlit run app.py
```

## Interactive charts

Published at https://bettuzzim.github.io/fixed-income-relative-value/ (source in `docs/`, rebuilt by `python main.py`):

- **Yield-curve surface** — maturity x date x yield, monthly averages of the weekly data since 2005. For display only, each month's curve is linearly interpolated onto an even grid in the square root of maturity, so the short end gets room and the surface renders continuously; every observed tenor is kept exactly, and no analysis uses the interpolated points.
- **2s10s history** — recession shading from FRED `USREC`; the longest inversion is annotated with its computed length and trough.
- **Rate-shock heatmap** — estimated ETF price change by scenario, rows sorted by duration.

![2s10s spread history](outputs/spread_2s10s.png)

![Rate-shock heatmap](outputs/rate_shock_heatmap.png)

PNG export uses `kaleido` (needs a local Chrome/Chromium); if it is unavailable the HTML files are still written. If FRED is unreachable, the history charts are skipped with a message and the rest of the pipeline continues.

## Scenario model (`src/scenarios.py`)

For each fund, with yield shock `dy` (decimal):

```
price change ~= -D * dy + 0.5 * C * dy^2,   C = D * (D + 1)
```

- `D` is the fund's approximate duration bucket from `etf_universe.py`.
- The convexity proxy `D * (D + 1)` (years squared) approximates a zero-coupon bond's `T(T+1)/(1+y)^2`; for a 10-year par coupon bond it gives about 72 against a true value near 75. It is bucket-based, not a fund-level figure. It guarantees the expected asymmetry: a -100 bp move gains more than a +100 bp move loses.
- Scenarios: parallel -200, -100, +100, +200 bp; bear steepener (0 bp at durations of 2 years or less, +100 bp at 10 years or more, linear between); bull flattener (-25 bp short, -100 bp long, same interpolation). Mapping duration to a point on the curve is a simplification of key-rate durations.

Limitations specific to this model: duration buckets are rounded factsheet figures, not live values; credit spreads are held constant (high-yield and EM funds typically widen when rates rise sharply, so the true downside there differs); callable and prepayable assets (agency MBS, preferreds, some corporates) have negative convexity that this proxy does not capture; local-currency and international funds also carry FX risk; TIPS are shown as if real and nominal yields moved together; carry, fees and tracking error are ignored. The output is a first-order sensitivity estimate, not a forecast.

## Methodology notes and limitations

- **ETF distribution yield as a proxy for yield-to-maturity.** Trailing twelve-month distribution yield is a standard practitioner approximation, but it reflects dividends already paid rather than the fund's current portfolio yield-to-maturity, and can be distorted by special distributions or portfolio turnover. Provider-reported SEC yield or YTM would be more precise where reliably available.
- **Realized volatility as a proxy for duration risk.** Price volatility captures interest-rate and credit risk jointly, not duration in isolation. It is a practical risk measure, not a substitute for provider-published effective duration.
- **Approximate, static duration buckets.** The `approx_duration_yrs` used to compute each fund's spread to the Treasury curve is a rounded illustrative figure based on published fund factsheets at the time of writing, not a live number — a fund's actual effective duration moves with rates and portfolio composition. The spread-to-curve metric should be read as directionally informative, not to the basis point.
- **Chart color and colorblind accessibility.** The yield-vs-volatility bubble chart color-codes 8 broad segment families. Every point is also directly labeled with its ticker, so identification never depends on color alone — but with 8 categories in one scatter, a colorblind reader relying on hue alone could still confuse two of them (capping the view to 3 families or faceting into small multiples would close this gap fully; not done here to keep one readable overview chart). The percentile and spread-to-curve charts use a validated two-color diverging scheme (blue = cheap side, red = rich side) rather than an arbitrary red/green choice.
- **USD-centric universe.** The current universe is predominantly USD-denominated and US-listed. Extension to EUR-denominated instruments (Bund, OAT, BTP) is a natural next step for a euro-based mandate.
- **Historical window.** The three-year lookback used for percentile ranking is a modeling choice; a different window would shift the classification of "rich" versus "cheap".
- **Not investment advice.** This is a demonstration of relative-value methodology applied to live, multi-source data, not a portfolio recommendation.

## Tech stack

Python · pandas · numpy · yfinance · FRED (public CSV) · matplotlib · plotly (+ kaleido) · streamlit

## Author

Marco Bettuzzi
Economics and Statistics, University of Turin
[github.com/bettuzzim](https://github.com/bettuzzim)
