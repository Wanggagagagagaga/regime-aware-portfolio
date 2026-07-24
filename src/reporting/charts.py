"""Plotly chart builders for the 8 result views recommended in the
implementation handbook (section 6.5): cumulative NAV, drawdown, regime
timeline, rolling vol/Sharpe, weight stack, regime x asset heatmap, cost
sensitivity, and crisis-period performance.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.evaluation.metrics import cagr, max_drawdown, sharpe_ratio

REGIME_COLORS = {
    "Goldilocks": "#2E7D32",
    "Reflation": "#F9A825",
    "Stagflation": "#C62828",
    "Slowdown": "#1565C0",
}

CRISIS_PERIODS = {
    "Global Financial Crisis": ("2008-01-01", "2009-06-30"),
    "Growth Scare 2011-12": ("2011-05-01", "2012-06-30"),
    "COVID Shock": ("2020-02-01", "2020-06-30"),
    "2022 Inflation/Hikes": ("2022-01-01", "2022-12-31"),
}


def cumulative_nav_chart(nav_curves: pd.DataFrame) -> go.Figure:
    fig = px.line(nav_curves, log_y=True, title="Cumulative Net Asset Value (log scale)")
    fig.update_layout(yaxis_title="NAV (log)", xaxis_title="Date", legend_title="")
    return fig


def drawdown_chart(nav_curves: pd.DataFrame) -> go.Figure:
    drawdown = nav_curves / nav_curves.cummax() - 1
    fig = px.area(drawdown, title="Drawdown")
    fig.update_layout(yaxis_title="Drawdown", xaxis_title="Date", legend_title="")
    return fig


def regime_timeline_chart(regime: pd.Series) -> go.Figure:
    fig = go.Figure()
    r = regime.dropna()
    if r.empty:
        return fig
    # Anchor the x-axis to actual dates. Vrect shapes alone do not contribute
    # data bounds, and the legend-only traces below use x=None.
    fig.add_trace(
        go.Scatter(
            x=[r.index[0], r.index[-1]],
            y=[0, 0],
            mode="lines",
            line=dict(color="rgba(0,0,0,0)"),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    start = r.index[0]
    current = r.iloc[0]
    for i in range(1, len(r)):
        if r.iloc[i] != current:
            fig.add_vrect(x0=start, x1=r.index[i], fillcolor=REGIME_COLORS.get(current, "#999"),
                           opacity=0.35, line_width=0)
            start, current = r.index[i], r.iloc[i]
    fig.add_vrect(x0=start, x1=r.index[-1], fillcolor=REGIME_COLORS.get(current, "#999"),
                  opacity=0.35, line_width=0)
    for label, color in REGIME_COLORS.items():
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers",
                                  marker=dict(size=10, color=color), name=label))
    fig.update_layout(title="Macro Regime Timeline", xaxis_title="Date", yaxis=dict(visible=False))
    return fig


def rolling_vol_sharpe_chart(returns: pd.Series, window: int = 12) -> go.Figure:
    rolling_vol = returns.rolling(window).std() * np.sqrt(12)
    rolling_sharpe = (returns.rolling(window).mean() * 12) / rolling_vol
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=rolling_vol.index, y=rolling_vol, name="Rolling Vol (12m)", yaxis="y1"))
    fig.add_trace(go.Scatter(x=rolling_sharpe.index, y=rolling_sharpe, name="Rolling Sharpe (12m)", yaxis="y2"))
    fig.update_layout(
        title="Rolling 12-Month Volatility and Sharpe",
        yaxis=dict(title="Volatility"),
        yaxis2=dict(title="Sharpe", overlaying="y", side="right"),
    )
    return fig


def weights_stacked_chart(weights: pd.DataFrame) -> go.Figure:
    fig = px.area(weights, title="Portfolio Weights Over Time")
    fig.update_layout(yaxis_title="Weight", xaxis_title="Date", legend_title="")
    return fig


def regime_asset_forward_return_table(
    monthly_asset_returns: pd.DataFrame,
    regime: pd.Series,
) -> pd.DataFrame:
    """Mean next-month asset return conditional on the regime known at t."""
    forward_returns = monthly_asset_returns.shift(-1)
    aligned = forward_returns.join(regime.rename("regime")).dropna(subset=["regime"])
    return aligned.groupby("regime").mean(numeric_only=True)


def regime_asset_heatmap(monthly_returns: pd.DataFrame, regime: pd.Series) -> go.Figure:
    table = regime_asset_forward_return_table(monthly_returns, regime)
    fig = px.imshow(table, text_auto=".2%", aspect="auto", color_continuous_scale="RdYlGn",
                     title="Mean Forward 1-Month Return by Regime x Asset")
    fig.update_layout(xaxis_title="Asset", yaxis_title="Regime")
    return fig


def cost_sensitivity_chart(cost_curve: pd.DataFrame) -> go.Figure:
    """cost_curve: index=cost_bps, columns=metric names (e.g. CAGR, Sharpe)."""
    fig = px.line(cost_curve, markers=True, title="Transaction Cost Sensitivity")
    fig.update_layout(xaxis_title="One-way cost (bps)", yaxis_title="Value", legend_title="")
    return fig


def crisis_period_table(returns_by_strategy: dict[str, pd.Series]) -> pd.DataFrame:
    rows = {}
    for period_name, (start, end) in CRISIS_PERIODS.items():
        row = {}
        for strategy_name, returns in returns_by_strategy.items():
            window = returns.loc[start:end].dropna()
            if window.empty:
                row[strategy_name] = np.nan
                continue
            wealth = (1 + window).prod() - 1
            row[strategy_name] = wealth
        rows[period_name] = row
    return pd.DataFrame(rows).T
