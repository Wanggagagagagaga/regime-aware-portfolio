"""Append-only recorder for prospective monthly paper-portfolio signals.

Historical backtests can always be re-run after code or data changes. This
ledger preserves what the system actually reported at each point in time.
Rows are never updated or deleted by this module.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
DEFAULT_LEDGER = ROOT / "data" / "paper" / "signal_ledger.csv"


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_snapshot(
    features: pd.DataFrame,
    weights: pd.DataFrame,
    metadata: dict,
    config_hash: str,
    recorded_at: datetime | None = None,
) -> dict[str, object]:
    """Build one deterministic signal snapshot from aligned latest artifacts."""
    signal_month = pd.Timestamp(metadata["last_completed_month"])
    if signal_month not in features.index or signal_month not in weights.index:
        raise ValueError(
            f"Signal month {signal_month.date()} is not present in both features and weights"
        )

    timestamp = recorded_at or datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)

    weight_row = weights.loc[signal_month].fillna(0.0)
    payload = {
        "signal_month": str(signal_month.date()),
        "market_data_through": metadata["last_market_observation"],
        "regime": str(features.loc[signal_month, "regime"]),
        "config_sha256": config_hash,
        "weights": {ticker: round(float(value), 12) for ticker, value in weight_row.items()},
    }
    snapshot_id = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()[:16]

    return {
        "snapshot_id": snapshot_id,
        "recorded_at_utc": timestamp.astimezone(timezone.utc).isoformat(),
        "signal_month": payload["signal_month"],
        "market_data_through": payload["market_data_through"],
        "regime": payload["regime"],
        "config_sha256": config_hash,
        **payload["weights"],
    }


def append_snapshot(ledger_path: Path, snapshot: dict[str, object]) -> bool:
    """Append a distinct snapshot; return False when it already exists.

    Multiple snapshots for one signal month are retained if configuration,
    source data, regime, or weights differ. The earliest row is the canonical
    first-seen paper signal; later rows are visible revisions, never overwrites.
    """
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    if ledger_path.exists():
        ledger = pd.read_csv(ledger_path, dtype={"snapshot_id": str})
        if str(snapshot["snapshot_id"]) in set(ledger["snapshot_id"]):
            return False
        metadata_columns = {
            "snapshot_id",
            "recorded_at_utc",
            "signal_month",
            "market_data_through",
            "regime",
            "config_sha256",
        }
        same_definition = ledger[
            ledger["signal_month"].astype(str).eq(str(snapshot["signal_month"]))
            & ledger["regime"].astype(str).eq(str(snapshot["regime"]))
            & ledger["config_sha256"].astype(str).eq(str(snapshot["config_sha256"]))
        ]
        weight_columns = [
            column for column in snapshot if column not in metadata_columns
        ]
        for _, existing in same_definition.iterrows():
            if all(
                column in ledger.columns
                and np.isclose(
                    float(existing[column]),
                    float(snapshot[column]),
                    rtol=0,
                    atol=1e-11,
                    equal_nan=True,
                )
                for column in weight_columns
            ):
                # A later daily market-data cutoff within the same still-open
                # month does not create a revision when the completed signal,
                # configuration, regime, and weights are unchanged.
                return False
        columns = list(dict.fromkeys([*ledger.columns, *snapshot.keys()]))
        ledger = ledger.reindex(columns=columns)
        new_row = pd.DataFrame([snapshot]).reindex(columns=columns)
        updated = pd.concat([ledger, new_row], ignore_index=True)
    else:
        updated = pd.DataFrame([snapshot])

    temp_path = ledger_path.with_suffix(".tmp")
    updated.to_csv(temp_path, index=False)
    temp_path.replace(ledger_path)
    return True


def canonical_signals(ledger: pd.DataFrame) -> pd.DataFrame:
    """Return the first recorded snapshot for every signal month."""
    if ledger.empty:
        return ledger.copy()
    ordered = ledger.assign(
        _recorded=pd.to_datetime(ledger["recorded_at_utc"], utc=True)
    ).sort_values(["signal_month", "_recorded"])
    return ordered.drop_duplicates("signal_month", keep="first").drop(columns="_recorded")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", type=Path, default=PROCESSED / "features_monthly.parquet")
    parser.add_argument("--weights", type=Path, default=PROCESSED / "portfolio_weights.parquet")
    parser.add_argument("--metadata", type=Path, default=PROCESSED / "run_metadata.json")
    parser.add_argument("--config", type=Path, default=ROOT / "config" / "strategy.yaml")
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    args = parser.parse_args()

    features = pd.read_parquet(args.features)
    weights = pd.read_parquet(args.weights)
    metadata = json.loads(args.metadata.read_text())
    snapshot = build_snapshot(
        features,
        weights,
        metadata,
        config_hash=_file_sha256(args.config),
    )
    added = append_snapshot(args.ledger, snapshot)
    if added:
        print(
            f"Recorded paper signal {snapshot['signal_month']} "
            f"({snapshot['snapshot_id']}) in {args.ledger}"
        )
    else:
        print(
            f"Paper signal {snapshot['signal_month']} "
            f"({snapshot['snapshot_id']}) already recorded; ledger unchanged"
        )


if __name__ == "__main__":
    main()
