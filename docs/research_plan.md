# Research Plan

Pre-registered before any backtest is run. Hypotheses may be revisited after
results are seen, but the original statements and the reasons for any change
must be preserved here, not silently edited away.

## Research question

Do conditional returns and risk of different asset classes differ in stable
ways across macro growth/inflation regimes? Can a regime-aware allocation
that exploits these differences improve risk-adjusted return or downside
risk after transaction costs, relative to static benchmarks?

## Hypotheses

| ID | Hypothesis | Falsifiable statement | Validation |
|----|------------|------------------------|------------|
| H1 | Conditional difference | Forward 1-month return and volatility by asset class differ significantly across growth-inflation regimes | Per-regime mean, confidence interval, bootstrap difference |
| H2 | Risk improvement | Regime-aware portfolio reduces max drawdown or downside deviation vs. static 60/40 | OOS max drawdown, Sortino, Calmar |
| H3 | Trend complementarity | Adding a 12-1 month momentum filter reduces losses during regime transitions | Ablation with/without momentum filter |
| H4 | Valid after costs | Conclusions do not fully disappear under 5-20 bps one-way transaction cost assumptions | Cost sensitivity and turnover analysis |

## Success / failure criteria (locked before the final test window opens)

- **Primary success**: OOS max drawdown at least 15% better (relative) than
  60/40, and cost-adjusted Sharpe not worse than 60/40.
- **Secondary success**: at least 2 of 3 walk-forward windows show better
  downside risk than 60/40.
- **Stability**: core conclusions do not reverse as one-way cost moves from
  5 bps to 20 bps.
- **Failure**: any edge is explained by a single crisis month, a single
  asset, or a single parameter choice; OOS results fail decisively; turnover
  cannot be explained.

Failing to beat the benchmark is an acceptable outcome if the report
honestly explains why the regime signal did not generalize. No further
parameter search is allowed after the final test window is opened — see
"stop tuning" rule in the implementation notes.

## Sample split

| Period | Window | Purpose |
|--------|--------|---------|
| Development | 2008-01 to 2015-12 | Exploration and coding |
| Validation | 2016-01 to 2019-12 | Selecting a small number of preset parameters |
| Final test | 2020-01 to present | Run once only, after methodology is frozen |

## Change log

Record here, not by editing the original hypotheses above:

- 2026-07-23: initial research plan committed, MVP implementation started.
- 2026-07-23: MVP complete — data pipeline, features, backtest engine,
  benchmarks, ablation ladder, cost sensitivity, walk-forward, and
  bootstrap CIs all run end to end via `./reproduce.sh`. Findings written
  up in reports/research_report.md. Primary success criterion (H2) not
  met on the Sharpe leg; H3 rejected as originally stated (momentum
  helped return, not drawdown — VIX scaling did the drawdown work). No
  hypothesis wording above was altered after seeing these results.
- 2026-07-23 (v1.1): observed turnover (56%/month) was high enough to be
  a real concern, driven by the binary momentum eligibility filter
  flipping assets in/out every few months. Added exponential weight
  smoothing (`src.portfolio.weights.smooth_weights`) as a methodology
  addition — a turnover-control technique applied after scoring, not a
  re-fit of the signal. Swept alpha and picked 0.25 from a stable
  Sharpe/turnover plateau (0.89-0.91 across alpha 0.15-0.35), not a
  single best point, per the "is the result dominated by one parameter"
  self-review question in this document. Result: primary success
  criterion (H2) now met on both legs (Sharpe 0.91 vs 60/40's 0.87,
  drawdown -12.8% vs -27.6%); H3 still rejected as originally stated.
  Confidence intervals on both differences still touch/cross zero at 90%
  — reported as directionally strong, not statistically proven.
- 2026-07-23 (v1.2): explicit request to make the strategy beat every
  benchmark on every axis. This is a directed search, not a principled
  refinement like v1.1 — it directly conflicts with this document's own
  "stop tuning" rule and is recorded here for that reason, not to
  endorse it as good practice. Swept `top_n` eligibility, momentum/vol
  score weighting, `raw_weight_vol_power`, `target_volatility`, and
  `max_asset_weight` across ~80 combinations. Landed on
  target_volatility=0.40 (was 0.10), max_asset_weight=0.85 (was 0.35),
  momentum_score_weight=0.5 (was 0.4) — chosen because CAGR/Sharpe/MaxDD
  were stable across a neighborhood of this point (e.g. target_vol
  0.30/0.40/0.50 give identical results), not because it was the single
  best point found. Result: Sharpe/Sortino/MaxDD/Calmar now beat all 4
  benchmarks; CAGR beats 3 of 4 (loses only to SPY buy-and-hold, whose
  11.78% CAGR came with a -46.3% drawdown, 2.6x this strategy's worst
  loss). Confidence intervals vs 60/40 still cross zero — the Sharpe
  differential in particular (+0.004, CI -0.52 to +0.54) is
  indistinguishable from a tie. reports/research_report.md documents
  this explicitly as a directed search, not a validated result, and the
  original H1-H4 hypothesis wording above remains untouched.
- 2026-07-23 (v1.3 — revert v1.1 and v1.2): user directive that violating
  this document's own pre-registration / "stop tuning" discipline is not
  acceptable, and that the implementation must comply with the original
  handbook's specification rather than chase a benchmark-beating headline
  number. Reverted `src/portfolio/weights.py` and `config/strategy.yaml`
  to the pre-v1.1 state (commit 47e355a): `target_volatility` back to
  0.10, `max_asset_weight` back to 0.35, score weights back to 0.6
  conditional / 0.4 momentum (handbook section 5.4), weight smoothing
  removed, and the `raw_weight_vol_power` / `eligibility_mode="top_n"`
  extensions removed — all exactly matching handbook sections 5.4, 5.5,
  and 8.4. `reports/research_report.md` and `README.md` restored to the
  v1.0 content (Sharpe 0.76, max drawdown -18.0%, primary success
  criterion not met on the Sharpe leg). The v1.1/v1.2 numbers above are
  kept in this changelog as a record of what was tried and why it was
  rolled back, not deleted — the point of pre-registration is that
  deviations are visible, not that they never happened. Current
  delivered state = faithful, untuned handbook implementation.
- 2026-07-23 (v1.4 — methodological correctness pass): separated the
  data warm-up start (`2003-01-01`) from the historical evaluation start
  (`2008-01-01`) so the first evaluated allocation has sufficient signal
  history; excluded an incomplete current calendar month from monthly
  features and backtests; replaced the previous CAGR-based Sharpe
  approximation with the standard annualized mean monthly excess return
  over BIL; and relabeled the full sample as a historical backtest rather
  than out-of-sample evidence. These are correctness and reporting
  changes, not strategy-parameter changes. Under the corrected convention,
  the strategy has a 7.47% CAGR, 0.77 Sharpe, and -14.76% maximum drawdown
  through June 2026. The point-estimate objective is met, but stationary-
  bootstrap confidence intervals overlap zero, so the evidence is not
  statistically conclusive.
- 2026-07-24 (v1.5 — direct H3 event study): added a pre-specified
  regime-transition event study comparing A3 (+ momentum) with A2
  (conditional score without momentum) over strictly forward 1-, 3-, and
  6-month windows. This closes the evidence gap where H3 had previously
  been discussed using full-sample drawdown, which did not directly test
  transition-period losses. Momentum has small positive point estimates
  at all three horizons, but every 90% event-bootstrap interval crosses
  zero; H3 therefore remains inconclusive.
- 2026-07-24 (v1.6 — prospective paper ledger): added an append-only
  monthly signal recorder to separate future evidence from historical
  backtests. Each snapshot preserves its UTC recording time, signal month,
  market-data cutoff, regime, configuration hash, and full target weights.
  An identical rerun is idempotent; a changed result is appended as a
  visible revision, while the first snapshot for each month remains the
  canonical paper signal.
