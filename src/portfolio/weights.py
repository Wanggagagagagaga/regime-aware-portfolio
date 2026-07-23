"""Signal combination, weight construction, and volatility targeting.

MVP constraints: no leverage, no shorting, single-asset cap, remaining
weight parks in the cash ticker (BIL).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.features.signals import cross_sectional_zscore, expanding_zscore


def conditional_regime_returns(returns: pd.DataFrame, regime: pd.Series) -> pd.DataFrame:
    """For each asset and month t, the expanding mean of returns realized in
    all *prior* months sharing t's regime. Strictly excludes month t and any
    later month — only regime occurrences observed before t are used, so
    this cannot leak into decisions made at t."""
    raw = pd.DataFrame(index=returns.index, columns=returns.columns, dtype=float)
    for t in returns.index:
        current_regime = regime.get(t)
        if pd.isna(current_regime):
            continue
        past_dates = regime.index[(regime.index < t) & (regime == current_regime)]
        if len(past_dates) == 0:
            continue
        raw.loc[t] = returns.loc[past_dates].mean()
    return raw


def normalize_and_cap(raw_weight: pd.Series, max_weight: float, max_iter: int = 20) -> pd.Series:
    """Normalize non-negative raw weights to sum to 1, then iteratively cap
    any weight above `max_weight` and redistribute the excess proportionally
    among uncapped assets (water-filling), until no weight exceeds the cap
    or every asset is capped."""
    w = raw_weight.clip(lower=0).astype(float)
    total = w.sum()
    if total <= 0:
        return w * 0.0
    w = w / total

    capped = pd.Series(False, index=w.index)
    for _ in range(max_iter):
        over = (w > max_weight) & ~capped
        if not over.any():
            break
        excess = (w[over] - max_weight).sum()
        w[over] = max_weight
        capped[over] = True
        free = ~capped
        free_total = w[free].sum()
        if free_total <= 0:
            break
        w[free] = w[free] + excess * (w[free] / free_total)
    return w.clip(upper=max_weight)


def smooth_weights(weights: pd.DataFrame, alpha: float) -> pd.DataFrame:
    """Exponentially smooth target weights across time to control turnover:
    smoothed_t = alpha * raw_t + (1-alpha) * smoothed_{t-1}. alpha=1.0 is a
    no-op. This is a standard turnover-control technique applied after the
    score/signal is computed — it does not change what the model believes,
    only how fast it acts on belief changes, so it does not introduce
    look-ahead (each row only ever uses raw_t and the already-realized
    smoothed_{t-1}).
    """
    if alpha >= 1.0:
        return weights
    smoothed = weights.copy()
    for i in range(1, len(smoothed)):
        smoothed.iloc[i] = alpha * weights.iloc[i] + (1 - alpha) * smoothed.iloc[i - 1]
    return smoothed


def apply_vol_target(
    risky_weights: pd.Series,
    cov_matrix: pd.DataFrame,
    vix_z: float,
    config: dict,
) -> pd.Series:
    """Scale risky weights toward a target annualized portfolio volatility,
    with an additional cap on the scale factor when VIX z-score is elevated.
    """
    target_vol = config["target_volatility"]
    stress_z = config["vix_stress_zscore"]
    stress_cap = config["vix_stress_scale_cap"]

    w = risky_weights.reindex(cov_matrix.index).fillna(0.0)
    port_var = float(w.values @ cov_matrix.values @ w.values)
    port_vol = np.sqrt(max(port_var, 0.0)) * np.sqrt(252)

    scale = 1.0 if port_vol <= 0 else min(1.0, target_vol / port_vol)
    if pd.notna(vix_z) and vix_z > stress_z:
        scale = min(scale, stress_cap)

    return risky_weights * scale


def generate_target_weights(
    features: pd.DataFrame,
    returns: pd.DataFrame,
    regime: pd.Series,
    config: dict,
    cash_ticker: str = "BIL",
    cov_window_days: int = 126,
    daily_returns: pd.DataFrame | None = None,
    use_conditional_score: bool = True,
    use_momentum_filter: bool = True,
) -> pd.DataFrame:
    """Combine conditional-regime returns and momentum into asset scores,
    convert to inverse-vol-scaled weights capped at max_asset_weight, scale
    to a target volatility (with VIX stress de-risking), and park any
    unallocated weight in the cash ticker. Returns a DataFrame of monthly
    target weights, one row per decision_month_end, one column per ticker
    including the cash ticker.

    `use_conditional_score` / `use_momentum_filter` / passing `daily_returns`
    (which turns vol targeting on) exist to reproduce the A1-A4 ablation
    ladder from handbook section 5.6 without duplicating this function:
    A1 (inverse-vol only) = both False, no daily_returns; A2 (+ conditional)
    = use_conditional_score only; A3 (+ momentum) = both True; A4 (+ VIX
    scaling) = both True plus daily_returns.
    """
    tickers = [c for c in returns.columns if c != cash_ticker]
    max_weight = config["max_asset_weight"]
    cw = config["conditional_score_weight"]
    mw = config["momentum_score_weight"]

    momentum_cols = [f"momentum_12_1_{t}" for t in tickers]
    momentum = features[momentum_cols].rename(columns=lambda c: c.replace("momentum_12_1_", ""))

    vol_cols = [f"vol_63d_{t}" for t in tickers]
    vol = features[vol_cols].rename(columns=lambda c: c.replace("vol_63d_", ""))

    if use_conditional_score and use_momentum_filter:
        conditional_raw = conditional_regime_returns(returns[tickers], regime)
        conditional_score = expanding_zscore(conditional_raw, min_periods=12)
        momentum_score = cross_sectional_zscore(momentum)
        combined_score = cw * conditional_score + mw * momentum_score
    elif use_conditional_score:
        conditional_raw = conditional_regime_returns(returns[tickers], regime)
        combined_score = expanding_zscore(conditional_raw, min_periods=12)
    elif use_momentum_filter:
        combined_score = cross_sectional_zscore(momentum)
    else:
        combined_score = pd.DataFrame(1.0, index=momentum.index, columns=momentum.columns)

    eligibility_mode = config.get("eligibility_mode", "absolute")
    if not use_momentum_filter:
        eligible = pd.DataFrame(1.0, index=momentum.index, columns=momentum.columns)
    elif eligibility_mode == "top_n":
        top_n = config.get("top_n_assets", len(momentum.columns))
        ranks = momentum.rank(axis=1, ascending=False, method="first")
        eligible = (ranks <= top_n).astype(float)
    else:
        eligible = (momentum > 0).astype(float)
    vol_power = config.get("raw_weight_vol_power", 1.0)
    raw_weight = combined_score.clip(lower=0) * eligible / (vol ** vol_power)

    weights = pd.DataFrame(0.0, index=features.index, columns=list(returns.columns))
    weights[cash_ticker] = 1.0

    for t in features.index:
        row = raw_weight.loc[t].dropna()
        if row.empty or row.sum() <= 0:
            continue
        risky = normalize_and_cap(row, max_weight)

        if daily_returns is not None:
            window = daily_returns.loc[:t, risky.index].tail(cov_window_days)
            if len(window) >= max(20, cov_window_days // 4):
                cov = window.cov()
                risky = apply_vol_target(risky, cov, features.loc[t, "vix_z"], config)

        weights.loc[t, risky.index] = risky.values
        weights.loc[t, cash_ticker] = max(0.0, 1.0 - risky.sum())

    smoothing_alpha = config.get("weight_smoothing_alpha", 1.0)
    if smoothing_alpha < 1.0:
        weights = smooth_weights(weights, smoothing_alpha)

    return weights
