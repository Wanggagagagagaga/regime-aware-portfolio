# Regime-Aware Multi-Asset Portfolio Research System

A monthly-rebalanced, regime-aware multi-asset allocation research pipeline:
classify growth/inflation macro regimes from point-in-time-available data,
combine with trend and risk signals across 11 ETFs, and compare
out-of-sample against four static benchmarks (buy-and-hold SPY, 60/40,
equal weight, simplified risk parity).

Status: MVP in progress. See [docs/research_plan.md](docs/research_plan.md)
for the pre-registered hypotheses this project is testing.

## Quickstart

```bash
pip install -e .
python -m src.data.download_market --config config/assets.yaml
python -m src.data.download_macro --config config/assets.yaml
pytest -q
```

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
