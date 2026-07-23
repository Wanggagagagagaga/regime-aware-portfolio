"""Static benchmark weight generators (section 6.1 of the handbook)."""
from __future__ import annotations

import pandas as pd


def buy_and_hold_weights(index: pd.DatetimeIndex, columns: list[str], ticker: str = "SPY") -> pd.DataFrame:
    w = pd.DataFrame(0.0, index=index, columns=columns)
    w[ticker] = 1.0
    return w


def sixty_forty_weights(index: pd.DatetimeIndex, columns: list[str], equity: str = "SPY", bond: str = "IEF") -> pd.DataFrame:
    w = pd.DataFrame(0.0, index=index, columns=columns)
    w[equity] = 0.6
    w[bond] = 0.4
    return w


def equal_weight_weights(index: pd.DatetimeIndex, columns: list[str], cash_ticker: str = "BIL") -> pd.DataFrame:
    risky = [c for c in columns if c != cash_ticker]
    w = pd.DataFrame(0.0, index=index, columns=columns)
    w[risky] = 1.0 / len(risky)
    return w


def risk_parity_weights(prices: pd.DataFrame, columns: list[str], window_days: int = 63, cash_ticker: str = "BIL") -> pd.DataFrame:
    """Simplified risk parity: monthly weights proportional to inverse of
    trailing realized volatility (not full inverse-covariance risk parity).
    """
    risky = [c for c in columns if c != cash_ticker]
    daily_ret = prices[risky].pct_change()
    vol = daily_ret.rolling(window_days).std()
    inv_vol = 1.0 / vol
    monthly_inv_vol = inv_vol.resample("ME").last()
    weights = monthly_inv_vol.div(monthly_inv_vol.sum(axis=1), axis=0)

    w = pd.DataFrame(0.0, index=weights.index, columns=columns)
    w[risky] = weights
    return w
