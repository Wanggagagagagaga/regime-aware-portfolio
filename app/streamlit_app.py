"""Public-facing dashboard. Reads pre-computed artifacts from
data/processed/ — run `python -m src.pipeline.build_features` and
`python -m src.pipeline.run_backtest` first.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.reporting.charts import (  # noqa: E402
    cumulative_nav_chart,
    drawdown_chart,
    regime_timeline_chart,
    rolling_vol_sharpe_chart,
    weights_stacked_chart,
    regime_asset_heatmap,
    crisis_period_table,
)

PROCESSED_DIR = ROOT / "data" / "processed"

st.set_page_config(page_title="Regime-Aware Multi-Asset Portfolio", layout="wide")


@st.cache_data
def load_data():
    features = pd.read_parquet(PROCESSED_DIR / "features_monthly.parquet")
    nav_curves = pd.read_parquet(PROCESSED_DIR / "nav_curves.parquet")
    weights = pd.read_parquet(PROCESSED_DIR / "portfolio_weights.parquet")
    summary = pd.read_csv(PROCESSED_DIR / "performance_summary.csv", index_col=0)
    turnover = pd.read_parquet(PROCESSED_DIR / "strategy_turnover.parquet")
    return features, nav_curves, weights, summary, turnover


try:
    features, nav_curves, weights, summary, turnover = load_data()
except FileNotFoundError:
    st.error(
        "No processed results found. Run:\n\n"
        "```\npython -m src.data.download_market --config config/assets.yaml\n"
        "python -m src.data.download_macro --config config/assets.yaml\n"
        "python -m src.pipeline.build_features --config config/strategy.yaml\n"
        "python -m src.pipeline.run_backtest --config config/strategy.yaml\n```"
    )
    st.stop()

regime = features["regime"]
monthly_returns = nav_curves.pct_change()
strategy_returns = monthly_returns["Regime-Aware Strategy"]

st.title("Regime-Aware Multi-Asset Portfolio Research System")
st.caption(
    "A monthly-rebalanced research project, not a live trading product. "
    "Backtest results are not indicative of live performance."
)

tab_overview, tab_performance, tab_regimes, tab_portfolio, tab_robustness, tab_methodology = st.tabs(
    ["Overview", "Performance", "Regimes", "Portfolio", "Robustness", "Methodology"]
)

with tab_overview:
    current_regime = regime.dropna().iloc[-1] if regime.notna().any() else "Unknown"
    latest_weights = weights.iloc[-1].sort_values(ascending=False)
    latest_weights.name = "weight"
    latest_weights.index.name = "ticker"
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Current Regime", current_regime)
    col2.metric("Strategy OOS Sharpe", f"{summary.loc['Regime-Aware Strategy', 'Sharpe']:.2f}")
    col3.metric("Strategy Max Drawdown", f"{summary.loc['Regime-Aware Strategy', 'Max Drawdown']:.1%}")
    col4.metric("Last Updated", str(features.index.max().date()))

    st.subheader("Latest target weights")
    chart_df = latest_weights[latest_weights > 0].reset_index()
    st.bar_chart(chart_df, x="ticker", y="weight")

    st.subheader("Strategy vs benchmarks — out-of-sample")
    st.plotly_chart(cumulative_nav_chart(nav_curves), width="stretch")

with tab_performance:
    st.subheader("Performance summary")
    st.dataframe(summary.style.format("{:.4f}"))
    st.plotly_chart(drawdown_chart(nav_curves), width="stretch")
    st.plotly_chart(rolling_vol_sharpe_chart(strategy_returns), width="stretch")

with tab_regimes:
    st.plotly_chart(regime_timeline_chart(regime), width="stretch")
    st.plotly_chart(regime_asset_heatmap(monthly_returns[["Regime-Aware Strategy"]], regime), width="stretch")
    st.subheader("Regime distribution")
    st.bar_chart(regime.value_counts(dropna=True))

with tab_portfolio:
    st.plotly_chart(weights_stacked_chart(weights), width="stretch")
    st.subheader("Monthly turnover")
    st.line_chart(turnover)

with tab_robustness:
    st.subheader("Crisis-period cumulative return")
    crisis_table = crisis_period_table({name: nav_curves[name].pct_change() for name in nav_curves.columns})
    st.dataframe(crisis_table.style.format("{:.1%}"))
    st.info(
        "Full walk-forward, ablation, and cost-sensitivity grids are run via "
        "the robustness scripts (see docs/research_plan.md) and are not yet "
        "wired into this page for the MVP."
    )

with tab_methodology:
    st.markdown(
        """
### Point-in-time discipline

Signals are formed on the last trading day of month *t* using only prices
observed by that date and macro data whose `release_available_date` is on
or before that date. Weights decided at *t* are executed at the start of
*t+1* and held through *t+1*'s return period — a strict one-period
execution lag enforced in `src/backtest/engine.py`.

### Regime definition

Growth and inflation trend = year-over-year change minus its trailing
6-month average, threshold fixed at 0 (not tuned on the backtest sample).
Four quadrants: Goldilocks (growth up / inflation down), Reflation (both
up), Stagflation (growth down / inflation up), Slowdown (both down).

### Known limitations

- MVP macro data uses today's *revised* FRED values shifted back by one
  month, not true ALFRED point-in-time vintages — see
  `src/data/macro.py` docstring.
- Price data is `yfinance`, an unofficial convenience source.
- ETF universe survivorship: only currently-listed ETFs are used.
"""
    )
