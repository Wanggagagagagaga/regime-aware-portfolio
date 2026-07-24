"use client";

import { useEffect, useRef, useState } from "react";

const BASE = import.meta.env.BASE_URL;
const navSeries = {
  "Regime-Aware": [0.973,0.918,0.964,1.08,1.15,1.139,1.317,1.516,1.587,1.563,1.955,1.745,2.008,2.394,2.61,2.551,2.796,3.21,3.852],
  "60/40": [0.977,0.767,0.912,1.062,1.163,1.286,1.436,1.619,1.619,1.794,2.068,2.076,2.439,2.763,3.084,2.817,3.157,3.634,4.097],
  "SPY": [0.94,0.58,0.77,0.94,0.98,1.142,1.386,1.582,1.568,1.881,2.376,2.319,2.816,3.3,4.065,3.732,4.501,5.682,6.609],
};
const years = Array.from({length: 19}, (_, i) => 2008 + i);

const metrics = [
  { label: "Net CAGR", value: "7.47%", note: "vs 8.22% · 60/40" },
  { label: "BIL-excess Sharpe", value: "0.77", note: "vs 0.74 · 60/40" },
  { label: "Maximum drawdown", value: "−14.8%", note: "vs −27.6% · 60/40", good: true },
  { label: "Annualized volatility", value: "8.11%", note: "vs 9.66% · 60/40" },
];

const benchmarks = [
  ["Regime-Aware", "7.47%", "0.77", "−14.8%"],
  ["Buy & Hold SPY", "11.24%", "0.68", "−46.3%"],
  ["60/40", "8.22%", "0.74", "−27.6%"],
  ["Equal Weight", "7.00%", "0.57", "−31.2%"],
  ["Risk Parity", "5.88%", "0.60", "−18.7%"],
];

const allocation = [
  ["BIL · T-bills", 31.1, "cash"],
  ["DBC · Commodities", 19.2, "commodity"],
  ["QQQ · US growth", 16.3, "equity"],
  ["IWM · US small cap", 13.9, "equity"],
  ["EEM · Emerging markets", 7.5, "equity"],
  ["SPY · US equity", 7.4, "equity"],
  ["GLD · Gold", 4.6, "commodity"],
];

function NavChart({ comparison }: { comparison: "60/40" | "SPY" }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ratio = window.devicePixelRatio || 1;
    const w = canvas.clientWidth, h = canvas.clientHeight;
    canvas.width = w * ratio; canvas.height = h * ratio;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.scale(ratio, ratio);
    ctx.clearRect(0, 0, w, h);
    const pad = { l: 42, r: 16, t: 18, b: 30 };
    const selected = [navSeries["Regime-Aware"], navSeries[comparison]];
    const max = Math.max(...selected.flat()) * 1.08;
    ctx.strokeStyle = "#d8d8d2"; ctx.lineWidth = 1;
    [1,2,3,4,5,6].filter(v => v <= max).forEach(v => {
      const y = pad.t + (h-pad.t-pad.b) * (1-v/max);
      ctx.beginPath(); ctx.moveTo(pad.l,y); ctx.lineTo(w-pad.r,y); ctx.stroke();
      ctx.fillStyle="#77776f"; ctx.font="11px ui-monospace"; ctx.fillText(`${v}×`,8,y+4);
    });
    selected.forEach((series, si) => {
      ctx.strokeStyle = si === 0 ? "#166b4f" : "#b4a58d";
      ctx.lineWidth = si === 0 ? 3 : 2;
      ctx.beginPath();
      series.forEach((v,i) => {
        const x=pad.l+(w-pad.l-pad.r)*i/(series.length-1);
        const y=pad.t+(h-pad.t-pad.b)*(1-v/max);
        i ? ctx.lineTo(x,y) : ctx.moveTo(x,y);
      });
      ctx.stroke();
    });
    ctx.fillStyle="#77776f"; ctx.font="11px ui-monospace";
    [0,6,12,18].forEach(i => ctx.fillText(String(years[i]),pad.l+(w-pad.l-pad.r)*i/18-13,h-7));
  }, [comparison]);
  return <canvas ref={ref} className="nav-canvas" aria-label={`Growth of one dollar, Regime-Aware versus ${comparison}`} />;
}

export default function Home() {
  const [comparison, setComparison] = useState<"60/40" | "SPY">("60/40");
  return (
    <main>
      <nav className="topbar">
        <a className="brand" href="#top">RA<span>·</span>01</a>
        <div className="navlinks">
          <a href="#evidence">Evidence</a>
          <a href="#portfolio">Portfolio</a>
          <a href="#robustness">Robustness</a>
          <a href="#method">Method</a>
        </div>
        <div className="top-actions">
          <a className="github-link" href="https://github.com/Wanggagagagagaga/regime-aware-portfolio" target="_blank" rel="noreferrer">View source ↗</a>
          <div className="lang-switch"><b>EN</b><span>/</span><a href={`${BASE}zh/`}>中文</a></div>
        </div>
      </nav>

      <section className="hero" id="top">
        <div className="eyebrow"><span>Independent research</span><span>2008–2026</span><span>Monthly rebalanced</span></div>
        <div className="hero-grid">
          <div>
            <h1>Risk-aware allocation,<br/><em>without hiding the caveats.</em></h1>
            <p className="lede">A reproducible multi-asset research system that combines macro regimes, momentum, inverse volatility, and explicit execution costs across 11 liquid ETFs.</p>
            <div className="hero-actions">
              <a className="primary" href="#evidence">Explore the evidence ↓</a>
              <a className="secondary" href={`${BASE}report/`}>Read the full report</a>
            </div>
          </div>
          <aside className="thesis-card">
            <span className="card-label">Research conclusion</span>
            <p>The strategy cut historical drawdown by <strong>46%</strong> relative to 60/40 while preserving a comparable Sharpe ratio.</p>
            <div className="verdict"><span></span> Directionally encouraging</div>
            <small>Bootstrap intervals cross zero. The economic result is real in-sample; statistical superiority is not established.</small>
          </aside>
        </div>
        <div className="metric-strip">
          {metrics.map(m => <div className="metric" key={m.label}><span>{m.label}</span><strong className={m.good ? "good" : ""}>{m.value}</strong><small>{m.note}</small></div>)}
        </div>
      </section>

      <section className="section" id="evidence">
        <div className="section-head">
          <div><span className="section-no">01 / Evidence</span><h2>What the backtest actually says</h2></div>
          <p>Net of 5 bps one-way transaction costs. Growth of $1 uses annual snapshots from the complete monthly series.</p>
        </div>
        <div className="chart-card">
          <div className="chart-toolbar">
            <div><span className="legend strategy"></span>Regime-Aware <span className="legend benchmark"></span>{comparison}</div>
            <div className="segmented">
              {(["60/40","SPY"] as const).map(x => <button key={x} onClick={() => setComparison(x)} className={comparison===x ? "active" : ""}>{x}</button>)}
            </div>
          </div>
          <NavChart comparison={comparison}/>
        </div>
        <div className="table-wrap">
          <table><thead><tr><th>Portfolio</th><th>CAGR</th><th>Sharpe</th><th>Max drawdown</th></tr></thead>
          <tbody>{benchmarks.map((row,i)=><tr key={row[0]} className={i===0 ? "highlight":""}>{row.map((cell,j)=><td key={cell}>{j===0 && i===0 && <span className="dot"></span>}{cell}</td>)}</tr>)}</tbody></table>
        </div>
      </section>

      <section className="section split" id="portfolio">
        <div>
          <span className="section-no">02 / Portfolio</span>
          <h2>Latest locked allocation</h2>
          <p className="intro">The June 2026 signal identifies <strong>Reflation</strong>: growth accelerating while inflation remains elevated. The model holds a meaningful T-bill reserve while tilting toward commodities and diversified equities.</p>
          <div className="allocation">
            {allocation.map(([name,value,type])=><div className="alloc-row" key={name}><div><span>{name}</span><b>{value}%</b></div><div className="track"><i className={String(type)} style={{width:`${Number(value)*2.7}%`}}></i></div></div>)}
          </div>
        </div>
        <div className="regime-panel">
          <span className="card-label">Macro regime map</span>
          <div className="quadrants">
            <div><b>Goldilocks</b><span>39 months</span><small>Growth ↑ · Inflation ↓</small></div>
            <div className="active-q"><b>Reflation</b><span>55 months</span><small>Growth ↑ · Inflation ↑</small></div>
            <div><b>Slowdown</b><span>70 months</span><small>Growth ↓ · Inflation ↓</small></div>
            <div><b>Stagflation</b><span>58 months</span><small>Growth ↓ · Inflation ↑</small></div>
          </div>
          <p className="panel-note">Regimes use release-lagged macro observations. Revised FRED histories remain a documented limitation; optional ALFRED initial-release mode is supported.</p>
        </div>
      </section>

      <section className="section" id="robustness">
        <div className="section-head">
          <div><span className="section-no">03 / Robustness</span><h2>Designed to survive scrutiny</h2></div>
          <p>The project tests costs, component contribution, regime transitions, rolling windows, and paired bootstrap uncertainty.</p>
        </div>
        <div className="robust-grid">
          <article><span className="tag">COSTS</span><h3>Still positive at 20 bps</h3><div className="cost-bars">{[["0",7.82],["5",7.47],["10",7.11],["20",6.41]].map(x=><div key={x[0]}><span>{x[0]} bps</span><i style={{height:`${Number(x[1])*12}px`}}></i><b>{x[1]}%</b></div>)}</div><p>CAGR declines gradually rather than collapsing under a fourfold cost assumption.</p></article>
          <article><span className="tag">ABLATION</span><h3>Each layer has a job</h3><ul className="steps"><li><b>A1</b><span>Inverse volatility</span><em>−18.7% DD</em></li><li><b>A2</b><span>+ regime tilts</span><em>9.59% CAGR</em></li><li><b>A3</b><span>+ momentum</span><em>0.77 Sharpe</em></li><li><b>A4</b><span>+ VIX scaling</span><em>−14.8% DD</em></li></ul></article>
          <article className="honesty"><span className="tag">UNCERTAINTY</span><h3>The uncomfortable result is included</h3><p className="big-quote">“Point estimates pass. Confidence intervals do not.”</p><p>The Sharpe difference versus 60/40 is +0.04, with a paired 90% bootstrap interval of −0.35 to +0.43. That is evidence of uncertainty—not a reason to delete the experiment.</p></article>
        </div>
      </section>

      <section className="section method" id="method">
        <div><span className="section-no">04 / Method</span><h2>Reproducibility over spectacle</h2></div>
        <div className="method-grid">
          {[["01","Observe","Daily prices and release-lagged macro series."],["02","Classify","Growth × inflation into four economic regimes."],["03","Allocate","Conditional priors, momentum, inverse volatility."],["04","Execute","One-period lag, monthly rebalance, explicit costs."],["05","Challenge","Ablation, bootstrap, walk-forward, transition study."],["06","Record","Append-only prospective signal ledger."]].map(x=><div key={x[0]}><span>{x[0]}</span><h3>{x[1]}</h3><p>{x[2]}</p></div>)}
        </div>
        <div className="limitations"><strong>Known limitations</strong><span>Historical—not untouched out-of-sample</span><span>Macro revisions may remain in default FRED data</span><span>ETFs introduce survivorship and inception constraints</span><span>No claim of statistical superiority</span></div>
      </section>

      <footer>
        <div><span className="brand">RA<span>·</span>01</span><p>Regime-Aware Multi-Asset Portfolio Research System</p></div>
        <div><p>Built as an auditable research artifact, not investment advice.</p><a href="https://github.com/Wanggagagagagaga/regime-aware-portfolio" target="_blank" rel="noreferrer">Source & methodology ↗</a></div>
      </footer>
    </main>
  );
}
