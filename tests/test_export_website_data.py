import json

from src.reporting.export_website_data import build_snapshot


def test_website_snapshot_is_serializable_and_versioned():
    snapshot = build_snapshot()
    encoded = json.dumps(snapshot, allow_nan=False)
    assert encoded
    assert snapshot["schema_version"] == 1
    assert snapshot["metadata"]["evaluation_start"] == "2008-01-01"
    assert snapshot["performance"]
    assert snapshot["nav"]
    assert snapshot["robustness"]["bootstrap"]
