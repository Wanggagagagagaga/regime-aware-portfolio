import pandas as pd

from src.features.regime import classify_regime
from src.features.signals import build_monthly_features
from src.portfolio.weights import generate_target_weights


def _build(synthetic_prices, synthetic_macro, strategy_config):
    features = build_monthly_features(synthetic_prices, synthetic_macro, strategy_config)
    regime = classify_regime(features, strategy_config)
    monthly_returns = synthetic_prices.resample("ME").last().pct_change()
    daily_returns = synthetic_prices.pct_change()
    weights = generate_target_weights(
        features, monthly_returns, regime, strategy_config,
        cash_ticker="BIL", daily_returns=daily_returns,
    )
    return weights


def test_weights_sum_to_one(synthetic_prices, synthetic_macro, strategy_config):
    weights = _build(synthetic_prices, synthetic_macro, strategy_config)
    valid_rows = weights.dropna(how="all")
    totals = valid_rows.sum(axis=1)
    assert ((totals - 1.0).abs() < 1e-8).all()


def test_no_asset_exceeds_cap(synthetic_prices, synthetic_macro, strategy_config):
    weights = _build(synthetic_prices, synthetic_macro, strategy_config)
    risky = weights.drop(columns=["BIL"])
    max_weight = strategy_config["max_asset_weight"]
    assert (risky <= max_weight + 1e-8).all().all()


def test_no_negative_weights(synthetic_prices, synthetic_macro, strategy_config):
    weights = _build(synthetic_prices, synthetic_macro, strategy_config)
    assert (weights >= -1e-8).all().all()
