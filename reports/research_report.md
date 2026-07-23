# Regime-Aware Multi-Asset Portfolio — Research Report

*Generated from a live run of `./reproduce.sh` on 2026-07-23. Regenerate
after any methodology change — see docs/research_plan.md for the "stop
tuning" rule governing what counts as a legitimate re-run.*

## Executive Summary

**Question**: do conditional asset returns differ meaningfully across
growth/inflation regimes, and can a regime-aware allocation improve
risk-adjusted or downside risk versus static benchmarks after costs?

**Method**: a rule-based four-quadrant regime classifier (growth/inflation
trend vs. trailing 6-month average) combined with 12-1 momentum and
inverse-volatility weighting, capped at 35% per asset, vol-targeted at 10%
annualized with a VIX-stress de-risking override, rebalanced monthly with a
one-period execution lag and 5 bps one-way transaction costs.

**Headline out-of-sample result (2008-01 to 2026-07, net of costs)**:

| | CAGR | Sharpe | Max Drawdown |
|---|---|---|---|
| Regime-Aware Strategy | 5.91% | 0.76 | -18.0% |
| Buy & Hold SPY | 11.78% | 0.75 | -46.3% |
| 60/40 | 8.40% | 0.87 | -27.6% |
| Equal Weight | 7.06% | 0.66 | -31.2% |
| Risk Parity (simplified) | 5.76% | 0.72 | -18.7% |

**Conclusion vs. pre-registered criteria** (docs/research_plan.md): the
primary success criterion (max drawdown ≥15% better than 60/40 *and*
cost-adjusted Sharpe not worse than 60/40) is **not met** — drawdown
improved by ~35% relative (-18.0% vs -27.6%, comfortably clearing the bar)
but Sharpe (0.76) is below 60/40's (0.87). The strategy behaves like a
lower-volatility, lower-drawdown sleeve rather than a Sharpe improvement.

The bootstrap confidence interval on the drawdown improvement versus 60/40
is **-6.3% to +22.9%** at 90% confidence — it crosses zero, so despite the
point estimate looking favorable, the sample cannot rule out that the
apparent drawdown improvement is not statistically distinguishable from
noise at this sample size. This is reported as a stability finding, not
smoothed over.

## Hypothesis-by-hypothesis read

- **H1 (conditional differences)**: supported directionally — the regime x
  asset heatmap in the dashboard shows visibly different mean forward
  returns by regime, consistent with growth/inflation state mattering for
  asset behavior. Not yet backed by a formal significance test per asset;
  flagged as a next step rather than claimed here.
- **H2 (risk improvement)**: partially supported. Max drawdown improves
  materially (point estimate) but the improvement's confidence interval
  crosses zero (see above) — **credibility: medium**, not high, per the
  handbook's tiering in section 7.3.
- **H3 (momentum complementarity)**: the ablation ladder shows adding the
  momentum filter (A2 → A3) raises CAGR (5.77% → 7.80%) and Sharpe (0.60 →
  0.77) but *worsens* max drawdown (-18.1% → -21.2%) before VIX scaling is
  added back (A3 → A4 recovers drawdown to -18.0%). So momentum's benefit
  in this sample is return enhancement, and it is the VIX stress override
  — not momentum — doing the drawdown control. This is the opposite of
  what H3 predicted (that momentum specifically would cushion regime
  transitions); reported as a rejected hypothesis, not reframed after the
  fact.
- **H4 (cost robustness)**: supported. Sharpe declines from 0.80 (0 bps) to
  0.62 (20 bps) — a real but gradual decay, not a cliff. Conclusions do not
  reverse across the 0-20 bps range. Average monthly turnover is ~56%,
  which is high enough that cost assumptions matter and should be treated
  as a modeling risk, not a footnote.

## Walk-forward

| Window | CAGR | Sharpe | Max Drawdown |
|---|---|---|---|
| Development (2008-2015) | 3.99% | 0.61 | -8.6% |
| Validation (2016-2019) | 2.16% | 0.24 | -18.0% |
| Final test (2020-2026) | 10.48% | 1.26 | -9.1% |

The validation window (2016-2019, the calm pre-COVID grind-up period) is
the weakest for this strategy — a low-momentum, low-regime-dispersion
regime is exactly where a regime/momentum-based approach should be
expected to add the least. The final test window looks strong, but it
includes 2020 and 2022 — both regime-transition-heavy periods that favor
this strategy's design by construction, so this should not be read as
proof of forward robustness on its own.

## Known limitations

1. **Macro revision leakage (partial mitigation only)**: features use
   today's *revised* FRED values shifted back by one month
   (`src/data/macro.py`), not true ALFRED point-in-time vintages. CPI and
   industrial production get revised after first release; this could
   overstate how "available" the signal actually was historically. ALFRED
   vintage mode exists (`--vintage`, needs `FRED_API_KEY`) but has not been
   run for this report.
2. **Turnover is high** (~56%/month average) relative to what a
   practitioner would likely tolerate; the 5-20 bps cost sensitivity
   captures execution cost but not market impact at scale.
3. **ETF universe survivorship**: only currently-listed ETFs are used; no
   claim is made about assets that existed and were delisted.
4. **Single rule-based regime definition**: no HMM/probabilistic regime
   comparison has been run (planned as a stretch extension per
   docs/research_plan.md appendix D equivalent).
5. **`yfinance` is an unofficial convenience data source**, not a paid
   vendor feed; price data may differ slightly from a professional source.

## Reproduction

```bash
pip install -e .
./reproduce.sh
```

Regenerates `data/raw/`, `data/processed/` (including
`data/processed/robustness/*.csv`), and runs the full test suite. See
`app/streamlit_app.py` (`streamlit run app/streamlit_app.py`) for the
interactive version of these results.
