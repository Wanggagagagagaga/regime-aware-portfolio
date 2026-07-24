import { ReactNode, useLayoutEffect, useRef } from "react";

const T: Record<string, string> = {
  "Evidence":"研究证据","Portfolio":"组合","Robustness":"稳健性","Method":"方法","View source ↗":"查看源码 ↗",
  "Independent research":"独立研究","Monthly rebalanced":"月度再平衡",
  "Risk-aware allocation,":"风险感知的资产配置，","without hiding the caveats.":"不回避研究局限。",
  "A reproducible multi-asset research system that combines macro regimes, momentum, inverse volatility, and explicit execution costs across 11 liquid ETFs.":"一个可复现的多资产研究系统：在 11 只高流动性 ETF 上结合宏观状态、动量、逆波动率与明确交易成本。",
  "Explore the evidence ↓":"查看研究证据 ↓","Read the full report":"阅读完整报告","Research conclusion":"研究结论",
  "The strategy cut historical drawdown by ":"相较 60/40，策略将历史回撤降低了 "," relative to 60/40 while preserving a comparable Sharpe ratio.":"，同时保持了相近的夏普比率。",
  " Directionally encouraging":" 方向性证据积极",
  "Bootstrap intervals cross zero. The economic result is real in-sample; statistical superiority is not established.":"Bootstrap 置信区间跨越零点。样本内经济效果真实存在，但尚未证明统计显著的优越性。",
  "Net CAGR":"净复合年增长率","BIL-excess Sharpe":"相对 BIL 超额夏普","Maximum drawdown":"最大回撤","Annualized volatility":"年化波动率",
  "01 / Evidence":"01 / 研究证据","What the backtest actually says":"回测真正说明了什么",
  "Net of 5 bps one-way transaction costs. Growth of $1 uses annual snapshots from the complete monthly series.":"已扣除单边 5 个基点交易成本。1 美元增长曲线取自完整月度序列的年度快照。",
  "Portfolio":"组合","Max drawdown":"最大回撤","Regime-Aware":"宏观状态策略","Buy & Hold SPY":"买入持有 SPY","Equal Weight":"等权组合","Risk Parity":"风险平价",
  "02 / Portfolio":"02 / 组合","Latest locked allocation":"最新锁定配置",
  "The June 2026 signal identifies ":"2026 年 6 月信号识别为","Reflation":"再通胀",
  ": growth accelerating while inflation remains elevated. The model holds a meaningful T-bill reserve while tilting toward commodities and diversified equities.":"：增长加速，同时通胀仍处高位。模型保留较高的短期国债仓位，并偏向大宗商品及多元化股票。",
  "Macro regime map":"宏观状态图","Goldilocks":"金发姑娘","Slowdown":"增长放缓","Stagflation":"滞胀"," months":" 个月",
  "Growth ↑ · Inflation ↓":"增长 ↑ · 通胀 ↓","Growth ↑ · Inflation ↑":"增长 ↑ · 通胀 ↑","Growth ↓ · Inflation ↓":"增长 ↓ · 通胀 ↓","Growth ↓ · Inflation ↑":"增长 ↓ · 通胀 ↑",
  "Regimes use release-lagged macro observations. Revised FRED histories remain a documented limitation; optional ALFRED initial-release mode is supported.":"宏观状态使用按发布日期滞后处理的数据。FRED 修订后历史值仍是已知局限；系统同时支持可选的 ALFRED 首次发布数据模式。",
  "03 / Robustness":"03 / 稳健性","Designed to survive scrutiny":"经得起审视的设计",
  "The project tests costs, component contribution, regime transitions, rolling windows, and paired bootstrap uncertainty.":"项目检验交易成本、组件贡献、状态切换、滚动窗口以及配对 Bootstrap 不确定性。",
  "Still positive at 20 bps":"成本升至 20 基点仍为正","Each layer has a job":"每一层都有明确作用","The uncomfortable result is included":"不回避令人不舒服的结果",
  "“Point estimates pass. Confidence intervals do not.”":"“点估计通过，置信区间没有。”",
  "CAGR declines gradually rather than collapsing under a fourfold cost assumption.":"成本假设提高四倍后，复合年增长率逐步下降，而非突然崩塌。",
  "Inverse volatility":"逆波动率","+ regime tilts":"+ 状态倾斜","+ momentum":"+ 动量","+ VIX scaling":"+ VIX 缩放",
  "The Sharpe difference versus 60/40 is +0.04, with a paired 90% bootstrap interval of −0.35 to +0.43. That is evidence of uncertainty—not a reason to delete the experiment.":"相对 60/40 的夏普差为 +0.04，配对 90% Bootstrap 区间为 −0.35 至 +0.43。这是不确定性的证据，而不是删除实验的理由。",
  "04 / Method":"04 / 方法","Reproducibility over spectacle":"可复现性胜过表面效果","Observe":"观察","Classify":"分类","Allocate":"配置","Execute":"执行","Challenge":"检验","Record":"记录",
  "Daily prices and release-lagged macro series.":"日度价格与按发布日期滞后的宏观序列。","Growth × inflation into four economic regimes.":"依据增长 × 通胀划分四种经济状态。",
  "Conditional priors, momentum, inverse volatility.":"条件先验、动量与逆波动率。","One-period lag, monthly rebalance, explicit costs.":"信号滞后一期、月度再平衡、明确计入成本。",
  "Ablation, bootstrap, walk-forward, transition study.":"消融、Bootstrap、滚动窗口与状态切换研究。","Append-only prospective signal ledger.":"仅追加、不覆盖的前瞻信号账本。",
  "Known limitations":"已知局限","Historical—not untouched out-of-sample":"历史研究，并非未触碰的样本外检验","Macro revisions may remain in default FRED data":"默认 FRED 数据可能包含宏观数据修订",
  "ETFs introduce survivorship and inception constraints":"ETF 带来幸存者偏差与成立日期限制","No claim of statistical superiority":"不宣称统计上的优越性",
  "Regime-Aware Multi-Asset Portfolio Research System":"宏观状态感知多资产组合研究系统","Built as an auditable research artifact, not investment advice.":"这是可审计的研究成果，不构成投资建议。","Source & methodology ↗":"源码与方法 ↗",
  "Research report · July 2026":"研究报告 · 2026 年 7 月","← Executive view":"← 返回概要","Independent quantitative research / Report 01":"独立量化研究 / 报告 01",
  "Regime-Aware":"宏观状态感知","Multi-Asset Portfolio":"多资产组合",
  "Can transparent macro regimes improve downside risk without sacrificing risk-adjusted return after realistic costs?":"在计入现实成本后，透明的宏观状态规则能否在不牺牲风险调整收益的前提下降低下行风险？",
  "Evaluation":"评估区间","Universe":"资产池","Frequency":"频率","Market data":"市场数据","11 liquid ETFs":"11 只高流动性 ETF","Monthly":"月度","Through 23 Jul 2026":"截至 2026 年 7 月 23 日",
  "Research snapshot":"研究快照","Data through":"数据截至","Signal month":"信号月份","Source commit":"源码提交","Schema":"数据版本","Download JSON ↓":"下载 JSON ↓",
  "Contents":"目录","01 · Executive summary":"01 · 执行摘要","02 · Hypothesis readout":"02 · 假设检验","03 · Walk-forward windows":"03 · 滚动窗口","04 · Ablation ladder":"04 · 消融阶梯",
  "05 · Transition study":"05 · 状态切换研究","06 · Prospective record":"06 · 前瞻记录","07 · Known limitations":"07 · 已知局限","08 · Reproduction":"08 · 复现方法",
  "01 / Executive summary":"01 / 执行摘要","A drawdown-control result—not a victory lap.":"这是回撤控制结果，不是胜利宣言。",
  "Research question":"研究问题","Do conditional asset returns differ across macro growth/inflation regimes, and can a regime-aware allocation improve risk-adjusted return or downside risk after transaction costs?":"不同增长/通胀状态下的资产条件收益是否存在差异？计入交易成本后，状态感知配置能否改善风险调整收益或下行风险？",
  "Regime":"宏观状态","Signals":"信号","Constraints":"约束","Execution":"执行","Rule-based four-quadrant growth × inflation classification.":"基于规则的增长 × 通胀四象限分类。",
  "12–1 momentum, inverse volatility, VIX stress scaling.":"12–1 动量、逆波动率及 VIX 压力缩放。","35% asset cap and 10% portfolio volatility target.":"单资产上限 35%，组合目标波动率 10%。","One-period lag with 5 bps one-way transaction costs.":"信号滞后一期，单边交易成本 5 个基点。",
  "Historical maximum drawdown":"历史最大回撤","Less negative is better":"越接近零越好","Primary criterion":"主要标准","Met at the point-estimate level":"点估计层面达标",
  "Sharpe is the annualized arithmetic mean of monthly portfolio return minus monthly BIL return, divided by the standard deviation of that monthly excess return.":"夏普比率定义为：组合月收益减去 BIL 月收益后的算术平均值，经年化后除以该月度超额收益的标准差。",
  "Maximum drawdown improved by 46.4% relative to 60/40, clearing the pre-registered 15% threshold while Sharpe remained no worse.":"相较 60/40，最大回撤改善 46.4%，超过预先登记的 15% 门槛，同时夏普比率没有变差。",
  "The paired 90% interval for drawdown improvement is −2.8% to +20.5%; the Sharpe difference interval is −0.35 to +0.43. Both cross zero.":"回撤改善的配对 90% 区间为 −2.8% 至 +20.5%；夏普差异区间为 −0.35 至 +0.43。两者均跨越零点。",
  "Statistical confidence":"统计置信度","Inconclusive":"结论不确定","Paired 90% bootstrap intervals":"配对 90% Bootstrap 区间","Center line marks zero":"中线表示零",
  "02 / Hypothesis readout":"02 / 假设检验","Four claims, four honest answers.":"四项主张，四个诚实答案。","Conditional differences":"条件收益差异","Risk improvement":"风险改善","Momentum cushions transitions":"动量缓冲状态切换","Survives costs":"经受交易成本",
  "Directional":"方向性支持","Supported*":"支持*","Supported":"支持","* Point estimate only; not statistically established.":"* 仅为点估计，尚未达到统计显著。",
  "Directionally visible in the regime-by-asset forward-return heatmap. Formal per-asset significance tests remain a next step, so no statistical claim is made.":"在状态 × 资产的前瞻收益热力图中可见方向性差异。逐资产正式显著性检验仍是下一步，因此不作统计结论。",
  "Supported at the point-estimate level. Paired confidence intervals cross zero, leaving confidence medium rather than high.":"点估计层面获得支持，但配对置信区间跨越零点，因此置信程度为中等而非高。",
  "Across 73 one-month transition events, adding momentum changed mean post-transition return by +0.14%; the 90% interval of −0.24% to +0.51% is inconclusive.":"在 73 次单月状态切换事件中，加入动量使切换后平均收益变化 +0.14%；90% 区间为 −0.24% 至 +0.51%，结论不确定。",
  "Sharpe declines from 0.82 at zero cost to 0.65 at 20 bps. The decay is material but gradual rather than catastrophic.":"夏普比率从零成本时的 0.82 降至 20 基点时的 0.65。下降幅度明显，但过程渐进，并非灾难性崩塌。",
  "03 / Walk-forward windows":"03 / 滚动窗口","Performance is not uniform through time.":"表现并非在所有时期都一致。","Historical slice":"历史区间","Walk-forward Sharpe by historical slice":"各历史区间滚动夏普","Not pristine OOS":"非严格样本外",
  "The 2016–2019 slice is the weakest, with a Sharpe of 0.41. The post-2020 slice is strongest. Because all windows were viewed during development, these are historical holdout-style slices—not pristine out-of-sample evidence.":"2016–2019 区间最弱，夏普为 0.41；2020 年后的区间最强。由于开发过程中已查看所有窗口，这些属于历史留出式区间，而非严格、未触碰的样本外证据。",
  "04 / Ablation ladder":"04 / 消融阶梯","Each layer changes a different risk dimension.":"每一层改变不同的风险维度。","Stage":"阶段","Component":"组件","Monthly turnover":"月换手率","Readout":"解读",
  "Regime tilts contribute most of the return increase. Momentum adds a small incremental lift. VIX scaling gives back return but produces the best drawdown—consistent with a defensive overlay rather than an alpha engine.":"状态倾斜贡献了大部分收益提升；动量带来小幅增益；VIX 缩放牺牲部分收益，却实现最佳回撤，符合防御覆盖层而非 Alpha 引擎的定位。",
  "05 / Regime-transition event study":"05 / 状态切换事件研究","Momentum helps on average, but not reliably.":"动量平均有所帮助，但并不稳定。","Horizon":"期限","Events":"事件数","A2 return":"A2 收益","A3 return":"A3 收益","Difference":"差异","Win rate":"胜率",
  "Momentum difference after regime changes":"状态变化后的动量收益差","90% event-bootstrap interval":"90% 事件 Bootstrap 区间",
  "An event is a month-end where the valid regime first differs from the prior month. Because weights execute with a one-period lag, each event window starts strictly in the following month. A3 (+ momentum) is compared with A2 (regime score without momentum).":"事件定义为有效状态首次不同于上月的月末。由于权重滞后一期执行，每个事件窗口严格从次月开始。A3（加入动量）与 A2（无动量的状态评分）进行比较。",
  "Positive point estimates appear at every horizon, but every confidence interval crosses zero. The direct test does not establish momentum as a reliable transition cushion.":"所有期限的点估计均为正，但每个置信区间都跨越零点。直接检验未能证明动量是可靠的状态切换缓冲器。",
  "06 / Prospective paper portfolio":"06 / 前瞻模拟组合","A forward record that cannot quietly rewrite itself.":"一份无法被悄悄改写的前瞻记录。","First recorded":"首次记录","Canonical signals":"标准信号",
  "The first snapshot for each signal month is canonical. If configuration, source data, regime, or weights later change, a revision is appended rather than overwriting the original. Historical backtests remain separate from the prospective ledger.":"每个信号月份的首个快照为标准记录。若配置、源数据、状态或权重随后发生变化，系统追加修订记录而不覆盖原始值。历史回测与前瞻账本相互独立。",
  "07 / Known limitations":"07 / 已知局限","The boundary of the claim matters.":"研究结论的边界同样重要。",
  "Default macro data uses today's revised FRED values with an approximate one-month lag. ALFRED initial releases are supported but should be run before claiming complete point-in-time reconstruction.":"默认宏观数据使用当前已修订的 FRED 数值，并近似滞后一个月。在宣称完整时点重建前，应运行系统支持的 ALFRED 首次发布数据模式。",
  "yfinance is an unofficial convenience source and is not institutional-grade market data.":"yfinance 是非官方的便利数据源，并非机构级市场数据。",
  "The ETF universe contains currently listed instruments and therefore retains survivorship and inception-date limitations.":"ETF 资产池由当前上市标的构成，因此仍存在幸存者偏差及成立日期限制。",
  "Monthly turnover is material. Explicit transaction costs are included; institutional market impact is not.":"月度换手率不可忽略。研究计入了明确交易成本，但未计入机构级市场冲击。",
  "The four-state rule is one transparent specification, not proof that four regimes are uniquely correct.":"四状态规则只是一种透明设定，并不证明四种状态是唯一正确的划分。",
  "08 / Reproduction":"08 / 复现方法","One command, end to end.":"一条命令，端到端复现。","End of report":"报告结束","Evidence over certainty.":"证据胜过确定感。","Return to executive view":"返回概要","Inspect the source ↗":"查看源码 ↗"
  ,"The pipeline downloads market and macro data, builds point-in-time-aligned features, runs the backtest and robustness suite, records the paper signal, generates this report, and executes 32 automated tests.":"流水线会下载市场与宏观数据、构建按时点对齐的特征、运行回测与稳健性检验、记录模拟信号、生成本报告，并执行 32 项自动化测试。"
};

function translate(root: HTMLElement) {
  root.classList.add("zh-page");
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let node: Node | null;
  while ((node = walker.nextNode())) {
    const raw = node.textContent || "";
    const trimmed = raw.trim();
    if (T[trimmed]) node.textContent = raw.replace(trimmed, T[trimmed]);
  }
  root.querySelectorAll<HTMLDivElement>(".lang-switch").forEach((el) => {
    if (el.querySelector("b")?.textContent !== "中文") {
      el.innerHTML = `<a href="${import.meta.env.BASE_URL}">EN</a><span>/</span><b>中文</b>`;
    }
  });
  root.querySelectorAll<HTMLAnchorElement>('a[href]').forEach((a) => {
    const base = import.meta.env.BASE_URL;
    if (a.closest(".lang-switch")) return;
    if (a.getAttribute("href") === base) a.href = `${base}zh/`;
    if (a.getAttribute("href") === `${base}report/`) a.href = `${base}zh/report/`;
  });
}

export function LocalizedPage({ chinese, children }: { chinese: boolean; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    if (!chinese || !ref.current) return;
    const root = ref.current;
    translate(root);
    const observer = new MutationObserver(() => translate(root));
    observer.observe(root, { childList: true, subtree: true });
    return () => observer.disconnect();
  }, [chinese]);
  return <div ref={ref}>{children}</div>;
}
