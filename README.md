# Regime-Aware Multi-Asset Portfolio Research System

A monthly-rebalanced, regime-aware multi-asset allocation research pipeline:
classify growth/inflation macro regimes from point-in-time-available data,
combine with trend and risk signals across 11 ETFs, and compare
out-of-sample against four static benchmarks (buy-and-hold SPY, 60/40,
equal weight, simplified risk parity).

Status: MVP complete — data pipeline, regime/signal features, backtest
engine, 4 benchmarks, ablation ladder, cost sensitivity, walk-forward,
bootstrap confidence intervals, and turnover-control weight smoothing all
run end to end. See [docs/research_plan.md](docs/research_plan.md) for the
pre-registered hypotheses and
[reports/research_report.md](reports/research_report.md) for the full
write-up, including confidence intervals that are directionally strong
but not proven at high statistical confidence.

**Headline OOS result (2008-2026, net of 5bps costs)**: Sharpe 0.91 vs.
60/40's 0.87, max drawdown -12.8% vs. 60/40's -27.6% (54% relative
improvement) — clears the pre-registered primary success bar on both legs.
Turnover-control weight smoothing (α=0.25, chosen from a stable
Sharpe/turnover plateau, not a cherry-picked spike — see the report) was
the single biggest driver of this result: pre-smoothing turnover was
56%/month and Sharpe was 0.76. See the research report for the full
hypothesis-by-hypothesis breakdown, including a rejected sub-hypothesis
(H3) and confidence intervals that still touch zero.

## Quickstart

```bash
pip install -e .
./reproduce.sh
streamlit run app/streamlit_app.py
```

`reproduce.sh` downloads data, builds features, runs the backtest against
four benchmarks, runs the ablation/cost-sensitivity/walk-forward/bootstrap
robustness suite, and runs the test suite — one command end to end.

## Repository layout

```
regime-aware-portfolio/
├── config/            # assets.yaml, strategy.yaml — no hardcoded parameters
├── data/               raw/ (never hand-edited) interim/ processed/
├── src/
│   ├── data/           market.py, macro.py — download adapters
│   ├── features/       regime.py, signals.py
│   ├── portfolio/      weights.py
│   ├── backtest/       engine.py
│   ├── evaluation/     metrics.py
│   └── reporting/      charts.py
├── tests/              point-in-time / no-lookahead correctness tests
├── app/                streamlit_app.py
├── reports/            research_report.pdf
└── docs/               research_plan.md
```

## Point-in-time discipline

This project's core claim is not a Sharpe number — it is that every signal
only uses information that was actually available at decision time. See
`docs/research_plan.md` and the leakage guards documented in
`src/features/regime.py` (macro release lag) and `src/backtest/engine.py`
(execution lag) for the specifics.

## Disclaimer

This is a research and backtesting project, not investment advice. Backtest
results are not indicative of live trading performance.
