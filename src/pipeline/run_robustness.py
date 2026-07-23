"""Ablation ladder (A1-A4), transaction-cost sensitivity, parameter
robustness grid, and block-bootstrap confidence intervals — handbook
sections 5.6, 6.4, and 7.1. Reads data/processed/features_monthly.parquet
and data/raw/prices_daily.parquet, writes CSVs to data/processed/robustness/.
"""
from __future__ import annotations

import argparse
import copy
from pathlib import Path

import pandas as pd
import yaml

from src.backtest.engine import run_backtest
from src.evaluation.metrics import (
    block_bootstrap_ci,
    cagr,
    max_drawdown,
    paired_diff_bootstrap_ci,
    performance_summary,
    sharpe_ratio,
)
from src.features.regime import classify_regime
from src.features.signals import build_monthly_features
from src.portfolio import benchmarks as bm
from src.portfolio.weights import generate_target_weights

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
ROBUSTNESS_DIR = PROCESSED_DIR / "robustness"


def _run_variant(prices, macro, features, monthly_returns, daily_returns, strategy_config, assets_config,
                  cash_ticker, use_conditional_score=True, use_momentum_filter=True, use_vol_scaling=True,
                  cost_bps=None):
    regime = features["regime"]
    cost = strategy_config["transaction_cost_bps"] if cost_bps is None else cost_bps
    weights = generate_target_weights(
        features, monthly_returns, regime, strategy_config,
        cash_ticker=cash_ticker,
        daily_returns=daily_returns if use_vol_scaling else None,
        use_conditional_score=use_conditional_score,
        use_momentum_filter=use_momentum_filter,
    )
    result = run_backtest(prices, weights, cost_bps=cost, execution_lag=strategy_config["execution_lag_periods"], cash_ticker=cash_ticker)
    return result


def run_ablation_ladder(prices, macro, features, monthly_returns, daily_returns, strategy_config, assets_config, cash_ticker) -> pd.DataFrame:
    variants = {
        "A1_inverse_vol_only": dict(use_conditional_score=False, use_momentum_filter=False, use_vol_scaling=False),
        "A2_plus_conditional": dict(use_conditional_score=True, use_momentum_filter=False, use_vol_scaling=False),
        "A3_plus_momentum": dict(use_conditional_score=True, use_momentum_filter=True, use_vol_scaling=False),
        "A4_plus_vix_scaling": dict(use_conditional_score=True, use_momentum_filter=True, use_vol_scaling=True),
    }
    rows = {}
    for name, kwargs in variants.items():
        result = _run_variant(prices, macro, features, monthly_returns, daily_returns, strategy_config, assets_config, cash_ticker, **kwargs)
        rows[name] = performance_summary(result.net_returns, turnover=result.turnover)
    return pd.DataFrame(rows).T


def run_cost_sensitivity(prices, macro, features, monthly_returns, daily_returns, strategy_config, assets_config, cash_ticker, grid=(0, 5, 10, 20)) -> pd.DataFrame:
    rows = {}
    for cost_bps in grid:
        result = _run_variant(prices, macro, features, monthly_returns, daily_returns, strategy_config, assets_config, cash_ticker, cost_bps=cost_bps)
        rows[cost_bps] = performance_summary(result.net_returns, turnover=result.turnover)
    df = pd.DataFrame(rows).T
    df.index.name = "cost_bps"
    return df


def run_parameter_grid(prices, macro, strategy_config, assets_config, cash_ticker, grid: dict) -> pd.DataFrame:
    rows = []
    for param_name, values in grid.items():
        for value in values:
            cfg = copy.deepcopy(strategy_config)
            cfg[param_name] = value
            features = build_monthly_features(prices, macro, cfg)
            features["regime"] = classify_regime(features, cfg)
            monthly_returns = prices.resample("ME").last().pct_change()
            daily_returns = prices.pct_change()
            result = _run_variant(prices, macro, features, monthly_returns, daily_returns, cfg, assets_config, cash_ticker)
            summary = performance_summary(result.net_returns, turnover=result.turnover)
            rows.append({"parameter": param_name, "value": value, **summary})
    return pd.DataFrame(rows)


def run_walk_forward(prices, macro, strategy_config, assets_config, cash_ticker, windows: list[tuple[str, str]]) -> pd.DataFrame:
    rows = {}
    for start, end in windows:
        window_prices = prices.loc[:end]
        features = build_monthly_features(window_prices, macro, strategy_config)
        features["regime"] = classify_regime(features, strategy_config)
        monthly_returns = window_prices.resample("ME").last().pct_change()
        daily_returns = window_prices.pct_change()
        result = _run_variant(window_prices, macro, features, monthly_returns, daily_returns, strategy_config, assets_config, cash_ticker)
        window_returns = result.net_returns.loc[start:end]
        label = f"{start}_to_{end}"
        rows[label] = performance_summary(window_returns, turnover=result.turnover.loc[start:end])
    return pd.DataFrame(rows).T


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/strategy.yaml")
    parser.add_argument("--assets-config", default="config/assets.yaml")
    args = parser.parse_args()

    with open(args.config) as f:
        full_config = yaml.safe_load(f)
    strategy_config = full_config["strategy"]
    robustness_grid = full_config.get("robustness_grid", {})
    with open(args.assets_config) as f:
        assets_config = yaml.safe_load(f)
    cash_ticker = assets_config.get("cash_ticker", "BIL")

    prices = pd.read_parquet(RAW_DIR / "prices_daily.parquet")
    backtest_start = assets_config.get("backtest_start")
    if backtest_start:
        prices = prices[prices.index >= backtest_start]
    macro = pd.read_parquet(RAW_DIR / "macro_raw.parquet")

    features = pd.read_parquet(PROCESSED_DIR / "features_monthly.parquet")
    monthly_returns = prices.resample("ME").last().pct_change()
    daily_returns = prices.pct_change()

    ROBUSTNESS_DIR.mkdir(parents=True, exist_ok=True)

    ablation = run_ablation_ladder(prices, macro, features, monthly_returns, daily_returns, strategy_config, assets_config, cash_ticker)
    ablation.to_csv(ROBUSTNESS_DIR / "ablation_ladder.csv")
    print("=== Ablation ladder (A1 -> A4) ===")
    print(ablation[["CAGR", "Sharpe", "Max Drawdown", "avg_monthly_turnover"]].round(4))

    cost_grid = tuple(robustness_grid.get("transaction_cost_bps", [0, 5, 10, 20]))
    cost_sensitivity = run_cost_sensitivity(prices, macro, features, monthly_returns, daily_returns, strategy_config, assets_config, cash_ticker, grid=cost_grid)
    cost_sensitivity.to_csv(ROBUSTNESS_DIR / "cost_sensitivity.csv")
    print("\n=== Cost sensitivity ===")
    print(cost_sensitivity[["CAGR", "Sharpe", "Max Drawdown"]].round(4))

    param_grid = {k: v for k, v in robustness_grid.items() if k != "transaction_cost_bps"}
    if param_grid:
        param_results = run_parameter_grid(prices, macro, strategy_config, assets_config, cash_ticker, param_grid)
        param_results.to_csv(ROBUSTNESS_DIR / "parameter_grid.csv", index=False)
        print("\n=== Parameter robustness grid ===")
        print(param_results[["parameter", "value", "CAGR", "Sharpe", "Max Drawdown"]].round(4))

    sample_split = full_config.get("sample_split", {})
    dev_start, dev_end = sample_split.get("development", ["2008-01-01", "2015-12-31"])
    val_start, val_end = sample_split.get("validation", ["2016-01-01", "2019-12-31"])
    final_start = sample_split.get("final_test", ["2020-01-01", None])[0]
    final_end = str(prices.index.max().date())
    windows = [
        (dev_start, dev_end),
        (val_start, val_end),
        (final_start, final_end),
    ]
    wf = run_walk_forward(prices, macro, strategy_config, assets_config, cash_ticker, windows)
    wf.to_csv(ROBUSTNESS_DIR / "walk_forward_windows.csv")
    print("\n=== Walk-forward windows (development / validation / final test) ===")
    print(wf[["CAGR", "Sharpe", "Max Drawdown", "avg_monthly_turnover"]].round(4))

    strategy_result = _run_variant(prices, macro, features, monthly_returns, daily_returns, strategy_config, assets_config, cash_ticker)
    sixty_forty_weights = bm.sixty_forty_weights(monthly_returns.index, list(prices.columns), equity="SPY", bond="IEF")
    benchmark_result = run_backtest(prices, sixty_forty_weights, cost_bps=strategy_config["transaction_cost_bps"], execution_lag=strategy_config["execution_lag_periods"], cash_ticker=cash_ticker)

    cagr_ci = block_bootstrap_ci(strategy_result.net_returns, stat_fn=cagr)
    sharpe_ci = block_bootstrap_ci(strategy_result.net_returns, stat_fn=sharpe_ratio)
    mdd_ci = block_bootstrap_ci(strategy_result.net_returns, stat_fn=max_drawdown)
    diff_mdd_ci = paired_diff_bootstrap_ci(strategy_result.net_returns, benchmark_result.net_returns, stat_fn=max_drawdown)
    diff_sharpe_ci = paired_diff_bootstrap_ci(strategy_result.net_returns, benchmark_result.net_returns, stat_fn=sharpe_ratio)

    bootstrap_summary = pd.DataFrame({
        "CAGR": cagr_ci,
        "Sharpe": sharpe_ci,
        "Max Drawdown": mdd_ci,
        "Max Drawdown vs 60/40 (diff)": diff_mdd_ci,
        "Sharpe vs 60/40 (diff)": diff_sharpe_ci,
    }).T
    bootstrap_summary.to_csv(ROBUSTNESS_DIR / "bootstrap_confidence_intervals.csv")
    print("\n=== Block bootstrap confidence intervals (90%) ===")
    print(bootstrap_summary.round(4))

    print(f"\nSaved robustness artifacts to {ROBUSTNESS_DIR}")


if __name__ == "__main__":
    main()
