import numpy as np
import pandas as pd

from src.backtest.engine import run_backtest


def test_unlisted_asset_produces_nan_not_zero_return(synthetic_prices_with_late_listing):
    prices = synthetic_prices_with_late_listing
    monthly_returns = prices.resample("ME").last().pct_change()
    pre_listing = monthly_returns.loc[:"2014-12-31", "QQQ"]
    assert pre_listing.isna().all()


def test_backtest_does_not_silently_fill_pre_listing_returns(synthetic_prices_with_late_listing):
    prices = synthetic_prices_with_late_listing
    dates = prices.resample("ME").last().index
    weights = pd.DataFrame(0.0, index=dates, columns=prices.columns)
    weights["QQQ"] = 1.0  # fully allocated to an asset that doesn't exist yet

    result = run_backtest(prices, weights, cost_bps=5, execution_lag=1)
    pre_listing_dates = [d for d in result.gross_returns.index if d <= pd.Timestamp("2015-01-31")]
    assert result.gross_returns.loc[pre_listing_dates].isna().all()


def test_partial_row_nan_does_not_get_forward_filled_in_monthly_prices(synthetic_prices_with_late_listing):
    prices = synthetic_prices_with_late_listing
    monthly = prices.resample("ME").last()
    assert monthly.loc[:"2014-12-31", "QQQ"].isna().all()
    assert monthly.loc["2015-02-28":, "QQQ"].notna().all()
