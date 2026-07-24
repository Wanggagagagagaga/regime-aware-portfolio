import numpy as np
import pandas as pd
import pytest

from src.evaluation.metrics import (
    cagr,
    annualized_vol,
    max_drawdown,
    calmar_ratio,
    hit_rate,
    sharpe_ratio,
)


def test_cagr_on_hand_constructed_series():
    # +10% every month for 12 months -> wealth = 1.1^12
    returns = pd.Series([0.10] * 12)
    expected = 1.10 ** 12 - 1
    assert cagr(returns) == pytest.approx(expected, rel=1e-9)


def test_annualized_vol_constant_series_is_zero():
    returns = pd.Series([0.01] * 24)
    assert annualized_vol(returns) == pytest.approx(0.0, abs=1e-12)


def test_annualized_vol_known_std():
    returns = pd.Series([0.01, -0.01] * 6)
    expected = returns.std() * np.sqrt(12)
    assert annualized_vol(returns) == pytest.approx(expected)


def test_max_drawdown_known_path():
    # wealth path: 1 -> 1.2 -> 0.9 -> 1.1  => trough vs peak(1.2) = 0.9/1.2-1 = -0.25
    returns = pd.Series([0.20, -0.25, 0.2222222222222222])
    assert max_drawdown(returns) == pytest.approx(-0.25, rel=1e-6)


def test_max_drawdown_monotonic_up_is_zero():
    returns = pd.Series([0.01, 0.02, 0.015, 0.03])
    assert max_drawdown(returns) == pytest.approx(0.0, abs=1e-12)


def test_calmar_ratio_matches_cagr_over_abs_mdd():
    returns = pd.Series([0.05, -0.10, 0.08, 0.03, -0.02])
    expected = cagr(returns) / abs(max_drawdown(returns))
    assert calmar_ratio(returns) == pytest.approx(expected)


def test_hit_rate_known_series():
    returns = pd.Series([0.01, -0.01, 0.02, -0.03, 0.0])
    # positive months: 2 of 5
    assert hit_rate(returns) == pytest.approx(2 / 5)


def test_sharpe_uses_monthly_excess_returns():
    returns = pd.Series([0.02, 0.00, 0.03, -0.01])
    risk_free = pd.Series([0.005, 0.005, 0.005, 0.005])
    excess = returns - risk_free
    expected = excess.mean() / excess.std() * np.sqrt(12)
    assert sharpe_ratio(returns, risk_free_returns=risk_free) == pytest.approx(expected)
