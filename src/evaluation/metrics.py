"""Performance metrics and block-bootstrap confidence intervals.

Point estimates alone are not trusted here — monthly sample sizes are small,
so headline numbers should always be read alongside a bootstrap interval
(section 6.4 of the handbook).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

PERIODS_PER_YEAR = 12


def cagr(monthly_returns: pd.Series) -> float:
    r = monthly_returns.dropna()
    if r.empty:
        return np.nan
    wealth = (1 + r).prod()
    years = len(r) / PERIODS_PER_YEAR
    if years <= 0:
        return np.nan
    return wealth ** (1 / years) - 1


def annualized_vol(monthly_returns: pd.Series) -> float:
    return monthly_returns.dropna().std() * np.sqrt(PERIODS_PER_YEAR)


def sharpe_ratio(
    monthly_returns: pd.Series,
    rf_annual: float = 0.0,
    risk_free_returns: pd.Series | None = None,
) -> float:
    """Annualized arithmetic Sharpe ratio from monthly excess returns.

    If a monthly risk-free series is supplied (BIL in this project), align it
    by date and subtract it observation by observation. Otherwise convert the
    fixed annual rate to an effective monthly rate.
    """
    if risk_free_returns is not None:
        aligned = pd.concat(
            [monthly_returns.rename("portfolio"), risk_free_returns.rename("rf")],
            axis=1,
        ).dropna()
        excess = aligned["portfolio"] - aligned["rf"]
    else:
        r = monthly_returns.dropna()
        rf_monthly = (1 + rf_annual) ** (1 / PERIODS_PER_YEAR) - 1
        excess = r - rf_monthly
    if excess.empty:
        return np.nan
    vol = excess.std()
    return np.nan if vol == 0 else excess.mean() / vol * np.sqrt(PERIODS_PER_YEAR)


def sortino_ratio(monthly_returns: pd.Series, target_annual: float = 0.0) -> float:
    r = monthly_returns.dropna()
    if r.empty:
        return np.nan
    target_monthly = target_annual / PERIODS_PER_YEAR
    downside = r[r < target_monthly] - target_monthly
    downside_dev = np.sqrt((downside ** 2).mean()) * np.sqrt(PERIODS_PER_YEAR) if len(downside) else 0.0
    excess_annual = cagr(r) - target_annual
    return np.nan if downside_dev == 0 else excess_annual / downside_dev


def max_drawdown(monthly_returns: pd.Series) -> float:
    r = monthly_returns.dropna()
    if r.empty:
        return np.nan
    wealth = (1 + r).cumprod()
    running_max = wealth.cummax()
    drawdown = wealth / running_max - 1
    return drawdown.min()


def calmar_ratio(monthly_returns: pd.Series) -> float:
    mdd = max_drawdown(monthly_returns)
    return np.nan if not mdd else cagr(monthly_returns) / abs(mdd)


def hit_rate(monthly_returns: pd.Series) -> float:
    r = monthly_returns.dropna()
    return np.nan if r.empty else (r > 0).mean()


def turnover_summary(turnover: pd.Series) -> dict:
    t = turnover.dropna()
    return {"avg_monthly_turnover": t.mean(), "total_turnover": t.sum()}


def performance_summary(
    returns: pd.Series,
    weights: pd.DataFrame | None = None,
    benchmark_returns: pd.Series | None = None,
    turnover: pd.Series | None = None,
    rf_annual: float = 0.0,
    risk_free_returns: pd.Series | None = None,
) -> dict:
    summary = {
        "CAGR": cagr(returns),
        "Annualized Vol": annualized_vol(returns),
        "Sharpe": sharpe_ratio(returns, rf_annual, risk_free_returns),
        "Sortino": sortino_ratio(returns),
        "Max Drawdown": max_drawdown(returns),
        "Calmar": calmar_ratio(returns),
        "Hit Rate": hit_rate(returns),
    }
    if turnover is not None:
        summary.update(turnover_summary(turnover))
    if benchmark_returns is not None:
        aligned = pd.concat([returns, benchmark_returns], axis=1).dropna()
        if not aligned.empty:
            summary["Excess CAGR vs Benchmark"] = cagr(aligned.iloc[:, 0]) - cagr(aligned.iloc[:, 1])
            summary["Max Drawdown vs Benchmark"] = max_drawdown(aligned.iloc[:, 0]) - max_drawdown(aligned.iloc[:, 1])
    return summary


def block_bootstrap_ci(
    returns: pd.Series,
    stat_fn=cagr,
    block_size: int = 6,
    n_boot: int = 1000,
    ci: float = 0.90,
    random_seed: int = 42,
) -> dict:
    """Moving block bootstrap confidence interval for a statistic computed
    on a monthly return series. Blocks preserve short-run autocorrelation
    that an i.i.d. resample would destroy.
    """
    r = returns.dropna().values
    n = len(r)
    if n < block_size:
        return {"point_estimate": stat_fn(returns), "ci_low": np.nan, "ci_high": np.nan}

    rng = np.random.default_rng(random_seed)
    n_blocks = int(np.ceil(n / block_size))
    stats = np.empty(n_boot)
    for b in range(n_boot):
        starts = rng.integers(0, n - block_size + 1, size=n_blocks)
        sample = np.concatenate([r[s:s + block_size] for s in starts])[:n]
        stats[b] = stat_fn(pd.Series(sample))

    alpha = (1 - ci) / 2
    return {
        "point_estimate": stat_fn(returns),
        "ci_low": np.nanquantile(stats, alpha),
        "ci_high": np.nanquantile(stats, 1 - alpha),
    }


def paired_diff_bootstrap_ci(
    strategy_returns: pd.Series,
    benchmark_returns: pd.Series,
    stat_fn=cagr,
    block_size: int = 6,
    n_boot: int = 1000,
    ci: float = 0.90,
    random_seed: int = 42,
) -> dict:
    """Bootstrap CI for the *difference* in a statistic between strategy and
    benchmark, resampling paired monthly observations so common-period
    effects (e.g. a shared crisis month) don't cancel out asymmetrically.
    """
    aligned = pd.concat([strategy_returns, benchmark_returns], axis=1).dropna()
    aligned.columns = ["strategy", "benchmark"]
    n = len(aligned)
    if n < block_size:
        return {"point_estimate": np.nan, "ci_low": np.nan, "ci_high": np.nan}

    rng = np.random.default_rng(random_seed)
    n_blocks = int(np.ceil(n / block_size))
    diffs = np.empty(n_boot)
    for b in range(n_boot):
        starts = rng.integers(0, n - block_size + 1, size=n_blocks)
        idx = np.concatenate([np.arange(s, s + block_size) for s in starts])[:n]
        sample = aligned.iloc[idx]
        diffs[b] = stat_fn(sample["strategy"]) - stat_fn(sample["benchmark"])

    alpha = (1 - ci) / 2
    point = stat_fn(aligned["strategy"]) - stat_fn(aligned["benchmark"])
    return {
        "point_estimate": point,
        "ci_low": np.nanquantile(diffs, alpha),
        "ci_high": np.nanquantile(diffs, 1 - alpha),
    }
