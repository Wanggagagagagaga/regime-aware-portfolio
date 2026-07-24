# Regime-Aware Multi-Asset Portfolio Research System

> **Interactive research site:**  
> https://wanggagagagagaga.github.io/regime-aware-portfolio/
>
> 最新运行结果的中文版本见
> [中文研究摘要](reports/研究报告_中文.md)。
>
> macOS 用户也可以直接双击 `打开仪表盘.command`，不需要记命令。

A monthly-rebalanced, regime-aware multi-asset allocation research pipeline:
classify growth/inflation macro regimes from release-lagged macro data,
combine with trend and risk signals across 11 ETFs, and compare
historically against four static benchmarks (buy-and-hold SPY, 60/40,
equal weight, simplified risk parity).

Status: MVP complete — data pipeline, regime/signal features, backtest
engine, 4 benchmarks, ablation ladder, cost sensitivity, walk-forward, and
bootstrap confidence intervals, plus a direct regime-transition event study
and an append-only prospective paper-signal ledger all run end to end. See
[docs/research_plan.md](docs/research_plan.md) for the pre-registered
hypotheses and [reports/research_report.md](reports/research_report.md)
for the full write-up, including where the strategy did **not** clear its
own pre-registered success bar.

**Headline historical result (2008-01 to 2026-06, net of 5bps costs)**:
CAGR 7.47%, BIL-excess Sharpe 0.77, and max drawdown -14.8%, versus 60/40's
8.22%, 0.74, and -27.6%. The locked point-estimate success criterion is met,
but paired 90% bootstrap intervals for the drawdown and Sharpe differences
cross zero, so the improvement is directionally encouraging rather than
statistically established. This is a historical backtest, not an untouched
out-of-sample track record.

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
├── website/            public TypeScript research site + generated data snapshot
├── reports/            research_report.md — generated from latest run
└── docs/               research_plan.md
```

## Monthly research refresh

The public repository includes a scheduled GitHub Actions workflow that runs
on the second day of every month (Asia/Singapore), after the prior calendar
month is complete. It reruns the full pipeline, executes the test suite, exports
`website/public/research-data.json`, commits only verified artifacts, builds the
static React site, and deploys it to GitHub Pages.

The same workflow can be started manually from the **Actions** tab. If a data
download, pipeline stage, or test fails, the workflow stops before committing,
so the last verified public snapshot remains intact.

## Point-in-time discipline

This project's core claim is not a Sharpe number — it is that prices,
execution, and macro release lags are aligned without using later dates. The
default FRED dataset still contains revised historical values; this documented
limitation is addressed by the optional ALFRED initial-release mode. See
`docs/research_plan.md` and the leakage guards documented in
`src/features/regime.py` (macro release lag) and `src/backtest/engine.py`
(execution lag) for the specifics.

## Disclaimer

This is a research and backtesting project, not investment advice. Backtest
results are not indicative of live trading performance.
