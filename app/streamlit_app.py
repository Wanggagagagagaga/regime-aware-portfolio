"""Public-facing dashboard. Reads pre-computed artifacts from
data/processed/ — run `python -m src.pipeline.build_features` and
`python -m src.pipeline.run_backtest` first.
"""
from __future__ import annotations

import json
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
    cost_sensitivity_chart,
)
from src.pipeline.record_paper_signal import canonical_signals  # noqa: E402

PROCESSED_DIR = ROOT / "data" / "processed"
RAW_DIR = ROOT / "data" / "raw"

st.set_page_config(page_title="宏观状态多资产配置研究", layout="wide")

REGIME_ZH = {
    "Goldilocks": "金发姑娘（增长上升、通胀下降）",
    "Reflation": "再通胀（增长上升、通胀上升）",
    "Stagflation": "滞胀（增长下降、通胀上升）",
    "Slowdown": "经济放缓（增长下降、通胀下降）",
    "Unknown": "未知",
}


def artifact_version() -> int:
    """Change the cache key whenever a pipeline output changes on disk."""
    watched = [
        PROCESSED_DIR / "run_metadata.json",
        PROCESSED_DIR / "performance_summary.csv",
        PROCESSED_DIR / "robustness" / "transition_event_study.csv",
        ROOT / "data" / "paper" / "signal_ledger.csv",
    ]
    return max(
        (path.stat().st_mtime_ns for path in watched if path.exists()),
        default=0,
    )


@st.cache_data
def load_data(version: int):
    # `version` is intentionally unused inside the loader: its value is part
    # of Streamlit's cache key and changes when a watched artifact is updated.
    del version
    features = pd.read_parquet(PROCESSED_DIR / "features_monthly.parquet")
    nav_curves = pd.read_parquet(PROCESSED_DIR / "nav_curves.parquet")
    weights = pd.read_parquet(PROCESSED_DIR / "portfolio_weights.parquet")
    summary = pd.read_csv(PROCESSED_DIR / "performance_summary.csv", index_col=0)
    turnover = pd.read_parquet(PROCESSED_DIR / "strategy_turnover.parquet")
    prices = pd.read_parquet(RAW_DIR / "prices_daily.parquet")
    metadata = json.loads((PROCESSED_DIR / "run_metadata.json").read_text())
    robustness_dir = PROCESSED_DIR / "robustness"
    robustness = {
        "ablation": pd.read_csv(robustness_dir / "ablation_ladder.csv", index_col=0),
        "cost": pd.read_csv(robustness_dir / "cost_sensitivity.csv", index_col=0),
        "walk_forward": pd.read_csv(robustness_dir / "walk_forward_windows.csv", index_col=0),
        "bootstrap": pd.read_csv(robustness_dir / "bootstrap_confidence_intervals.csv", index_col=0),
        "transition": pd.read_csv(robustness_dir / "transition_event_study.csv", index_col=0),
    }
    ledger_path = ROOT / "data" / "paper" / "signal_ledger.csv"
    paper_ledger = pd.read_csv(ledger_path) if ledger_path.exists() else pd.DataFrame()
    return (
        features,
        nav_curves,
        weights,
        summary,
        turnover,
        prices,
        metadata,
        robustness,
        paper_ledger,
    )


try:
    (
        features,
        nav_curves,
        weights,
        summary,
        turnover,
        prices,
        metadata,
        robustness,
        paper_ledger,
    ) = load_data(artifact_version())
except FileNotFoundError:
    st.error("没有找到回测结果。请先在项目目录运行 `./reproduce.sh`。")
    st.stop()

regime = features["regime"]
monthly_returns = nav_curves.pct_change()
strategy_returns = monthly_returns["Regime-Aware Strategy"]

st.title("宏观状态多资产配置研究系统")
st.caption(
    "Regime-Aware Multi-Asset Portfolio｜月度调仓研究项目，不是实盘交易产品。"
    "历史回测结果不代表未来表现。"
)

(
    tab_overview,
    tab_performance,
    tab_regimes,
    tab_portfolio,
    tab_robustness,
    tab_methodology,
) = st.tabs(
    [
        "总览 Overview",
        "表现 Performance",
        "宏观状态 Regimes",
        "持仓 Portfolio",
        "稳健性 Robustness",
        "方法 Methodology",
    ]
)

with tab_overview:
    current_regime = regime.dropna().iloc[-1] if regime.notna().any() else "Unknown"
    latest_weights = weights.iloc[-1].sort_values(ascending=False)
    latest_weights.name = "weight"
    latest_weights.index.name = "ticker"
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("当前宏观状态", REGIME_ZH.get(current_regime, current_regime))
    col2.metric("历史 Sharpe（超额于 BIL）", f"{summary.loc['Regime-Aware Strategy', 'Sharpe']:.2f}")
    col3.metric("策略最大回撤", f"{summary.loc['Regime-Aware Strategy', 'Max Drawdown']:.1%}")
    col4.metric("行情更新至", metadata["last_market_observation"])
    st.caption(
        f"历史回测从 {metadata['evaluation_start']} 开始；"
        f"最后一个完整信号月份为 {metadata['last_completed_month']}。"
        "这不是未经查看的真实样本外业绩。"
    )

    st.subheader("最新目标仓位 Latest target weights")
    st.caption("这是模型在最后一个完整信号月末给出的目标配置，不是投资建议。")
    chart_df = latest_weights[latest_weights > 0].reset_index()
    st.bar_chart(chart_df, x="ticker", y="weight")

    st.subheader("策略与基准的历史净值 Strategy vs benchmarks")
    st.plotly_chart(cumulative_nav_chart(nav_curves), width="stretch")

with tab_performance:
    st.subheader("表现汇总 Performance summary")
    st.caption(
        "CAGR 是复合年化收益；Sharpe 衡量单位波动对应的超额收益；"
        "Max Drawdown 是历史高点到之后最低点的最大跌幅。"
    )
    st.dataframe(summary.style.format("{:.4f}"))
    st.plotly_chart(drawdown_chart(nav_curves), width="stretch")
    st.plotly_chart(rolling_vol_sharpe_chart(strategy_returns), width="stretch")

with tab_regimes:
    st.info(
        "四种状态由增长趋势和通胀趋势共同决定。下方热力图统计的是某种状态出现后，"
        "各资产下个月的平均收益，而不是同月收益。"
    )
    st.plotly_chart(regime_timeline_chart(regime), width="stretch")
    asset_returns = prices.resample("ME").last().pct_change()
    asset_returns = asset_returns.drop(columns=["BIL"], errors="ignore")
    st.plotly_chart(regime_asset_heatmap(asset_returns, regime), width="stretch")
    st.subheader("状态分布 Regime distribution")
    regime_counts = regime.map(REGIME_ZH).value_counts(dropna=True)
    st.bar_chart(regime_counts)

with tab_portfolio:
    st.caption(
        "风险资产权重受单资产 35% 上限和 10% 目标波动率约束；"
        "未分配资金进入 BIL（现金替代）。"
    )
    st.plotly_chart(weights_stacked_chart(weights), width="stretch")
    st.subheader("月度换手率 Monthly turnover")
    st.line_chart(turnover)
    st.subheader("真实样本外记录 Prospective paper portfolio")
    if paper_ledger.empty:
        st.warning(
            "尚未记录 paper signal。运行一次 `./reproduce.sh` 后，系统会保存"
            "当月第一次生成的状态和仓位。"
        )
    else:
        canonical = canonical_signals(paper_ledger)
        weight_columns = [
            column
            for column in weights.columns
            if column in canonical.columns
        ]
        paper_view = canonical[
            [
                "recorded_at_utc",
                "signal_month",
                "market_data_through",
                "regime",
                *weight_columns,
            ]
        ].copy()
        st.caption(
            "每个信号月份只把最早记录视为正式 paper signal。后续因代码、"
            "参数或数据变化产生的版本只会追加，不会覆盖首次记录。"
        )
        st.dataframe(
            paper_view.style.format(
                {ticker: "{:.1%}" for ticker in weight_columns}
            )
        )
        revisions = len(paper_ledger) - len(canonical)
        st.caption(
            f"正式月份数：{len(canonical)}｜保留的后续修订数：{revisions}｜"
            f"记录起点：{canonical.iloc[0]['recorded_at_utc']}"
        )

with tab_robustness:
    st.info(
        "这一页用于检查结果是否只来自某个危机、某个参数或过低的交易成本。"
        "稳健性检验比单一 Sharpe 数字更重要。"
    )
    st.subheader("危机阶段累计收益 Crisis-period cumulative return")
    crisis_table = crisis_period_table({name: nav_curves[name].pct_change() for name in nav_curves.columns})
    st.dataframe(crisis_table.style.format("{:.1%}"))
    st.subheader("分阶段表现 Walk-forward windows")
    st.dataframe(
        robustness["walk_forward"][["CAGR", "Sharpe", "Max Drawdown"]].style.format(
            {"CAGR": "{:.2%}", "Sharpe": "{:.2f}", "Max Drawdown": "{:.2%}"}
        )
    )
    st.subheader("消融实验 Ablation ladder")
    st.caption(
        "A1 只用逆波动率；A2 加入同状态历史表现；A3 加入动量；"
        "A4 再加入 VIX 与目标波动率控制。"
    )
    st.dataframe(
        robustness["ablation"][["CAGR", "Sharpe", "Max Drawdown", "avg_monthly_turnover"]]
        .style.format("{:.3f}")
    )
    st.subheader("状态切换事件研究 Regime-transition event study")
    st.caption(
        "直接比较状态发生变化后，A3（加入动量）与 A2（不含动量）的未来"
        " 1、3、6 个月累计收益。事件窗口严格从状态变化后的下一个月开始。"
    )
    transition_display = robustness["transition"].rename(
        columns={
            "n_events": "事件数",
            "A2_mean_cumulative_return": "A2 平均累计收益",
            "A3_mean_cumulative_return": "A3 平均累计收益",
            "momentum_mean_difference": "动量平均增量",
            "momentum_win_rate": "动量胜率",
            "ci_low": "90% CI 下界",
            "ci_high": "90% CI 上界",
        }
    )
    transition_display.index.name = "状态切换后月数"
    st.dataframe(
        transition_display.style.format(
            {
                "事件数": "{:.0f}",
                "A2 平均累计收益": "{:.2%}",
                "A3 平均累计收益": "{:.2%}",
                "动量平均增量": "{:.2%}",
                "动量胜率": "{:.1%}",
                "90% CI 下界": "{:.2%}",
                "90% CI 上界": "{:.2%}",
            }
        )
    )
    st.caption(
        "当前三个期限的置信区间都跨过 0：动量的点估计略为正向，"
        "但没有足够证据证明它能稳定缓冲状态切换后的损失。"
    )
    st.subheader("交易成本敏感度 Transaction-cost sensitivity")
    st.plotly_chart(
        cost_sensitivity_chart(robustness["cost"][["CAGR", "Sharpe"]]),
        width="stretch",
    )
    st.subheader("90% 区块 Bootstrap 置信区间")
    st.caption("如果“相对 60/40 的差异”区间跨过 0，就不能宣称统计显著优于基准。")
    st.dataframe(robustness["bootstrap"].style.format("{:.4f}"))

with tab_methodology:
    st.markdown(
        """
### 防止未来数据泄漏 Point-in-time discipline

在月份 *t* 的最后一个交易日，模型只能使用当时已经观察到的价格，以及
`release_available_date` 不晚于当日的宏观数据。月份 *t* 算出的仓位到
*t+1* 才执行，并用于 *t+1* 的收益。这种严格的一期执行延迟由
`src/backtest/engine.py` 实现。

### 宏观状态定义 Regime definition

增长或通胀趋势 = 当前同比变化减去此前 6 个月平均值，判断阈值固定为 0，
没有根据回测结果调参：

- Goldilocks 金发姑娘：增长上升、通胀下降；
- Reflation 再通胀：增长上升、通胀上升；
- Stagflation 滞胀：增长下降、通胀上升；
- Slowdown 放缓：增长下降、通胀下降。

### 已知限制 Known limitations

- 默认宏观数据是今天看到的 FRED 修订值，并使用约一个月的发布时间延迟；
  这不等同于完整的历史 ALFRED vintage 重建。
- 价格来自非官方便利数据源 `yfinance`。
- ETF 池只包含目前仍上市的产品，存在幸存者偏差。
- 月度换手不低；模型计入显式交易成本，但没有模拟机构规模的市场冲击。
- 这是历史研究，不是实盘记录，也不是投资建议。
"""
    )
