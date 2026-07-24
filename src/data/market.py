"""Adapter for downloading adjusted daily ETF prices.

Uses yfinance as a convenience data source for development. If a paid data
vendor is adopted later, only this module needs to change — the rest of the
pipeline consumes the parquet output, not this adapter directly.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml
import yfinance as yf

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"


def download_market_data(tickers: list[str], start: str, end: str | None = None) -> pd.DataFrame:
    """Download adjusted-close daily prices for `tickers` between start/end.

    Returns a DataFrame indexed by trading_date with one column per ticker.
    `auto_adjust=True` folds in dividends and splits (total-return proxy).
    """
    raw = yf.download(
        tickers,
        start=start,
        end=end,
        auto_adjust=True,
        progress=False,
        group_by="column",
    )
    if isinstance(raw.columns, pd.MultiIndex):
        prices = raw["Close"]
    else:
        prices = raw[["Close"]].rename(columns={"Close": tickers[0]})
    prices.index.name = "trading_date"
    return prices.sort_index()


def check_data_quality(prices: pd.DataFrame) -> pd.DataFrame:
    """Per-ticker missing rate, first/last available date, duplicate index count."""
    report = pd.DataFrame({
        "first_date": prices.apply(lambda s: s.first_valid_index()),
        "last_date": prices.apply(lambda s: s.last_valid_index()),
        "missing_rate": prices.isna().mean(),
        "n_obs": prices.notna().sum(),
    })
    report["duplicate_index_dates"] = prices.index.duplicated().sum()
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/assets.yaml")
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    args = parser.parse_args()

    with open(args.config) as f:
        cfg = yaml.safe_load(f)
    tickers = sorted(cfg["tickers"].keys())
    start = args.start or cfg.get("data_start", "2003-01-01")

    prices = download_market_data(tickers, start, args.end)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RAW_DIR / "prices_daily.parquet"
    prices.to_parquet(out_path)

    report = check_data_quality(prices)
    report_path = RAW_DIR / "prices_daily_quality_report.csv"
    report.to_csv(report_path)

    manifest_path = RAW_DIR / "prices_daily_manifest.txt"
    manifest_path.write_text(
        f"downloaded_at_utc={datetime.now(timezone.utc).isoformat()}\n"
        f"source=yfinance (unofficial convenience source)\n"
        f"tickers={','.join(tickers)}\n"
        f"start={start} end={args.end}\n"
    )

    print(report)
    print(f"Saved {len(prices)} rows to {out_path}")


if __name__ == "__main__":
    main()
