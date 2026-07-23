"""Rule-based four-quadrant regime classification.

Deliberately not an HMM for the MVP: a transparent growth/inflation trend
threshold is easier to audit and to explain in an interview than a latent
state model, per the project handbook's guidance to make the MVP
explainable before adding statistical sophistication.
"""
from __future__ import annotations

import pandas as pd

REGIME_LABELS = ("Goldilocks", "Reflation", "Stagflation", "Slowdown")


def classify_regime(features: pd.DataFrame, config: dict) -> pd.Series:
    """Growth up / inflation down -> Goldilocks; growth up / inflation up ->
    Reflation; growth down / inflation up -> Stagflation; growth down /
    inflation down -> Slowdown. Threshold is fixed at 0 (see handbook 5.2) —
    it is not tuned on the backtest sample.
    """
    growth_up = features["growth_trend"] > 0
    inflation_up = features["inflation_trend"] > 0

    regime = pd.Series(index=features.index, dtype=object, name="regime")
    regime[growth_up & ~inflation_up] = "Goldilocks"
    regime[growth_up & inflation_up] = "Reflation"
    regime[~growth_up & inflation_up] = "Stagflation"
    regime[~growth_up & ~inflation_up] = "Slowdown"

    valid = features["growth_trend"].notna() & features["inflation_trend"].notna()
    regime[~valid] = pd.NA
    return regime
