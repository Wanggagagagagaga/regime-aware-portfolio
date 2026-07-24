from datetime import datetime, timezone

import pandas as pd

from src.pipeline.record_paper_signal import (
    append_snapshot,
    build_snapshot,
    canonical_signals,
)


def _artifacts():
    dates = pd.date_range("2025-01-31", periods=2, freq="ME")
    features = pd.DataFrame(
        {"regime": ["Slowdown", "Reflation"]},
        index=dates,
    )
    weights = pd.DataFrame(
        {"SPY": [0.2, 0.3], "IEF": [0.3, 0.2], "BIL": [0.5, 0.5]},
        index=dates,
    )
    metadata = {
        "last_completed_month": "2025-02-28",
        "last_market_observation": "2025-03-14",
    }
    return features, weights, metadata


def test_identical_snapshot_is_idempotent(tmp_path):
    features, weights, metadata = _artifacts()
    recorded_at = datetime(2025, 3, 15, tzinfo=timezone.utc)
    snapshot = build_snapshot(
        features, weights, metadata, "abc123", recorded_at=recorded_at
    )
    ledger_path = tmp_path / "signal_ledger.csv"

    assert append_snapshot(ledger_path, snapshot)
    assert not append_snapshot(ledger_path, snapshot)
    assert len(pd.read_csv(ledger_path)) == 1


def test_later_market_cutoff_does_not_duplicate_unchanged_signal(tmp_path):
    features, weights, metadata = _artifacts()
    ledger_path = tmp_path / "signal_ledger.csv"
    first = build_snapshot(
        features,
        weights,
        metadata,
        "abc123",
        recorded_at=datetime(2025, 3, 15, tzinfo=timezone.utc),
    )
    later_metadata = {**metadata, "last_market_observation": "2025-03-20"}
    same_signal_later_run = build_snapshot(
        features,
        weights,
        later_metadata,
        "abc123",
        recorded_at=datetime(2025, 3, 20, tzinfo=timezone.utc),
    )

    assert first["snapshot_id"] != same_signal_later_run["snapshot_id"]
    assert append_snapshot(ledger_path, first)
    assert not append_snapshot(ledger_path, same_signal_later_run)
    assert len(pd.read_csv(ledger_path)) == 1


def test_revised_snapshot_is_appended_without_overwriting_first(tmp_path):
    features, weights, metadata = _artifacts()
    ledger_path = tmp_path / "signal_ledger.csv"
    first = build_snapshot(
        features,
        weights,
        metadata,
        "config-v1",
        recorded_at=datetime(2025, 3, 15, tzinfo=timezone.utc),
    )
    revised_weights = weights.copy()
    revised_weights.loc[pd.Timestamp("2025-02-28"), "SPY"] = 0.4
    revised = build_snapshot(
        features,
        revised_weights,
        metadata,
        "config-v2",
        recorded_at=datetime(2025, 3, 16, tzinfo=timezone.utc),
    )

    assert append_snapshot(ledger_path, first)
    assert append_snapshot(ledger_path, revised)
    ledger = pd.read_csv(ledger_path)
    assert len(ledger) == 2
    canonical = canonical_signals(ledger)
    assert len(canonical) == 1
    assert canonical.iloc[0]["snapshot_id"] == first["snapshot_id"]
    assert canonical.iloc[0]["SPY"] == first["SPY"]


def test_snapshot_weights_are_aligned_to_completed_signal_month():
    features, weights, metadata = _artifacts()
    snapshot = build_snapshot(
        features,
        weights,
        metadata,
        "abc123",
        recorded_at=datetime(2025, 3, 15, tzinfo=timezone.utc),
    )

    assert snapshot["signal_month"] == "2025-02-28"
    assert snapshot["regime"] == "Reflation"
    assert snapshot["SPY"] == 0.3
    assert snapshot["BIL"] == 0.5
