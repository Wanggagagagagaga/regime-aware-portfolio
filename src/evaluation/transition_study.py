"""Event-study utilities for returns following macro-regime transitions."""
from __future__ import annotations

import numpy as np
import pandas as pd


def transition_dates(regime: pd.Series) -> pd.DatetimeIndex:
    """Return dates where a valid regime differs from the prior valid month.

    The first valid observation is not a transition because there is no
    preceding state against which to compare it.
    """
    previous = regime.shift(1)
    changed = regime.fillna("__missing__").ne(previous.fillna("__missing__"))
    mask = regime.notna() & previous.notna() & changed
    return pd.DatetimeIndex(regime.index[mask])


def _forward_compound(
    returns: pd.Series,
    event_date: pd.Timestamp,
    horizon_months: int,
) -> float:
    """Compound strictly post-event returns for the requested horizon."""
    window = returns.loc[returns.index > event_date].head(horizon_months)
    if len(window) != horizon_months or window.isna().any():
        return np.nan
    return float((1 + window).prod() - 1)


def transition_event_study(
    regime: pd.Series,
    baseline_returns: pd.Series,
    momentum_returns: pd.Series,
    horizons: tuple[int, ...] = (1, 3, 6),
    n_boot: int = 5_000,
    confidence: float = 0.90,
    seed: int = 42,
) -> pd.DataFrame:
    """Compare A3 (+ momentum) with A2 after regime changes.

    A transition is observed at decision month-end *t*. Because strategy
    decisions are executed with a one-period lag, the event window starts
    strictly after *t*. Confidence intervals resample transition events,
    rather than individual months, preserving each event window as a unit.
    """
    if n_boot <= 0:
        raise ValueError("n_boot must be positive")
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")

    common = baseline_returns.index.intersection(momentum_returns.index)
    baseline = baseline_returns.reindex(common)
    momentum = momentum_returns.reindex(common)
    events = transition_dates(regime)
    rng = np.random.default_rng(seed)
    alpha = (1 - confidence) / 2
    rows: list[dict[str, float | int]] = []

    for horizon in horizons:
        if horizon <= 0:
            raise ValueError("horizons must contain positive integers")
        event_rows = []
        for event_date in events:
            baseline_return = _forward_compound(baseline, event_date, horizon)
            momentum_return = _forward_compound(momentum, event_date, horizon)
            if np.isnan(baseline_return) or np.isnan(momentum_return):
                continue
            event_rows.append((baseline_return, momentum_return))

        values = np.asarray(event_rows, dtype=float)
        if len(values) == 0:
            rows.append(
                {
                    "horizon_months": horizon,
                    "n_events": 0,
                    "A2_mean_cumulative_return": np.nan,
                    "A3_mean_cumulative_return": np.nan,
                    "momentum_mean_difference": np.nan,
                    "momentum_win_rate": np.nan,
                    "ci_low": np.nan,
                    "ci_high": np.nan,
                }
            )
            continue

        differences = values[:, 1] - values[:, 0]
        draw_indices = rng.integers(0, len(differences), size=(n_boot, len(differences)))
        bootstrap_means = differences[draw_indices].mean(axis=1)
        rows.append(
            {
                "horizon_months": horizon,
                "n_events": len(values),
                "A2_mean_cumulative_return": values[:, 0].mean(),
                "A3_mean_cumulative_return": values[:, 1].mean(),
                "momentum_mean_difference": differences.mean(),
                "momentum_win_rate": (differences > 0).mean(),
                "ci_low": np.quantile(bootstrap_means, alpha),
                "ci_high": np.quantile(bootstrap_means, 1 - alpha),
            }
        )

    return pd.DataFrame(rows).set_index("horizon_months")
