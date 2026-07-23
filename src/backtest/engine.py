"""Monthly backtest engine with execution lag, weight drift, and transaction
costs computed off drifted (not target) pre-trade weights.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class BacktestResult:
    gross_returns: pd.Series
    net_returns: pd.Series
    executed_weights: pd.DataFrame
    turnover: pd.Series
    costs: pd.Series
    nav: pd.Series


def run_backtest(
    prices: pd.DataFrame,
    target_weights: pd.DataFrame,
    cost_bps: float,
    execution_lag: int = 1,
    cash_ticker: str = "BIL",
) -> BacktestResult:
    """target_weights: decision_month_end-indexed weights decided using only
    information available at that date. They are shifted forward by
    `execution_lag` periods before being applied to returns, so the return
    realized in month m uses weights decided `execution_lag` months earlier
    — never the weights decided using that same month's information.
    """
    monthly_prices = prices.resample("ME").last()
    monthly_returns = monthly_prices.pct_change()

    cols = target_weights.columns.intersection(monthly_returns.columns)
    weights = target_weights[cols].reindex(monthly_returns.index)
    returns = monthly_returns[cols]

    executed_weights = weights.shift(execution_lag)

    # A weight allocated to an asset with a missing return (not yet listed,
    # data gap) is an unexecutable trade, not a zero-return holding. Flag
    # the whole row NaN rather than letting a naive sum silently treat the
    # missing leg as a zero contribution.
    unexecutable = ((executed_weights.fillna(0) != 0) & returns.isna()).any(axis=1)
    gross_returns = (executed_weights * returns).sum(axis=1, min_count=1)
    gross_returns[unexecutable] = np.nan

    prior_weights = weights.shift(1).copy()
    if len(prior_weights) > 0:
        first_valid = weights.first_valid_index()
        if first_valid is not None:
            initial = pd.Series(0.0, index=cols)
            if cash_ticker in initial.index:
                initial[cash_ticker] = 1.0
            loc = prior_weights.index.get_loc(first_valid)
            prior_weights.iloc[loc] = initial

    drifted = prior_weights * (1 + returns)
    drift_sum = drifted.sum(axis=1)
    pre_trade_weight = drifted.div(drift_sum.replace(0, np.nan), axis=0)

    turnover = (weights - pre_trade_weight).abs().sum(axis=1, min_count=1)
    costs = cost_bps / 10_000 * turnover

    net_returns = gross_returns - costs.shift(execution_lag)

    nav = (1 + net_returns.fillna(0)).cumprod()

    return BacktestResult(
        gross_returns=gross_returns,
        net_returns=net_returns,
        executed_weights=executed_weights,
        turnover=turnover,
        costs=costs,
        nav=nav,
    )
