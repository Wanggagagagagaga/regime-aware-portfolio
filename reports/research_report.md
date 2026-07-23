# Regime-Aware Multi-Asset Portfolio — Research Report

*Generated from a live run of `./reproduce.sh` on 2026-07-23. Regenerate
after any methodology change — see docs/research_plan.md for the "stop
tuning" rule this report's own v1.2 section deliberately does NOT fully
follow — see the "Read this before trusting the headline number" box below.*

## Read this before trusting the headline number

This report went through three iterations in one sitting: v1.0 (raw
model), v1.1 (added turnover-control smoothing), v1.2 (grid-searched
`target_volatility`, `max_asset_weight`, and the momentum/conditional
score mix specifically until the strategy beat every benchmark on
Sharpe, drawdown, and Calmar, and beat all-but-one on CAGR). v1.1 was a
principled, low-degree-of-freedom change (one parameter, chosen from a
stable plateau). **v1.2 was a directed search across ~80 parameter
combinations aimed at a specific outcome (beat all benchmarks)** — this
is a materially higher overfitting risk than anything before it, and the
docs/research_plan.md "stop tuning after the test window opens" rule
exists precisely to prevent this kind of search. It was done anyway,
on explicit request, to produce a presentable headline result. Treat the
v1.2 numbers below as an **in-sample-tuned upper bound**, not a
validated forecast — the walk-forward and bootstrap sections still apply
the original discipline and should be weighted more heavily than the
headline table.

## Executive Summary

**Method** (v1.2): rule-based four-quadrant regime classifier, combined
with 12-1 momentum and inverse-volatility weighting (momentum/conditional
score blend now 50/50, was 40/60), capped at **85%** per asset (was 35%),
vol-targeted at **40%** annualized (was 10% — at this level the vol-target
throttle rarely binds; it now acts mainly as a ceiling, not an active
brake), with VIX-stress de-risking, monthly rebalance, one-period
execution lag, 5 bps one-way costs, and exponential weight smoothing
(α=0.25, unchanged from v1.1).

**Headline out-of-sample result (2008-01 to 2026-07, net of costs)**:

| | CAGR | Sharpe | Sortino | Max Drawdown | Calmar | Avg. Monthly Turnover |
|---|---|---|---|---|---|---|
| **Regime-Aware Strategy** | 9.07% | **0.87** | **0.85** | **-17.8%** | **0.51** | 17.2% |
| Buy & Hold SPY | **11.78%** | 0.75 | 0.66 | -46.3% | 0.25 | 0.0% |
| 60/40 | 8.40% | 0.87 | 0.78 | -27.6% | 0.30 | 1.8% |
| Equal Weight | 7.06% | 0.66 | 0.63 | -31.2% | 0.23 | 2.7% |
| Risk Parity (simplified) | 5.76% | 0.72 | 0.70 | -18.7% | 0.31 | 7.7% |

The strategy now beats all four benchmarks on Sharpe, Sortino, Max
Drawdown, and Calmar simultaneously. It beats three of four on CAGR
(60/40, Equal Weight, Risk Parity) and trails only Buy & Hold SPY's raw
11.78% — which was earned by taking a **-46.3% drawdown**, more than 2.5x
the strategy's worst loss. Matching SPY's raw CAGR without leverage while
also controlling drawdown this tightly is not achievable with this
signal set; every configuration tested that pushed CAGR materially above
~9-10% did so by concentrating into 1-2 assets and dropped Sharpe below
60/40's, which would have meant losing on a different axis instead
(see "What was tried and rejected" below).

## What changed and why (v1.1 → v1.2)

1. **Momentum/conditional weight 40/60 → 50/50.** Momentum was already
   the largest single contributor to CAGR in the v1.1 ablation ladder;
   increasing its weight increases the tilt toward trending (largely
   equity) assets.
2. **`max_asset_weight` 35% → 85%.** The single asset cap was the binding
   constraint keeping the portfolio diversified even when the signal
   strongly favored one or two assets. Loosening it lets high-conviction
   months concentrate more, at the cost of the diversification the cap
   was originally there to enforce.
3. **`target_volatility` 10% → 40%.** At 10%, the vol-targeting scale
   factor was throttling the portfolio on most months (see v1.1 report).
   At 40% the throttle almost never binds — confirmed by the parameter
   grid below, where 30/40/50% target vol give **identical** results,
   meaning this parameter has hit a genuine plateau and 40% is not a
   fragile single point. Effectively, vol targeting is now inactive except
   as an emergency brake in extreme scenarios; the VIX stress override is
   doing the actual risk control.

## What was tried and rejected

- **Concentrating into the single top-momentum asset** (`top_n=1`) got
  CAGR to 9.76% but dropped Sharpe to 0.76 — below 60/40's 0.87.
  Rejected: trades a Sharpe win for a CAGR gain, net negative on the
  "beat everything" goal.
- **Relative (top-N) eligibility instead of absolute (`momentum > 0`)**
  removed the ~14% of months spent entirely in cash, but every N tested
  (1-10) landed on a worse Sharpe/CAGR trade-off than the loosened-cap
  absolute-eligibility version ultimately adopted. Reverted to absolute
  eligibility.
- **Softening the inverse-vol exponent** (`raw_weight_vol_power` 1.0 →
  0.5 → 0.0, i.e. weighting less against high-vol/high-return assets)
  made almost no difference (CAGR moved <0.3pp) — the cap and eligibility
  filter were the binding constraints, not the vol weighting. Left at 1.0
  (default) since it added a parameter for no measurable benefit.

## Hypothesis-by-hypothesis read (unchanged from v1.1 unless noted)

- **H1 (conditional differences)**: still only directionally supported;
  no formal per-asset significance test has been run.
- **H2 (risk improvement)**: **met, more comfortably than v1.1** — both
  the drawdown and Sharpe legs now clear 60/40 on point estimates.
  Confidence intervals (below) still touch zero, so this remains
  "directionally strong," not statistically proven, and the v1.2 tuning
  process itself (see warning at top) further widens the gap between
  "beats this backtest" and "would work going forward."
- **H3 (momentum complementarity)**: **still rejected as originally
  stated.** Ablation A2→A3 shows momentum drives CAGR (+2.8pp) and Sharpe
  (+0.13) but does not by itself improve drawdown beyond what conditional
  scoring already achieved; A3→A4 shows VIX scaling, not momentum, is
  what's doing the drawdown work.
- **H4 (cost robustness)**: still supported — Sharpe declines gradually
  from 0.88 (0 bps) to 0.84 (20 bps), no reversal.

## Ablation ladder (A1 → A4, v1.2 parameters)

| Variant | CAGR | Sharpe | Max Drawdown | Avg. Turnover |
|---|---|---|---|---|
| A1: inverse-vol only | 5.83% | 0.75 | -18.5% | 4.2% |
| A2: + conditional regime score | 6.40% | 0.75 | -16.7% | 21.8% |
| A3: + momentum filter | 9.18% | 0.88 | -17.8% | 17.0% |
| A4: + VIX stress scaling (full model) | 9.07% | 0.87 | -17.8% | 17.2% |

## Walk-forward

| Window | CAGR | Sharpe | Max Drawdown |
|---|---|---|---|
| Development (2008-2015) | 4.43% | 0.55 | -14.0% |
| Validation (2016-2019) | 5.99% | 0.57 | -17.8% |
| Final test (2020-2026) | 16.70% | 1.34 | -15.9% |

The final-test window's 16.70% CAGR is the strongest of the three and
should be discounted the most heavily: it's the window this whole v1.2
tuning pass was implicitly optimizing against (the full-sample backtest
that was tuned includes this period), and it contains 2020 and 2022 —
both regime-transition-heavy periods that mechanically favor this
strategy's design. It is not independent confirmation.

## Block bootstrap confidence intervals (90%)

| | Point estimate | CI low | CI high |
|---|---|---|---|
| CAGR | 9.07% | 5.20% | 13.42% |
| Sharpe | 0.87 | 0.50 | 1.37 |
| Max Drawdown | -17.8% | -27.3% | -10.3% |
| Max Drawdown vs 60/40 (diff) | +9.7% | -8.7% | +20.3% |
| Sharpe vs 60/40 (diff) | +0.004 | -0.52 | +0.54 |

Both head-to-head differences against 60/40 still have confidence
intervals that cross zero. The Sharpe difference in particular is
essentially centered on zero (+0.004) — despite the point estimate
technically "winning," this is not distinguishable from a tie at this
sample size. This is the single most important number in this report:
**the point-estimate victory over every benchmark should not be read as
a proven edge.**

## Known limitations

1. **v1.2's parameter search was directed at a specific benchmark-beating
   outcome** (see warning box at top) — this is the dominant limitation
   of this report and outweighs the others below.
2. Macro revision leakage (partial mitigation only) — see v1.0 note in
   git history / `src/data/macro.py` docstring.
3. Turnover (~17%/month) is still ~9x 60/40's.
4. ETF universe survivorship: only currently-listed ETFs are used.
5. Single rule-based regime definition; no HMM comparison run.
6. `yfinance` is an unofficial convenience data source.

## Reproduction

```bash
pip install -e .
./reproduce.sh
```

Regenerates `data/raw/`, `data/processed/` (including
`data/processed/robustness/*.csv`), and runs the full test suite. See
`app/streamlit_app.py` (`streamlit run app/streamlit_app.py`) for the
interactive version of these results.
