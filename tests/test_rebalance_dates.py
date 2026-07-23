import pandas as pd
from pandas.tseries.offsets import MonthEnd

from src.features.regime import classify_regime
from src.features.signals import build_monthly_features
from src.portfolio.weights import generate_target_weights


def test_feature_index_is_month_end_only(synthetic_prices, synthetic_macro, strategy_config):
    features = build_monthly_features(synthetic_prices, synthetic_macro, strategy_config)
    for d in features.index:
        assert d == d + MonthEnd(0), f"{d} is not a month-end date"


def test_weight_changes_only_occur_at_month_end(synthetic_prices, synthetic_macro, strategy_config):
    features = build_monthly_features(synthetic_prices, synthetic_macro, strategy_config)
    regime = classify_regime(features, strategy_config)
    monthly_returns = synthetic_prices.resample("ME").last().pct_change()
    daily_returns = synthetic_prices.pct_change()
    weights = generate_target_weights(
        features, monthly_returns, regime, strategy_config,
        cash_ticker="BIL", daily_returns=daily_returns,
    )
    for d in weights.index:
        assert d == d + MonthEnd(0)
    assert weights.index.is_monotonic_increasing
    assert weights.index.equals(features.index)
