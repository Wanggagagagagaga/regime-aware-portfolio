"""Export a compact, browser-ready snapshot from the latest research artifacts."""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src.pipeline.record_paper_signal import canonical_signals

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
ROBUSTNESS = PROCESSED / "robustness"


def _frame_records(path: Path, index_name: str = "name") -> list[dict]:
    frame = pd.read_csv(path, index_col=0).reset_index()
    frame = frame.rename(columns={frame.columns[0]: index_name})
    return _clean(frame.to_dict(orient="records"))


def _clean(value):
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_clean(v) for v in value]
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def _git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


def build_snapshot() -> dict:
    metadata = json.loads((PROCESSED / "run_metadata.json").read_text())
    nav = pd.read_parquet(PROCESSED / "nav_curves.parquet").reset_index()
    nav = nav.rename(columns={nav.columns[0]: "date"})
    nav["date"] = pd.to_datetime(nav["date"]).dt.strftime("%Y-%m-%d")

    weights = pd.read_parquet(PROCESSED / "portfolio_weights.parquet")
    latest_weights = weights.iloc[-1]
    features = pd.read_parquet(PROCESSED / "features_monthly.parquet")
    regimes = (
        features.loc[metadata["evaluation_start"] :, "regime"]
        .dropna()
        .value_counts()
        .to_dict()
    )
    paper_path = ROOT / "data" / "paper" / "signal_ledger.csv"
    paper = canonical_signals(
        pd.read_csv(paper_path) if paper_path.exists() else pd.DataFrame()
    )

    snapshot = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_commit": _git_sha(),
        "metadata": metadata,
        "performance": _frame_records(
            PROCESSED / "performance_summary.csv", "portfolio"
        ),
        "nav": _clean(nav.to_dict(orient="records")),
        "latest_allocation": [
            {"asset": str(asset), "weight": float(weight)}
            for asset, weight in latest_weights.items()
            if float(weight) > 1e-8
        ],
        "regime_counts": [
            {"regime": str(regime), "months": int(months)}
            for regime, months in regimes.items()
        ],
        "robustness": {
            "cost_sensitivity": _frame_records(
                ROBUSTNESS / "cost_sensitivity.csv", "cost_bps"
            ),
            "ablation": _frame_records(
                ROBUSTNESS / "ablation_ladder.csv", "stage"
            ),
            "walk_forward": _frame_records(
                ROBUSTNESS / "walk_forward_windows.csv", "window"
            ),
            "bootstrap": _frame_records(
                ROBUSTNESS / "bootstrap_confidence_intervals.csv", "metric"
            ),
            "transitions": pd.read_csv(
                ROBUSTNESS / "transition_event_study.csv"
            ).pipe(lambda frame: _clean(frame.to_dict(orient="records"))),
        },
        "paper_portfolio": {
            "canonical_signal_count": int(len(paper)),
            "latest": _clean(paper.iloc[-1].to_dict()) if len(paper) else None,
        },
    }
    return _clean(snapshot)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "website" / "public" / "research-data.json",
    )
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(build_snapshot(), indent=2, ensure_ascii=False, allow_nan=False)
        + "\n"
    )
    print(f"Exported website snapshot to {args.output}")


if __name__ == "__main__":
    main()
