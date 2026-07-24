"""Adapter for downloading macro series from FRED.

Two modes:
  - vintage=False (MVP default): pulls the *current, revised* series via the
    public fredgraph.csv endpoint (no API key needed) and approximates
    release-availability by shifting monthly observations forward by
    `macro_release_lag_months`. This is a documented simplification, not a
    true point-in-time reconstruction — CPI/INDPRO/UNRATE prints get revised
    after their first release, so using today's revised numbers as if they
    were known historically is a look-ahead risk. See docs/research_plan.md
    and the "macro revision leak" row in the implementation handbook.
  - vintage=True (stretch): pulls ALFRED real-time vintages via the FRED API
    (requires FRED_API_KEY env var) so release_available_date reflects the
    actual first-published value instead of an approximation.
"""
from __future__ import annotations

import argparse
import io
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
import yaml

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"
FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
FRED_API_URL = "https://api.stlouisfed.org/fred/series/observations"

DAILY_SERIES = {"DGS10", "DGS2", "VIXCLS"}


def _download_series_current(series_id: str, start: str, end: str | None) -> pd.DataFrame:
    resp = requests.get(FRED_CSV_URL, params={"id": series_id}, timeout=30)
    resp.raise_for_status()
    df = pd.read_csv(io.StringIO(resp.text))
    df.columns = ["observation_date", "value"]
    df["observation_date"] = pd.to_datetime(df["observation_date"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df[df["observation_date"] >= pd.Timestamp(start)]
    if end:
        df = df[df["observation_date"] <= pd.Timestamp(end)]
    df["series_id"] = series_id
    df["vintage_date"] = pd.NaT
    return df.dropna(subset=["value"])


def _download_series_vintage(series_id: str, start: str, end: str | None, api_key: str) -> pd.DataFrame:
    params = {
        "series_id": series_id,
        "api_key": api_key,
        "file_type": "json",
        "observation_start": start,
        "realtime_start": start,
        "realtime_end": end or datetime.now().strftime("%Y-%m-%d"),
        "output_type": 4,
    }
    resp = requests.get(FRED_API_URL, params=params, timeout=30)
    resp.raise_for_status()
    obs = resp.json()["observations"]
    df = pd.DataFrame(obs)
    df["observation_date"] = pd.to_datetime(df["date"])
    df["vintage_date"] = pd.to_datetime(df["realtime_start"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df["series_id"] = series_id
    return df[["observation_date", "value", "series_id", "vintage_date"]].dropna(subset=["value"])


def download_macro_data(
    series_ids: list[str],
    start: str,
    end: str | None = None,
    vintage: bool = False,
    release_lag_months: int = 1,
) -> pd.DataFrame:
    """Return long-form macro data: observation_date, release_available_date,
    series_id, value, vintage_date.

    release_available_date is the earliest date this observation is treated
    as usable by the feature pipeline — for daily series it's the
    observation date itself; for monthly series (MVP, non-vintage mode) it's
    the observation month shifted forward by `release_lag_months`.
    """
    api_key = os.environ.get("FRED_API_KEY")
    frames = []
    for sid in series_ids:
        if vintage:
            if not api_key:
                raise RuntimeError(
                    f"vintage=True requires FRED_API_KEY env var to fetch ALFRED "
                    f"real-time data for {sid}."
                )
            df = _download_series_vintage(sid, start, end, api_key)
            df["release_available_date"] = df["vintage_date"]
        else:
            df = _download_series_current(sid, start, end)
            if sid in DAILY_SERIES:
                df["release_available_date"] = df["observation_date"]
            else:
                df["release_available_date"] = df["observation_date"] + pd.DateOffset(months=release_lag_months)
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    return out[["observation_date", "release_available_date", "series_id", "value", "vintage_date"]]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/assets.yaml")
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    parser.add_argument("--vintage", action="store_true")
    args = parser.parse_args()

    with open(args.config) as f:
        cfg = yaml.safe_load(f)
    series_ids = list(cfg["macro_series"].keys())
    start = args.start or cfg.get("data_start", "2003-01-01")

    df = download_macro_data(series_ids, start, args.end, vintage=args.vintage)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RAW_DIR / "macro_raw.parquet"
    df.to_parquet(out_path)

    manifest_path = RAW_DIR / "macro_raw_manifest.txt"
    manifest_path.write_text(
        f"downloaded_at_utc={datetime.now(timezone.utc).isoformat()}\n"
        f"source={'FRED ALFRED vintage API' if args.vintage else 'FRED fredgraph.csv (current revised values, NOT vintage)'}\n"
        f"series={','.join(series_ids)}\n"
        f"start={start} end={args.end}\n"
    )

    print(df.groupby("series_id")["observation_date"].agg(["min", "max", "count"]))
    print(f"Saved {len(df)} rows to {out_path}")


if __name__ == "__main__":
    main()
