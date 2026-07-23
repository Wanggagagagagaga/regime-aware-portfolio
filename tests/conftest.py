import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def synthetic_prices():
    rng = np.random.default_rng(42)
    dates = pd.date_range("2010-01-01", "2019-12-31", freq="B")
    tickers = ["SPY", "IEF", "GLD", "BIL"]
    prices = {}
    for i, t in enumerate(tickers):
        drift = 0.0002 + 0.0001 * i
        shocks = rng.normal(drift, 0.01, size=len(dates))
        prices[t] = 100 * np.cumprod(1 + shocks)
    df = pd.DataFrame(prices, index=dates)
    df.index.name = "trading_date"
    return df


@pytest.fixture
def synthetic_prices_with_late_listing(synthetic_prices):
    """QQQ doesn't exist (NaN) until 2015."""
    df = synthetic_prices.copy()
    rng = np.random.default_rng(7)
    shocks = rng.normal(0.0003, 0.012, size=len(df))
    qqq = 100 * np.cumprod(1 + shocks)
    qqq = pd.Series(qqq, index=df.index)
    qqq.loc[:"2014-12-31"] = np.nan
    df["QQQ"] = qqq
    return df


@pytest.fixture
def synthetic_macro():
    dates = pd.date_range("2008-01-01", "2020-06-01", freq="MS")
    rng = np.random.default_rng(1)
    rows = []
    for sid, base in [("CPIAUCSL", 200.0), ("INDPRO", 90.0)]:
        level = base
        for d in dates:
            level *= 1 + rng.normal(0.0015, 0.002)
            rows.append({
                "observation_date": d,
                "release_available_date": d + pd.DateOffset(months=1),
                "series_id": sid,
                "value": level,
                "vintage_date": pd.NaT,
            })
    for sid, base, vol in [("DGS10", 2.5, 0.05), ("DGS2", 1.0, 0.05), ("VIXCLS", 18.0, 2.0)]:
        level = base
        for d in dates:
            level = max(0.5, level + rng.normal(0, vol))
            rows.append({
                "observation_date": d,
                "release_available_date": d,
                "series_id": sid,
                "value": level,
                "vintage_date": pd.NaT,
            })
    return pd.DataFrame(rows)


@pytest.fixture
def strategy_config():
    return {
        "rebalance_frequency": "monthly",
        "execution_lag_periods": 1,
        "target_volatility": 0.10,
        "max_asset_weight": 0.35,
        "minimum_cash_weight": 0.0,
        "transaction_cost_bps": 5,
        "momentum_lookback_months": 12,
        "skip_recent_months": 1,
        "volatility_window_days": 63,
        "macro_release_lag_months": 1,
        "regime_trend_window_months": 6,
        "vix_stress_zscore": 1.5,
        "vix_stress_scale_cap": 0.70,
        "conditional_score_weight": 0.6,
        "momentum_score_weight": 0.4,
        "random_seed": 42,
    }
