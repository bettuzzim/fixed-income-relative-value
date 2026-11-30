import pytest

from src.scenarios import (convexity_proxy, price_change_pct,
                           shock_at_duration, scenario_table, SCENARIOS)
from src.etf_universe import ETF_UNIVERSE


def test_zero_shock_gives_zero():
    for d in (0.1, 2, 7.4, 16.5):
        assert price_change_pct(d, 0) == 0


def test_signs():
    assert price_change_pct(7, 100) < 0
    assert price_change_pct(7, -100) > 0


def test_convexity_asymmetry():
    for d in (2, 7.4, 16.5):
        assert price_change_pct(d, -100) > abs(price_change_pct(d, 100))


def test_first_order_matches_duration_for_small_shock():
    assert price_change_pct(5, 1) == pytest.approx(-0.05, abs=1e-3)


def test_longer_duration_moves_more():
    assert abs(price_change_pct(16.5, 200)) > abs(price_change_pct(4.4, 200))


def test_floating_rate_near_zero():
    assert abs(price_change_pct(ETF_UNIVERSE["FLOT"]["approx_duration_yrs"], 200)) < 0.5
    assert abs(price_change_pct(ETF_UNIVERSE["BKLN"]["approx_duration_yrs"], -200)) < 1.0


def test_convexity_proxy_increases_with_duration():
    assert convexity_proxy(10) > convexity_proxy(5) > 0


def test_shock_interpolation():
    assert shock_at_duration(0.5, 0, 100) == 0
    assert shock_at_duration(20, 0, 100) == 100
    assert shock_at_duration(6, 0, 100) == pytest.approx(50)


def test_scenario_table_shape_sort_and_steepener():
    durs = {k: v["approx_duration_yrs"] for k, v in ETF_UNIVERSE.items()}
    t = scenario_table(durs)
    assert list(t.columns) == list(SCENARIOS)
    assert t.shape[0] == len(durs)
    assert durs[t.index[0]] <= durs[t.index[-1]]
    steep = "Bear steepener (0 short / +100 long)"
    assert t.loc["SGOV", steep] == pytest.approx(0, abs=1e-6)
    assert t.loc["TLT", steep] < t.loc["IEF", steep] < 0
    assert t.loc["TLT", "Bull flattener (-25 short / -100 long)"] > 0
