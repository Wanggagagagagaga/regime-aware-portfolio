import pandas as pd
import pytest

from src.reporting.charts import regime_asset_forward_return_table


def test_regime_heatmap_uses_next_month_asset_returns():
    dates = pd.date_range("2020-01-31", periods=4, freq="ME")
    returns = pd.DataFrame(
        {
            "SPY": [0.01, 0.10, -0.20, 0.30],
            "IEF": [0.02, -0.05, 0.04, 0.01],
        },
        index=dates,
    )
    regime = pd.Series(
        ["Goldilocks", "Goldilocks", "Slowdown", "Slowdown"],
        index=dates,
    )

    table = regime_asset_forward_return_table(returns, regime)

    # Goldilocks at t should map to returns at t+1: 0.10 and -0.20 for SPY.
    assert table.loc["Goldilocks", "SPY"] == pytest.approx(-0.05)
    assert table.loc["Goldilocks", "IEF"] == pytest.approx(-0.005)
