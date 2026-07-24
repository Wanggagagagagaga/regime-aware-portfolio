"""Monthly feature construction: macro trend inputs and per-asset signals.

All outputs are indexed by decision_month_end — the month-end date on which
a decision is made using only information available (already release-lagged
by src/data/macro.py) as of that date. See src/backtest/engine.py for how
the resulting weights are lagged one further period before being applied to
returns.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def exclude_incomplete_current_month(
    prices: pd.DataFrame,
    as_of: pd.Timestamp | str | None = None,
) -> pd.DataFrame:
    """Exclude observations from the still-open calendar month.

    ``resample("ME")`` labels a partial month with its future month-end date.
    That is appropriate for completed historical months but misleading during
    a live mid-month run. If the latest observation belongs to the calendar
    month containing ``as_of``, remove that month before forming signals.
    """
    if prices.empty:
        return prices
    as_of_ts = pd.Timestamp(as_of) if as_of is not None else pd.Timestamp.now()
    latest_period = prices.index.max().to_period("M")
    if latest_period == as_of_ts.to_period("M"):
        return prices[prices.index.to_period("M") < latest_period]
    return prices


def momentum_12_1(prices: pd.DataFrame, lookback_months: int = 12, skip_recent_months: int = 1) -> pd.DataFrame:
    """P(t-skip) / P(t-lookback) - 1 on month-end prices. Skips the most
    recent `skip_recent_months` to avoid the short-term reversal window."""
    month_end = prices.resample("ME").last()
    return month_end.shift(skip_recent_months) / month_end.shift(lookback_months) - 1


def realized_vol(prices: pd.DataFrame, window_days: int = 63) -> pd.DataFrame:
    """Annualized rolling volatility of daily returns, sampled at month end."""
    daily_ret = prices.pct_change()
    vol = daily_ret.rolling(window_days).std() * np.sqrt(252)
    return vol.resample("ME").last()


def cross_sectional_zscore(df: pd.DataFrame) -> pd.DataFrame:
    """Z-score across columns (assets) within each row (date)."""
    mean = df.mean(axis=1)
    std = df.std(axis=1)
    return df.sub(mean, axis=0).div(std, axis=0)


def expanding_zscore(df: pd.DataFrame | pd.Series, min_periods: int = 12):
    """Z-score each column against its own expanding history up to and
    including the current row — never uses future observations."""
    mean = df.expanding(min_periods=min_periods).mean()
    std = df.expanding(min_periods=min_periods).std()
    return (df - mean) / std


def _macro_wide_pit(macro: pd.DataFrame, as_of_index: pd.DatetimeIndex) -> pd.DataFrame:
    """Pivot long-form macro data to wide, then forward-fill onto a daily
    grid keyed by release_available_date so that reindexing onto month-end
    dates only ever picks up values that were actually available by then."""
    wide = macro.pivot_table(index="release_available_date", columns="series_id", values="value")
    wide = wide.sort_index()
    daily_index = pd.date_range(wide.index.min(), as_of_index.max(), freq="D")
    daily = wide.reindex(daily_index).ffill()
    return daily.resample("ME").last().reindex(as_of_index, method="ffill")


def build_monthly_features(prices: pd.DataFrame, macro: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Build the decision_month_end-indexed feature table.

    prices: daily adjusted close, index=trading_date, columns=tickers.
    macro: long-form output of download_macro_data (has release_available_date).
    config: the `strategy` section of config/strategy.yaml.
    """
    momentum_lookback = config["momentum_lookback_months"]
    skip_recent = config["skip_recent_months"]
    vol_window = config["volatility_window_days"]
    trend_window = config["regime_trend_window_months"]

    month_end_prices = prices.resample("ME").last()
    macro_monthly = _macro_wide_pit(macro, month_end_prices.index)

    inflation_yoy = macro_monthly["CPIAUCSL"].pct_change(12)
    growth_yoy = macro_monthly["INDPRO"].pct_change(12)

    inflation_trend = inflation_yoy - inflation_yoy.shift(1).rolling(trend_window).mean()
    growth_trend = growth_yoy - growth_yoy.shift(1).rolling(trend_window).mean()

    curve = macro_monthly["DGS10"] - macro_monthly["DGS2"]
    vix_z = expanding_zscore(macro_monthly["VIXCLS"], min_periods=12)

    mom = momentum_12_1(prices, momentum_lookback, skip_recent).add_prefix("momentum_12_1_")
    vol = realized_vol(prices, vol_window).add_prefix("vol_63d_")

    features = pd.DataFrame(index=month_end_prices.index)
    features.index.name = "decision_month_end"
    features["inflation_yoy"] = inflation_yoy
    features["growth_yoy"] = growth_yoy
    features["inflation_trend"] = inflation_trend
    features["growth_trend"] = growth_trend
    features["curve"] = curve
    features["vix_z"] = vix_z
    features = features.join(mom).join(vol)
    return features
