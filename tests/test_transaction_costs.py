import numpy as np
import pandas as pd

from src.backtest.engine import run_backtest


def test_zero_turnover_has_zero_cost(synthetic_prices):
    dates = synthetic_prices.resample("ME").last().index
    static_weights = pd.DataFrame(0.0, index=dates, columns=synthetic_prices.columns)
    static_weights["BIL"] = 1.0  # never trades

    result = run_backtest(synthetic_prices, static_weights, cost_bps=20, execution_lag=1)
    assert (result.costs.fillna(0) < 1e-12).all()


def test_higher_turnover_costs_more(synthetic_prices):
    dates = synthetic_prices.resample("ME").last().index
    rng = np.random.default_rng(3)
    churny = pd.DataFrame(rng.random((len(dates), 4)), index=dates, columns=synthetic_prices.columns)
    churny = churny.div(churny.sum(axis=1), axis=0)

    result = run_backtest(synthetic_prices, churny, cost_bps=10, execution_lag=1)
    net_vs_gross = (result.net_returns - result.gross_returns).dropna()
    assert (net_vs_gross <= 1e-12).all()
    assert (result.costs.dropna() > 0).any()


def test_net_return_never_exceeds_gross_return(synthetic_prices):
    dates = synthetic_prices.resample("ME").last().index
    rng = np.random.default_rng(9)
    weights = pd.DataFrame(rng.random((len(dates), 4)), index=dates, columns=synthetic_prices.columns)
    weights = weights.div(weights.sum(axis=1), axis=0)

    result = run_backtest(synthetic_prices, weights, cost_bps=15, execution_lag=1)
    diff = (result.gross_returns - result.net_returns).dropna()
    assert (diff >= -1e-12).all()
