import type { Metadata } from "next";
import snapshot from "../../public/research-data.json";

export const metadata: Metadata = {
  title: "Full Research Report · Regime-Aware Portfolio",
  description: "Complete methodology, hypothesis readout, robustness evidence, limitations, and reproduction notes.",
};

const performance = [
  ["Regime-Aware Strategy","7.47%","0.77","−14.76%"],
  ["Buy & Hold SPY","11.24%","0.68","−46.32%"],
  ["60/40","8.22%","0.74","−27.56%"],
  ["Equal Weight","7.00%","0.57","−31.17%"],
  ["Risk Parity (simplified)","5.88%","0.60","−18.65%"],
];
const windows = [
  ["2008–2015","6.11%","0.78","−12.79%"],
  ["2016–2019","4.52%","0.41","−14.76%"],
  ["2020–2026","11.05%","1.02","−8.46%"],
];
const ablation = [
  ["A1","Inverse volatility","5.88%","0.60","−18.65%","0.077"],
  ["A2","+ Conditional regime","9.59%","0.77","−19.23%","0.606"],
  ["A3","+ Momentum","9.74%","0.77","−18.54%","0.608"],
  ["A4","+ VIX scaling","7.47%","0.77","−14.76%","0.551"],
];
const transitions = [
  ["1 month","73","0.71%","0.85%","+0.14%","54.79%","[−0.24%, 0.51%]"],
  ["3 months","71","2.93%","3.12%","+0.18%","53.52%","[−0.52%, 0.87%]"],
  ["6 months","70","5.65%","5.91%","+0.26%","57.14%","[−0.76%, 1.25%]"],
];
const run = snapshot.metadata;
const sourceCommit = snapshot.source_commit.slice(0, 8);
const bootstrap = snapshot.robustness.bootstrap;
const ciRows = bootstrap.filter((row) => String(row.metric).includes("vs 60/40"));

function DataTable({head, rows, firstHighlight=false}:{head:string[],rows:string[][],firstHighlight?:boolean}) {
  return <div className="report-table-wrap"><table className="report-table"><thead><tr>{head.map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{rows.map((row,i)=><tr key={row.join()} className={firstHighlight&&i===0?"report-highlight":""}>{row.map((x,j)=><td key={`${j}-${x}`}>{x}</td>)}</tr>)}</tbody></table></div>;
}

export default function ReportPage() {
  return <main className="report-page">
    <header className="report-topbar">
      <a className="brand" href="/">RA<span>·</span>01</a>
      <span>Research report · July 2026</span>
      <a href="/">← Executive view</a>
    </header>

    <section className="report-cover">
      <div className="report-kicker">Independent quantitative research / Report 01</div>
      <h1>Regime-Aware<br/><em>Multi-Asset Portfolio</em></h1>
      <p className="report-deck">Can transparent macro regimes improve downside risk without sacrificing risk-adjusted return after realistic costs?</p>
      <div className="report-meta">
        <div><span>Evaluation</span><strong>Jan 2008 — Jun 2026</strong></div>
        <div><span>Universe</span><strong>11 liquid ETFs</strong></div>
        <div><span>Frequency</span><strong>Monthly</strong></div>
        <div><span>Market data</span><strong>Through 23 Jul 2026</strong></div>
      </div>
    </section>
    <div className="audit-strip">
      <span>Research snapshot</span>
      <div><small>Data through</small><b>{run.last_market_observation}</b></div>
      <div><small>Signal month</small><b>{run.last_completed_month}</b></div>
      <div><small>Source commit</small><b>{sourceCommit}</b></div>
      <div><small>Schema</small><b>v{snapshot.schema_version}</b></div>
      <a href="/research-data.json" download>Download JSON ↓</a>
    </div>

    <div className="report-layout">
      <aside className="report-toc">
        <span>Contents</span>
        <a href="#summary">01 · Executive summary</a>
        <a href="#hypotheses">02 · Hypothesis readout</a>
        <a href="#windows">03 · Walk-forward windows</a>
        <a href="#ablation">04 · Ablation ladder</a>
        <a href="#transitions">05 · Transition study</a>
        <a href="#prospective">06 · Prospective record</a>
        <a href="#limitations">07 · Known limitations</a>
        <a href="#reproduction">08 · Reproduction</a>
      </aside>

      <article className="report-body">
        <section id="summary">
          <div className="report-section-label">01 / Executive summary</div>
          <h2>A drawdown-control result—not a victory lap.</h2>
          <div className="report-question">
            <span>Research question</span>
            <p>Do conditional asset returns differ across macro growth/inflation regimes, and can a regime-aware allocation improve risk-adjusted return or downside risk after transaction costs?</p>
          </div>
          <div className="method-facts">
            <div><b>Regime</b><p>Rule-based four-quadrant growth × inflation classification.</p></div>
            <div><b>Signals</b><p>12–1 momentum, inverse volatility, VIX stress scaling.</p></div>
            <div><b>Constraints</b><p>35% asset cap and 10% portfolio volatility target.</p></div>
            <div><b>Execution</b><p>One-period lag with 5 bps one-way transaction costs.</p></div>
          </div>
          <DataTable head={["Portfolio","CAGR","Sharpe","Max drawdown"]} rows={performance} firstHighlight/>
          <div className="report-figure">
            <div className="figure-head"><span>Figure 1</span><b>Historical maximum drawdown</b><small>Less negative is better</small></div>
            <div className="drawdown-bars">
              {snapshot.performance.map((row) => <div key={row.portfolio}><span>{row.portfolio}</span><i style={{width:`${Math.abs(Number(row["Max Drawdown"]))*100}%`}}></i><b>{(Number(row["Max Drawdown"])*100).toFixed(1)}%</b></div>)}
            </div>
          </div>
          <p className="report-copy">Sharpe is the annualized arithmetic mean of monthly portfolio return minus monthly BIL return, divided by the standard deviation of that monthly excess return.</p>
          <div className="report-callout success">
            <span>Primary criterion</span>
            <strong>Met at the point-estimate level</strong>
            <p>Maximum drawdown improved by 46.4% relative to 60/40, clearing the pre-registered 15% threshold while Sharpe remained no worse.</p>
          </div>
          <div className="report-callout caution">
            <span>Statistical confidence</span>
            <strong>Inconclusive</strong>
            <p>The paired 90% interval for drawdown improvement is −2.8% to +20.5%; the Sharpe difference interval is −0.35 to +0.43. Both cross zero.</p>
          </div>
          <div className="report-figure">
            <div className="figure-head"><span>Figure 2</span><b>Paired 90% bootstrap intervals</b><small>Center line marks zero</small></div>
            <div className="forest-plot">
              {ciRows.map((row) => {
                const low=Number(row.ci_low), high=Number(row.ci_high), point=Number(row.point_estimate);
                const scale=(x:number)=>((x+0.4)/0.85)*100;
                return <div key={row.metric}><span>{String(row.metric).replace(" (diff)","")}</span><div><i style={{left:`${scale(low)}%`,width:`${scale(high)-scale(low)}%`}}></i><b style={{left:`${scale(point)}%`}}></b><em></em></div><small>[{low.toFixed(2)}, {high.toFixed(2)}]</small></div>;
              })}
            </div>
          </div>
        </section>

        <section id="hypotheses">
          <div className="report-section-label">02 / Hypothesis readout</div>
          <h2>Four claims, four honest answers.</h2>
          <div className="hypothesis-list">
            <div><span>H1</span><div><h3>Conditional differences</h3><p>Directionally visible in the regime-by-asset forward-return heatmap. Formal per-asset significance tests remain a next step, so no statistical claim is made.</p></div><b className="status amber">Directional</b></div>
            <div><span>H2</span><div><h3>Risk improvement</h3><p>Supported at the point-estimate level. Paired confidence intervals cross zero, leaving confidence medium rather than high.</p></div><b className="status green">Supported*</b></div>
            <div><span>H3</span><div><h3>Momentum cushions transitions</h3><p>Across 73 one-month transition events, adding momentum changed mean post-transition return by +0.14%; the 90% interval of −0.24% to +0.51% is inconclusive.</p></div><b className="status gray">Inconclusive</b></div>
            <div><span>H4</span><div><h3>Survives costs</h3><p>Sharpe declines from 0.82 at zero cost to 0.65 at 20 bps. The decay is material but gradual rather than catastrophic.</p></div><b className="status green">Supported</b></div>
          </div>
          <p className="footnote">* Point estimate only; not statistically established.</p>
        </section>

        <section id="windows">
          <div className="report-section-label">03 / Walk-forward windows</div>
          <h2>Performance is not uniform through time.</h2>
          <DataTable head={["Historical slice","CAGR","Sharpe","Max drawdown"]} rows={windows}/>
          <div className="report-figure">
            <div className="figure-head"><span>Figure 3</span><b>Walk-forward Sharpe by historical slice</b><small>Not pristine OOS</small></div>
            <div className="window-bars">
              {snapshot.robustness.walk_forward.map((row) => <div key={row.window}><span>{String(row.window).replaceAll("-01-01","").replaceAll("-12-31","").replace("_to_"," — ").slice(0,22)}</span><i style={{width:`${Number(row.Sharpe)*72}%`}}></i><b>{Number(row.Sharpe).toFixed(2)}</b></div>)}
            </div>
          </div>
          <p className="report-copy">The 2016–2019 slice is the weakest, with a Sharpe of 0.41. The post-2020 slice is strongest. Because all windows were viewed during development, these are historical holdout-style slices—not pristine out-of-sample evidence.</p>
        </section>

        <section id="ablation">
          <div className="report-section-label">04 / Ablation ladder</div>
          <h2>Each layer changes a different risk dimension.</h2>
          <DataTable head={["Stage","Component","CAGR","Sharpe","Max DD","Monthly turnover"]} rows={ablation}/>
          <div className="report-insight"><span>Readout</span><p>Regime tilts contribute most of the return increase. Momentum adds a small incremental lift. VIX scaling gives back return but produces the best drawdown—consistent with a defensive overlay rather than an alpha engine.</p></div>
        </section>

        <section id="transitions">
          <div className="report-section-label">05 / Regime-transition event study</div>
          <h2>Momentum helps on average, but not reliably.</h2>
          <p className="report-copy">An event is a month-end where the valid regime first differs from the prior month. Because weights execute with a one-period lag, each event window starts strictly in the following month. A3 (+ momentum) is compared with A2 (regime score without momentum).</p>
          <DataTable head={["Horizon","Events","A2 return","A3 return","Difference","Win rate","90% CI"]} rows={transitions}/>
          <div className="report-figure">
            <div className="figure-head"><span>Figure 4</span><b>Momentum difference after regime changes</b><small>90% event-bootstrap interval</small></div>
            <div className="transition-plot">
              {snapshot.robustness.transitions.map((row) => {
                const low=Number(row.ci_low), high=Number(row.ci_high), point=Number(row.momentum_mean_difference);
                const scale=(x:number)=>((x+0.013)/0.027)*100;
                return <div key={row.horizon_months}><span>{row.horizon_months} month{Number(row.horizon_months)>1?"s":""}</span><div><i style={{left:`${scale(low)}%`,width:`${scale(high)-scale(low)}%`}}></i><b style={{left:`${scale(point)}%`}}></b><em></em></div><small>{(point*100).toFixed(2)}%</small></div>;
              })}
            </div>
          </div>
          <p className="report-copy">Positive point estimates appear at every horizon, but every confidence interval crosses zero. The direct test does not establish momentum as a reliable transition cushion.</p>
        </section>

        <section id="prospective">
          <div className="report-section-label">06 / Prospective paper portfolio</div>
          <h2>A forward record that cannot quietly rewrite itself.</h2>
          <div className="ledger-card">
            <div><span>First recorded</span><strong>24 Jul 2026</strong></div>
            <div><span>Signal month</span><strong>Jun 2026</strong></div>
            <div><span>Regime</span><strong>Reflation</strong></div>
            <div><span>Canonical signals</span><strong>1</strong></div>
          </div>
          <p className="report-copy">The first snapshot for each signal month is canonical. If configuration, source data, regime, or weights later change, a revision is appended rather than overwriting the original. Historical backtests remain separate from the prospective ledger.</p>
        </section>

        <section id="limitations">
          <div className="report-section-label">07 / Known limitations</div>
          <h2>The boundary of the claim matters.</h2>
          <ol className="limitations-list">
            <li><span>01</span><p>Default macro data uses today&apos;s revised FRED values with an approximate one-month lag. ALFRED initial releases are supported but should be run before claiming complete point-in-time reconstruction.</p></li>
            <li><span>02</span><p><code>yfinance</code> is an unofficial convenience source and is not institutional-grade market data.</p></li>
            <li><span>03</span><p>The ETF universe contains currently listed instruments and therefore retains survivorship and inception-date limitations.</p></li>
            <li><span>04</span><p>Monthly turnover is material. Explicit transaction costs are included; institutional market impact is not.</p></li>
            <li><span>05</span><p>The four-state rule is one transparent specification, not proof that four regimes are uniquely correct.</p></li>
          </ol>
        </section>

        <section id="reproduction">
          <div className="report-section-label">08 / Reproduction</div>
          <h2>One command, end to end.</h2>
          <div className="code-panel"><code>pip install -e .</code><code>./reproduce.sh</code></div>
          <p className="report-copy">The pipeline downloads market and macro data, builds point-in-time-aligned features, runs the backtest and robustness suite, records the paper signal, generates this report, and executes 32 automated tests.</p>
          <div className="report-end">
            <span>End of report</span>
            <h3>Evidence over certainty.</h3>
            <div><a href="/">Return to executive view</a><a href="https://github.com/Wanggagagagagaga/regime-aware-portfolio" target="_blank" rel="noreferrer">Inspect the source ↗</a></div>
          </div>
        </section>
      </article>
    </div>
  </main>;
}
