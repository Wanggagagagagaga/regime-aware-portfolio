"""Reads data/processed/features_monthly.parquet and data/raw/prices_daily.parquet,
runs the regime-aware strategy plus four static benchmarks, and writes
nav curves, weights, and a performance summary table to data/processed/.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import yaml

from src.backtest.engine import run_backtest
from src.evaluation.metrics import performance_summary
from src.features.regime import classify_regime
from src.features.signals import exclude_incomplete_current_month
from src.portfolio import benchmarks as bm
from src.portfolio.weights import generate_target_weights

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/strategy.yaml")
    parser.add_argument("--assets-config", default="config/assets.yaml")
    args = parser.parse_args()

    with open(args.config) as f:
        strategy_config = yaml.safe_load(f)["strategy"]
    with open(args.assets_config) as f:
        assets_config = yaml.safe_load(f)

    cash_ticker = assets_config.get("cash_ticker", "BIL")
    cost_bps = strategy_config["transaction_cost_bps"]

    raw_prices = pd.read_parquet(RAW_DIR / "prices_daily.parquet")
    last_market_observation = raw_prices.index.max()
    prices = exclude_incomplete_current_month(raw_prices)
    evaluation_start = assets_config.get("evaluation_start", "2008-01-01")

    features = pd.read_parquet(PROCESSED_DIR / "features_monthly.parquet")
    regime = features["regime"]
    monthly_returns = prices.resample("ME").last().pct_change()
    daily_returns = prices.pct_change()

    strategy_weights = generate_target_weights(
        features, monthly_returns, regime, strategy_config,
        cash_ticker=cash_ticker, daily_returns=daily_returns,
    )

    dates = monthly_returns.index
    columns = list(prices.columns)
    benchmark_weights = {
        "Buy & Hold SPY": bm.buy_and_hold_weights(dates, columns, ticker="SPY"),
        "60/40": bm.sixty_forty_weights(dates, columns, equity="SPY", bond="IEF"),
        "Equal Weight": bm.equal_weight_weights(dates, columns, cash_ticker=cash_ticker),
        "Risk Parity (simplified)": bm.risk_parity_weights(prices, columns, cash_ticker=cash_ticker),
    }

    all_weights = {"Regime-Aware Strategy": strategy_weights, **benchmark_weights}
    results = {name: run_backtest(prices, w, cost_bps=cost_bps, execution_lag=strategy_config["execution_lag_periods"], cash_ticker=cash_ticker)
               for name, w in all_weights.items()}

    evaluation_returns = pd.DataFrame(
        {name: r.net_returns.loc[evaluation_start:] for name, r in results.items()}
    )
    nav_curves = (1 + evaluation_returns.fillna(0)).cumprod()

    summary_rows = {}
    benchmark_returns = evaluation_returns["60/40"]
    risk_free_returns = prices[cash_ticker].resample("ME").last().pct_change().loc[evaluation_start:]
    for name, r in results.items():
        bench = benchmark_returns if name != "60/40" else None
        summary_rows[name] = performance_summary(
            evaluation_returns[name],
            benchmark_returns=bench,
            turnover=r.turnover.loc[evaluation_start:],
            risk_free_returns=risk_free_returns,
        )
    summary = pd.DataFrame(summary_rows).T

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    nav_curves.to_parquet(PROCESSED_DIR / "nav_curves.parquet")
    strategy_weights.loc[evaluation_start:].to_parquet(PROCESSED_DIR / "portfolio_weights.parquet")
    summary.to_csv(PROCESSED_DIR / "performance_summary.csv")
    results["Regime-Aware Strategy"].turnover.loc[evaluation_start:].to_frame("turnover").to_parquet(PROCESSED_DIR / "strategy_turnover.parquet")
    metadata = {
        "data_start": str(prices.index.min().date()),
        "evaluation_start": str(pd.Timestamp(evaluation_start).date()),
        "last_market_observation": str(last_market_observation.date()),
        "last_completed_month": str(features.index.max().date()),
        "sharpe_definition": "monthly excess return over BIL, arithmetic annualization",
    }
    (PROCESSED_DIR / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")

    pd.set_option("display.width", 160)
    print(summary)
    print(f"\nSaved results to {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
