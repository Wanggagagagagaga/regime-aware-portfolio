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
write-up — **read the "Read this before trusting the headline number"
box at the top of that report first.**

**Headline OOS result (2008-2026, net of 5bps costs)**: Sharpe 0.87,
Sortino 0.85, Max Drawdown -17.8%, and Calmar 0.51 all beat *every* one of
the 4 static benchmarks simultaneously; CAGR 9.07% beats 3 of 4 (all but
Buy & Hold SPY's 11.78%, which came with a -46.3% drawdown). This headline
table is the result of a **directed parameter search aimed specifically at
beating every benchmark** (widened the asset cap 35%→85%, target vol
10%→40%, rebalanced the momentum/conditional score mix to 50/50) — a
materially higher overfitting risk than the rest of this project's
otherwise pre-registered, walk-forward-disciplined methodology. The report
says this plainly; treat the headline numbers as an in-sample-tuned upper
bound, and weight the walk-forward/bootstrap sections more heavily.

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
