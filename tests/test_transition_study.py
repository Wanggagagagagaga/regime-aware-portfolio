import pandas as pd
import pytest

from src.evaluation.transition_study import transition_dates, transition_event_study


def test_transition_dates_excludes_first_state_and_missing_boundaries():
    dates = pd.date_range("2020-01-31", periods=6, freq="ME")
    regime = pd.Series(
        ["Slowdown", "Slowdown", "Reflation", pd.NA, "Goldilocks", "Stagflation"],
        index=dates,
        dtype="object",
    )

    assert transition_dates(regime).tolist() == [dates[2], dates[5]]


def test_event_window_starts_strictly_after_transition_month():
    dates = pd.date_range("2020-01-31", periods=5, freq="ME")
    regime = pd.Series(
        ["Slowdown", "Reflation", "Reflation", "Reflation", "Reflation"],
        index=dates,
    )
    baseline = pd.Series([0.00, -0.90, 0.01, 0.02, 0.03], index=dates)
    momentum = pd.Series([0.00, 0.90, 0.03, 0.01, 0.04], index=dates)

    study = transition_event_study(
        regime,
        baseline,
        momentum,
        horizons=(1,),
        n_boot=100,
        seed=7,
    )

    assert study.loc[1, "n_events"] == 1
    assert study.loc[1, "A2_mean_cumulative_return"] == pytest.approx(0.01)
    assert study.loc[1, "A3_mean_cumulative_return"] == pytest.approx(0.03)
    assert study.loc[1, "momentum_mean_difference"] == pytest.approx(0.02)


def test_transition_bootstrap_is_deterministic():
    dates = pd.date_range("2020-01-31", periods=8, freq="ME")
    regime = pd.Series(
        ["Slowdown", "Reflation", "Reflation", "Goldilocks",
         "Goldilocks", "Stagflation", "Stagflation", "Slowdown"],
        index=dates,
    )
    baseline = pd.Series([0.00, 0.01, -0.02, 0.00, 0.01, -0.03, 0.02, 0.01], index=dates)
    momentum = pd.Series([0.00, 0.01, 0.00, 0.00, 0.02, -0.01, 0.03, 0.02], index=dates)

    first = transition_event_study(
        regime, baseline, momentum, horizons=(1, 2), n_boot=250, seed=11
    )
    second = transition_event_study(
        regime, baseline, momentum, horizons=(1, 2), n_boot=250, seed=11
    )

    pd.testing.assert_frame_equal(first, second)

