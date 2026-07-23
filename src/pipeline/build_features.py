"""Reads data/raw/{prices_daily,macro_raw}.parquet, writes
data/processed/features_monthly.parquet with regime labels attached.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import yaml

from src.features.regime import classify_regime
from src.features.signals import build_monthly_features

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

    prices = pd.read_parquet(RAW_DIR / "prices_daily.parquet")
    macro = pd.read_parquet(RAW_DIR / "macro_raw.parquet")

    backtest_start = assets_config.get("backtest_start")
    if backtest_start:
        prices = prices[prices.index >= backtest_start]

    features = build_monthly_features(prices, macro, strategy_config)
    features["regime"] = classify_regime(features, strategy_config)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_path = PROCESSED_DIR / "features_monthly.parquet"
    features.to_parquet(out_path)

    print(features["regime"].value_counts(dropna=False))
    print(f"Saved {len(features)} rows to {out_path}")


if __name__ == "__main__":
    main()
