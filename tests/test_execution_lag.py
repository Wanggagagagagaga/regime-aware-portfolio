import numpy as np
import pandas as pd

from src.backtest.engine import run_backtest


def test_executed_weights_are_lagged_target_weights(synthetic_prices):
    dates = synthetic_prices.resample("ME").last().index
    rng = np.random.default_rng(0)
    raw = pd.DataFrame(rng.random((len(dates), 4)), index=dates, columns=synthetic_prices.columns)
    target_weights = raw.div(raw.sum(axis=1), axis=0)

    result = run_backtest(synthetic_prices, target_weights, cost_bps=5, execution_lag=1)

    shifted = target_weights.shift(1)
    aligned = result.executed_weights.dropna(how="all")
    for date in aligned.index[5:20]:
        pd.testing.assert_series_equal(
            result.executed_weights.loc[date], shifted.loc[date], check_names=False
        )


def test_signal_at_t_does_not_affect_return_at_or_before_t(synthetic_prices):
    dates = synthetic_prices.resample("ME").last().index
    target_weights = pd.DataFrame(0.0, index=dates, columns=synthetic_prices.columns)
    target_weights["BIL"] = 1.0

    baseline = run_backtest(synthetic_prices, target_weights, cost_bps=0, execution_lag=1)

    perturbed = target_weights.copy()
    perturb_date = dates[30]
    perturbed.loc[perturb_date, "BIL"] = 0.0
    perturbed.loc[perturb_date, "SPY"] = 1.0
    perturbed_result = run_backtest(synthetic_prices, perturbed, cost_bps=0, execution_lag=1)

    unaffected = baseline.gross_returns.index[baseline.gross_returns.index <= perturb_date]
    pd.testing.assert_series_equal(
        baseline.gross_returns.loc[unaffected],
        perturbed_result.gross_returns.loc[unaffected],
    )

    next_date = dates[31]
    assert baseline.gross_returns.loc[next_date] != perturbed_result.gross_returns.loc[next_date]
