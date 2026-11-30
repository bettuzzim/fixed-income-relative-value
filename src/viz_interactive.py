"""
viz_interactive.py
--------------------
Interactive plotly charts (HTML in docs/, static PNG in outputs/):

  1. 3D yield-curve surface   - maturity x date (decimal year) x yield
  2. 2s10s spread history     - NBER recession shading, longest inversion
                                annotated with measured length and depth
  3. Rate-shock heatmap       - estimated ETF price change by scenario

Every number shown on a chart is computed from the data passed in.
PNG export needs `kaleido`; if it is missing the HTML is still written.
"""

import numpy as np
import plotly.graph_objects as go

from src.curve_history import (compute_2s10s, find_inversions,
                               recession_spans, decimal_year)

FONT = dict(family="Helvetica, Arial, sans-serif", size=13, color="#1f1f1f")
INK = "#1f1f1f"
MUTED = "#6b6b6b"
BLUE = "#2a78d6"
RED = "#c8412f"


def _save(fig, html_path, png_path, width=1400, height=900):
    fig.write_html(html_path, include_plotlyjs="cdn", full_html=True)
    try:
        fig.write_image(png_path, width=width, height=height, scale=1)
    except Exception as e:  # kaleido/Chrome missing
        print(f"[viz_interactive] PNG export skipped for {png_path} "
              f"({type(e).__name__}: {e})")


def _fmt_range(start, end):
    return f"{start:%b %Y} to {end:%b %Y}"


def inversion_summary(curve_df, min_weeks=4):
    """Longest inversion of 10y-2y in the history, or None."""
    inv = find_inversions(compute_2s10s(curve_df), min_weeks)
    return max(inv, key=lambda d: d["weeks"]) if inv else None


# ---------------------------------------------------------------- 1. surface
def plot_yield_surface(curve_df, html_path, png_path):
    """Monthly-average curve, re-sampled on an even grid in sqrt(maturity).

    The raw par curve has 11 unevenly spaced tenors (1m to 30y), which renders
    as thin ribbons in 3D. Linear interpolation onto 48 points evenly spaced in
    sqrt(maturity) keeps every observed tenor exact, gives the short end the
    room it needs (that is where 2009-15 and the 2022 hikes happened), and
    produces a continuous surface. Interpolation is for display only; no
    analysis uses the interpolated points.
    """
    monthly = curve_df.resample("ME").mean().dropna()
    tenors = np.array(monthly.columns, dtype=float)
    grid_s = np.linspace(np.sqrt(tenors.min()), np.sqrt(tenors.max()), 48)
    grid = grid_s ** 2
    z = np.vstack([np.interp(grid, tenors, row) for row in monthly.to_numpy()])
    years = decimal_year(monthly.index)
    custom = np.tile(grid, (len(years), 1))
    last = monthly.index.max()

    fig = go.Figure(go.Surface(
        x=grid_s, y=years, z=z, customdata=custom, colorscale="Viridis",
        cmin=0, cmax=float(np.ceil(np.nanmax(z))),
        contours=dict(z=dict(show=True, usecolormap=False,
                             color="rgba(255,255,255,0.35)", width=1,
                             start=0, end=7, size=1)),
        lighting=dict(ambient=0.65, diffuse=0.7, specular=0.1,
                      roughness=0.6, fresnel=0.1),
        colorbar=dict(title=dict(text="Yield (%)"), thickness=14, len=0.55, x=0.9),
        hovertemplate=("Maturity %{customdata:.2f}y<br>Date %{y:.2f}"
                       "<br>Yield %{z:.2f}%<extra></extra>"),
    ))
    tick_m = [0.25, 1, 2, 5, 10, 20, 30]
    fig.update_layout(
        title=dict(text=("U.S. Treasury par yield curve, monthly average, "
                         f"2005 to {last:%B %Y}"),
                   x=0.02, font=dict(size=20)),
        font=FONT, paper_bgcolor="white", margin=dict(l=0, r=0, t=60, b=0),
        scene=dict(
            xaxis=dict(title="Maturity (years)",
                       tickvals=list(np.sqrt(tick_m)),
                       ticktext=["3m", "1", "2", "5", "10", "20", "30"],
                       backgroundcolor="#f4f4f4", gridcolor="#d9d9d9"),
            yaxis=dict(title="", tickvals=list(range(2006, last.year + 1, 4)),
                       backgroundcolor="#f4f4f4", gridcolor="#d9d9d9"),
            zaxis=dict(title="Yield (%)", range=[0, 6],
                       backgroundcolor="#f4f4f4", gridcolor="#d9d9d9"),
            aspectmode="manual", aspectratio=dict(x=0.9, y=2.0, z=0.75),
            camera=dict(eye=dict(x=-1.75, y=-1.65, z=1.0),
                        center=dict(x=0.0, y=0.0, z=-0.12)),
        ),
    )
    _save(fig, html_path, png_path, width=1400, height=850)
    return fig


# --------------------------------------------------------------- 2. 2s10s
def plot_2s10s(curve_df, recession, html_path, png_path):
    s = compute_2s10s(curve_df)
    fig = go.Figure()
    for a, b in recession_spans(recession):
        if b >= s.index[0]:
            fig.add_vrect(x0=a, x1=b, fillcolor="#9a9a9a", opacity=0.25,
                          line_width=0, layer="below")
    fig.add_trace(go.Scatter(x=s.index, y=s.values, mode="lines",
                             line=dict(color=BLUE, width=2), name="10y minus 2y",
                             hovertemplate="%{x|%d %b %Y}: %{y:.2f} pp<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=INK, width=1))
    invs = find_inversions(s)
    top = max(invs, key=lambda d: d["weeks"], default=None)
    # shade every inversion in red; annotate the longest
    for d in invs:
        fig.add_vrect(x0=d["start"], x1=d["end"], fillcolor=RED, opacity=0.12,
                      line_width=0, layer="below")
    if top:
        months = round(top["weeks"] / 52.1775 * 12)
        fig.add_annotation(
            x=top["min_date"], y=top["min_spread"], ax=-250, ay=10,
            text=(f"<b>Longest inversion: {_fmt_range(top['start'], top['end'])}</b><br>"
                  f"{top['weeks']} weeks (~{months} months), trough "
                  f"{top['min_spread'] * 100:.0f} bp on {top['min_date']:%b %Y}"),
            showarrow=True, arrowhead=2, arrowcolor=RED, align="left",
            bgcolor="white", bordercolor=RED, font=dict(size=13, color=INK))
    last = s.iloc[-1]
    fig.add_annotation(x=s.index[-1], y=last, ax=-30, ay=-90, showarrow=True,
                       arrowcolor=MUTED,
                       text=f"Latest ({s.index[-1]:%d %b %Y}): {last * 100:+.0f} bp",
                       bgcolor="white", font=dict(size=12, color=INK))
    fig.update_layout(
        title=dict(text="2s10s Treasury spread (10y minus 2y), weekly. Grey = NBER recession; "
                        "red = inverted 4+ weeks", x=0.02, font=dict(size=17)),
        font=FONT, paper_bgcolor="white", plot_bgcolor="white", showlegend=False,
        margin=dict(l=70, r=30, t=70, b=50),
        yaxis=dict(title="Spread (percentage points)", gridcolor="#e6e6e6",
                   zeroline=False),
        xaxis=dict(gridcolor="#f0f0f0"), hovermode="x")
    _save(fig, html_path, png_path)
    return fig


# ---------------------------------------------------------------- 3. heatmap
def plot_scenario_heatmap(table, html_path, png_path, labels=None):
    """table: DataFrame from scenarios.scenario_table (rows sorted by duration).
    labels: optional {ticker: 'TICKER (D.Dy)'} for row labels."""
    rows = [labels.get(t, t) if labels else t for t in table.index]
    z = table.to_numpy()
    bound = float(np.nanmax(np.abs(z)))
    fig = go.Figure(go.Heatmap(
        z=z, x=[c.replace(" (", "<br>(") for c in table.columns], y=rows,
        zmin=-bound, zmax=bound, zmid=0, colorscale="RdBu",
        text=[[f"{v:+.1f}" for v in r] for r in z], texttemplate="%{text}",
        textfont=dict(size=11),
        colorbar=dict(title=dict(text="Price change (%)"), thickness=14),
        hovertemplate="%{y}<br>%{x}<br>%{z:+.2f}%<extra></extra>"))
    fig.update_layout(
        title=dict(text="Estimated ETF price change under rate shocks (duration + convexity, "
                        "no spread change)", x=0.02, font=dict(size=17)),
        font=FONT, paper_bgcolor="white", plot_bgcolor="white",
        margin=dict(l=110, r=30, t=70, b=90),
        yaxis=dict(autorange="reversed", title="ETF (sorted by duration, short at top)",
                   dtick=1, tickfont=dict(size=11)),
        xaxis=dict(side="bottom"))
    _save(fig, html_path, png_path, width=1400, height=1000)
    return fig
