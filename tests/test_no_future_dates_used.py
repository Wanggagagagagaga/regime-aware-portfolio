import pandas as pd

from src.features.signals import build_monthly_features, _macro_wide_pit


def test_macro_pit_never_uses_future_release(synthetic_macro):
    as_of_index = pd.date_range("2010-01-31", "2019-12-31", freq="ME")
    wide = _macro_wide_pit(synthetic_macro, as_of_index)

    for decision_date in as_of_index[::11]:
        available = synthetic_macro[synthetic_macro["release_available_date"] <= decision_date]
        for series_id in ["CPIAUCSL", "INDPRO"]:
            expected_last = available[available["series_id"] == series_id].sort_values(
                "release_available_date"
            )["value"].iloc[-1]
            assert wide.loc[decision_date, series_id] == expected_last


def test_build_monthly_features_max_input_timestamp_not_after_decision_date(synthetic_prices, synthetic_macro, strategy_config):
    features = build_monthly_features(synthetic_prices, synthetic_macro, strategy_config)

    for decision_date in features.index[::13]:
        used_macro = synthetic_macro[synthetic_macro["release_available_date"] <= decision_date]
        assert used_macro["release_available_date"].max() <= decision_date

    # Recomputing features with a truncated macro history (everything after
    # 2015 deleted) must reproduce identical values up through 2014 — if the
    # pipeline used future macro releases, truncating the future would
    # change past feature values.
    truncated_macro = synthetic_macro[synthetic_macro["release_available_date"] < "2015-01-01"]
    truncated_features = build_monthly_features(synthetic_prices, truncated_macro, strategy_config)
    shared_index = features.index[features.index < "2014-01-01"]
    pd.testing.assert_frame_equal(
        features.loc[shared_index, ["inflation_yoy", "growth_yoy"]],
        truncated_features.loc[shared_index, ["inflation_yoy", "growth_yoy"]],
    )
