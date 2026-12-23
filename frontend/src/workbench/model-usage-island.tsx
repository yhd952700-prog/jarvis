// Model usage + budget + approval-tier island (settings only).
//
// Logic adapted from Paperclip Costs / budgets (MIT, commit 76e93e69:
// overview metrics, budget policies by scope, formatCents money) and the
// OpenClaw usage metrics shape (MIT, commit 66c4daa2: by-model/by-agent/
// by-day breakdowns + export). JARVIS rules kept: usage lives only in
// settings, unpriced models show unknown (never $0), soft budget only
// reminds and never interrupts, backend hard caps are shown honestly and
// removable but never created here, and the four approval tiers keep
// sensitive/reserved actions always-ask (server decides; this only renders
// and emits intents). Money/token formatting comes from the bridge
// (JarvisFormat, the single formatting authority).
//
// Charts (2026-12-19): the chart core is uPlot 1.6.32 (MIT, Copyright
// (c) 2022 Leon Sorokin; npm dependency, full text in
// packaging/licenses/uPlot-MIT.txt), picked over Recharts 3.11.3 (MIT,
// umd 688,111B) and ECharts 6.1.0 (Apache-2.0, min 1,121,883B) on
// measured size (uPlot iife.min 51,081B). It is loaded with a dynamic
// import only when a usage chart actually mounts in settings, so no
// chart is created on the first screen; the single-file IIFE bundle
// still inlines its bytes (registered in the fe-suggest-c journal).
// Unpriced rows keep a gap in the chart, never a zero bar; when no row
// has a known cost the chart honestly falls back to tokens and says so.
import React from "react";
import { FormSelect } from "./form-island";
import { renderInto } from "./islands";
import { DataTable } from "./data-table";
import { EmptyState, ErrorRetry, LoadingSkeleton } from "./state-island";
import { ActionPanel, type OrgAction, type OrgActionFn }
  from "./org-stage-island";

export interface UsageRow {
  label: string; calls: number; tokens: number;
  cost: number | null; costComplete?: boolean; costKnown?: number | null;
}
export interface UsageSnapshot {
  live: boolean; loading: boolean; err: string;
  days: number; spaceId: string;
  companies: { spaceId: string; name: string }[];
  employeeCount: number; softUSD: number;
  sum: {
    calls: number; totalTokens: number; tokensIn: number; tokensOut: number;
    cost: number | null; costComplete: boolean; costKnown: number | null;
    unknownModels: string[]; costMessage: string; budgetNote: string;
    byModel: UsageRow[]; byBot: UsageRow[]; byTask: UsageRow[];
  } | null;
  rep: {
    days: number; callsDelta: number; tokensDelta: number;
    forecast30dKnown: number; forecastBasis: string;
    savingTips: string[]; freeQuotaNote: string; rechargeNote: string;
    daily: UsageRow[];
  } | null;
  policy: {
    ownerCap: { capUsd: number | null; cost: number | null; costComplete: boolean; message: string } | null;
    unlimited: boolean; message: string;
  } | null;
  hardBudgets: { name: string; periodLabel: string; calls: number; exceeded: boolean }[];
  confirmRemove: string;
  // LLM 观测行（设置/用量单通道）：Opik 本地评估分数汇总，
  // 与用量同 Space 作用域；无记录如实显示暂无，不编分数。
  llmEval?: {
    total: number;
    byMetric: { metric: string; count: number; avg: number }[];
    unavailable?: boolean;
  } | null;
  // duckdb 只读分析（extra 分档）：日×模型聚合 + 单次 p95；
  // 未装 analytics extra 如实 unavailable，不编数字。
  analytics?: {
    available: boolean; reason?: string; calls: number;
    totalTokens: number; p95TotalTokens: number | null;
    costKnownPart: number | null; costComplete: boolean;
    dailyByModel: { date: string; model: string; calls: number;
      totalTokens: number }[];
  } | null;
  // 经营指标（数据分析预测模拟线）：口径登记在后端
  // metrics_registry，结论带口径；样本不足/未定价如实标注，
  // 不编数字。方案默认值只供推演对比，不自动执行。
  metrics?: {
    unavailable?: boolean;
    completionRate: number | null;
    completed: number; terminal: number;
    cycleP50Hours: number | null; cycleP90Hours: number | null;
    cycleSample: number;
    topModel: string; topModelShare: number | null;
    overloaded: string[];
    flaggedDates: string[];
    forecastNote: string;
    scenarioNote: string;
  } | null;
}
export interface UsageBridge {
  formatCents(cents: number): string;
  formatTokens(n: number): string;
  formatNumber(n: number): string;
  onDays(days: number): void;
  onSpace(spaceId: string): void;
  onRefresh(): void;
  onExport(): void;
  onSoftThreshold(usd: number): void;
  onRemoveBudget(name: string): void;
  onGoModels(): void;
  onEAction?: OrgActionFn;
}

// Unpriced cost is unknown, never zero (Paperclip Costs shows the known
// part separately instead of folding unknown into the total).
export function formatMoney(
  bridge: Pick<UsageBridge, "formatCents">,
  cost: number | null, complete?: boolean, known?: number | null,
): string {
  const fmt = (v: number) =>
    v !== 0 && Math.abs(v) < 0.01 ? "$" + v.toFixed(4) : bridge.formatCents(Math.round(v * 100));
  if (cost == null) return "未知价" + (known ? "（已知 " + fmt(known) + "）" : "");
  return fmt(cost) + (complete === false ? "（已知部分）" : "");
}

const lineStyle: React.CSSProperties = {
  display: "flex", justifyContent: "space-between", gap: "var(--sp-3)", padding: "var(--spx-6) 0",
  borderBottom: "1px solid var(--line)", fontSize: "var(--fs-13)",
};
function Line({ a, b }: { a: React.ReactNode; b: React.ReactNode }) {
  return <div style={lineStyle}><span>{a}</span><b>{b}</b></div>;
}
function Rows({ title, rows, bridge }: { title: string; rows: UsageRow[]; bridge: UsageBridge }) {
  if (!rows.length) return null;
  return (
    <div className="card" style={{ marginTop: "var(--sp-3)" }}>
      <div className="k">{title}</div>
      <DataTable<UsageRow>
        ariaLabel={title + "用量表"}
        data={rows}
        getRowId={(r) => r.label}
        filterPlaceholder="筛选…"
        pageSize={5}
        columns={[
          { accessorKey: "label", header: "名称" },
          { accessorKey: "calls", header: "调用",
            cell: ({ getValue }) => bridge.formatNumber(Number(getValue() || 0)) },
          { accessorKey: "tokens", header: "Token",
            cell: ({ getValue }) => bridge.formatTokens(Number(getValue() || 0)) },
          { id: "cost", header: "费用",
            accessorFn: (r) => r.cost ?? -1,
            cell: ({ row }) => formatMoney(bridge, row.original.cost,
              row.original.costComplete, row.original.costKnown) },
        ]}
      />
    </div>
  );
}

// Known cost of a row, or null when unpriced (unknown, never zero).
const knownCost = (r: UsageRow) => (r.cost != null ? r.cost : r.costKnown ?? null);
const shortLabel = (label: string) => label.split(" · ")[0];
const srOnly: React.CSSProperties = {
  position: "absolute", width: 1, height: 1, overflow: "hidden",
  clip: "rect(0 0 0 0)", whiteSpace: "nowrap",
};

// Bar chart card replacing the old row lists for daily / by-model /
// by-bot. The full data stays available as a screen-reader text summary
// (and as the visible fallback if the chart core fails to load).
function ChartCard({ title, rows, bridge, daily }: {
  title: string; rows: UsageRow[]; bridge: UsageBridge; daily?: boolean;
}) {
  const hostRef = React.useRef<HTMLDivElement>(null);
  const [readout, setReadout] = React.useState("");
  const [failed, setFailed] = React.useState(false);
  const byCost = rows.some((r) => knownCost(r) != null);
  const ordered = daily ? rows : [...rows].sort(
    (a, b) => (byCost ? (knownCost(b) ?? -1) - (knownCost(a) ?? -1) : b.tokens - a.tokens));
  const shown = daily ? ordered : ordered.slice(0, 10);
  const unknown = rows.filter((r) => knownCost(r) == null).length;
  const partial = rows.some((r) => r.cost == null && r.costKnown != null);
  const fmtValue = (r: UsageRow) => byCost
    ? formatMoney(bridge, r.cost, r.costComplete, r.costKnown)
    : bridge.formatTokens(r.tokens) + " Token";
  const note = byCost
    ? "柱为已知费用" + (unknown ? "；" + unknown + " 项未定价，图中留空不按 0" : "")
      + (partial ? "；含未定价的只画已知部分" : "")
    : "费用未定价（未知，不按 0），改按 Token 显示";
  const key = shown.map((r) => r.label + "|" + (byCost ? knownCost(r) : r.tokens)).join(";");

  React.useEffect(() => {
    const host = hostRef.current;
    if (!host || !shown.length) return;
    let dead = false;
    let chart: { destroy(): void; setSize(s: { width: number; height: number }): void } | null = null;
    let ro: ResizeObserver | null = null;
    // Deferred load: the chart core is only requested when this card
    // mounts with real data inside settings.
    import("uplot").then((mod) => {
      if (dead || !hostRef.current) return;
      const uPlot = mod.default;
      const css = getComputedStyle(document.documentElement);
      const tok = (name: string, fallback: string) =>
        css.getPropertyValue(name).trim() || fallback;
      const xs = shown.map((r, i) => {
        if (!daily) return i;
        const t = Date.parse(shortLabel(r.label));
        return Number.isNaN(t) ? i : t / 1000;
      });
      const ys = shown.map((r) => (byCost ? knownCost(r) : r.tokens));
      const height = 180;
      chart = new uPlot({
        width: Math.max(240, host.clientWidth), height,
        legend: { show: false },
        cursor: { points: { show: false } },
        scales: { x: daily ? { time: true } : { time: false, range: [-0.6, Math.max(0.4, shown.length - 0.4)] }, y: { range: (_u, _min, max) => [0, max > 0 ? max * 1.15 : 1] } },
        axes: [
          {
            stroke: tok("--ink2", "#5c5648"), grid: { show: false }, space: daily ? 64 : 48,
            font: "11px system-ui, sans-serif",
            values: (_u, ticks) => {
              const seen = new Set<string>();
              return ticks.map((t) => {
              if (daily) {
                const d = new Date(t * 1000);
                const label = (d.getMonth() + 1) + "-" + d.getDate();
                if (seen.has(label)) return "";
                seen.add(label);
                return label;
              }
              const r = shown[Math.round(t)];
              if (!r || Math.abs(t - Math.round(t)) > 0.01) return "";
              const s = shortLabel(r.label);
              return s.length > 10 ? s.slice(0, 10) + "…" : s;
              });
            },
          },
          {
            stroke: tok("--ink2", "#5c5648"),
            grid: { stroke: tok("--line", "#e6ddc9"), width: 1 },
            font: "11px system-ui, sans-serif", size: 56,
            values: (_u, ticks) => ticks.map((t) => byCost
              ? (t !== 0 && Math.abs(t) < 0.01 ? "$" + t.toFixed(3)
                : bridge.formatCents(Math.round(t * 100)))
              : bridge.formatTokens(t)),
          },
        ],
        series: [{}, {
          label: title,
          stroke: tok("--amber", "#9d5a17"), fill: tok("--amber2", "#e8a04c"),
          width: 1, points: { show: false },
          paths: uPlot.paths.bars!({ size: [0.62, 48] }),
        }],
        hooks: {
          setCursor: [(u) => {
            const idx = u.cursor.idx;
            const r = idx == null ? null : shown[idx];
            setReadout(r ? r.label + "：" + fmtValue(r) : "");
          }],
        },
      }, [xs, ys], host);
      ro = new ResizeObserver(() => {
        if (chart && host.clientWidth > 0) {
          chart.setSize({ width: host.clientWidth, height });
        }
      });
      ro.observe(host);
    }).catch(() => { if (!dead) setFailed(true); });
    return () => { dead = true; ro?.disconnect(); chart?.destroy(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  if (!rows.length) return null;
  return (
    <div className="card" style={{ marginTop: 12 }}>
      <div className="k">{title}{byCost ? "（费用）" : "（Token）"}</div>
      {failed
        ? shown.map((r, i) => <Line key={i} a={r.label} b={fmtValue(r)} />)
        : <div ref={hostRef} className="usage-chart" role="img"
            aria-label={title + "柱状图，" + note} style={{ marginTop: 8 }} />}
      <p style={{ fontSize: 12, color: "var(--ink2)", marginTop: 6 }}>
        {readout || note}
        {!daily && ordered.length > shown.length
          ? "；只画前 " + shown.length + " 项，共 " + ordered.length + " 项" : ""}
      </p>
      <ul style={srOnly}>
        {ordered.map((r, i) => <li key={i}>{r.label}：{fmtValue(r)}</li>)}
      </ul>
    </div>
  );
}
function SoftCard({ snap, bridge }: { snap: UsageSnapshot; bridge: UsageBridge }) {
  const g = snap.softUSD;
  return (
    <div className="card">
      <div className="k">预算软提醒</div>
      <div className="big">{g > 0 ? bridge.formatCents(Math.round(g * 100)).replace(/\.00$/, "") : "不提醒"}</div>
      <p>超了只提醒，继续干活不中断</p>
      <label style={{ display: "block", marginTop: "var(--spx-10)", fontSize: "var(--fs-13)" }}>
        提醒阈值（每月）
        <FormSelect value={String(g)} onValueChange={(v) => bridge.onSoftThreshold(Number(v))}
          style={{ display: "block", width: "100%", marginTop: 6, minHeight: 44 }} aria-label="提醒阈值">
          {[0, 5, 10, 20, 50, 100].map((v) => (
            <option key={v} value={v}>{v === 0 ? "不提醒" : "$" + v}</option>
          ))}
        </FormSelect>
      </label>
    </div>
  );
}
function EmptyUsage({ snap, bridge, withSoft }: {
  snap: UsageSnapshot; bridge: UsageBridge; withSoft: boolean;
}) {
  return (
    <>
      <EmptyState variant="page" className="usage-empty" title="暂无真实用量"
        text={"连接" + (snap.live ? "模型" : "后端与模型")
          + "并开始工作后，这里按下面维度显示真实消耗。"
          + (snap.live ? "上方筛选可切换时间与空间。" : "")}>
        <div className="dim-row">
          <span>按模型</span><span>按员工</span><span>按任务</span><span>按日</span><span>费用</span>
        </div>
        <div className="next-steps">下一步：<b>1</b> 去连接模型 → <b>2</b> 创建员工派活 → <b>3</b> 回这里看真实消耗与预算。</div>
      </EmptyState>
      <div className="cards">
        {!snap.live && (
          <div className="card"><div className="k">你的 AI 员工</div>
            <div className="big">{snap.employeeCount} 位</div><p>本机名单</p></div>
        )}
        {withSoft && <SoftCard snap={snap} bridge={bridge} />}
      </div>
    </>
  );
}

function UsagePanel({ snap, bridge }: { snap: UsageSnapshot; bridge: UsageBridge }) {
  const days: [number, string][] = [[7, "近7天"], [30, "近30天"], [90, "近90天"], [0, "全部"]];
  const d = snap.sum;
  return (
    <>
      <div style={{ display: "flex", gap: "var(--sp-2)", flexWrap: "wrap", alignItems: "center", marginBottom: "var(--sp-3)" }}>
        {days.map(([v, label]) => (
          <button key={v} className="chip" aria-pressed={snap.days === v}
            onClick={() => bridge.onDays(v)}>{label}</button>
        ))}
        {snap.live && snap.companies.length > 0 && (
          <FormSelect className="chip" aria-label="按空间筛选" style={{ minHeight: 44 }}
            value={snap.spaceId} onValueChange={(v) => bridge.onSpace(v)} searchable>
            <option value="">全部空间</option>
            {snap.companies.map((c) => (
              <option key={c.spaceId} value={c.spaceId}>{c.name}</option>
            ))}
          </FormSelect>
        )}
        <button className="chip" onClick={() => bridge.onRefresh()}>刷新</button>
        {snap.live && d && <button className="chip" onClick={() => bridge.onExport()}>导出 CSV</button>}
      </div>
      {snap.err && <ErrorRetry text={snap.err} onRetry={() => bridge.onRefresh()}
        retryLabel="重试读取" />}
      {!snap.live
        ? <EmptyUsage snap={snap} bridge={bridge} withSoft />
        : snap.loading && !d
          ? <LoadingSkeleton label="正在读取真实用量…" />
          : !d
            ? <EmptyUsage snap={snap} bridge={bridge} withSoft />
            : (
              <>
                {!d.calls && (
                  <EmptyState
                    text="这个范围暂无调用记录，下面是真实的零，不放假数字。" />
                )}
                <div className="cards">
                  <div className="card"><div className="k">调用次数</div>
                    <div className="big">{bridge.formatNumber(d.calls)}</div>
                    <p>{snap.days ? "近" + snap.days + "天" : "全部"}{snap.spaceId ? " · 本空间" : ""}</p></div>
                  <div className="card"><div className="k">总 Token</div>
                    <div className="big">{bridge.formatNumber(d.totalTokens)}</div>
                    <p>输入 {bridge.formatNumber(d.tokensIn)} · 输出 {bridge.formatNumber(d.tokensOut)}</p></div>
                  <div className="card"><div className="k">费用</div>
                    <div className="big" style={{ fontSize: "var(--fs-22)" }}>
                      {formatMoney(bridge, d.cost, d.costComplete, d.costKnown)}
                    </div>
                    <p>{d.costComplete
                      ? "已全部定价"
                      : "未定价模型：" + (d.unknownModels.join("、") || "未知") + "，费用不完整"}</p></div>
                  <SoftCard snap={snap} bridge={bridge} />
                </div>
                {d.costMessage && <p className="sub" style={{ marginTop: "var(--spx-10)" }}>{d.costMessage}</p>}
                {d.budgetNote && <p className="sub">{d.budgetNote}</p>}
                <div className="card" style={{ marginTop: 12 }}>
                  <div className="k">LLM 评估（本地指标）</div>
                  {snap.llmEval?.unavailable
                    ? <p style={{ fontSize: 13 }}>评估面暂不可用</p>
                    : !snap.llmEval || !snap.llmEval.total
                      ? <p style={{ fontSize: 13 }}>暂无评估记录</p>
                      : snap.llmEval.byMetric.map((m) => (
                        <Line key={m.metric}
                          a={`${m.metric} · ${bridge.formatNumber(m.count)} 次`}
                          b={"均分 " + Number(m.avg).toFixed(3)} />
                      ))}
                </div>
                <div className="card" style={{ marginTop: 12 }}>
                  <div className="k">分析报表（duckdb 只读聚合）</div>
                  {!snap.analytics || !snap.analytics.available
                    ? <p style={{ fontSize: 13 }}>
                        {snap.analytics?.reason
                          || "分析引擎未启用（analytics extra 未安装），其余用量数字不受影响"}
                      </p>
                    : !snap.analytics.calls
                      ? <p style={{ fontSize: 13 }}>暂无可分析的调用记录</p>
                      : (<>
                          <Line a="单次 Token p95"
                            b={snap.analytics.p95TotalTokens == null
                              ? "—"
                              : bridge.formatNumber(
                                  Math.round(snap.analytics.p95TotalTokens))} />
                          {snap.analytics.dailyByModel.slice(0, 7).map((r) => (
                            <Line key={r.date + "|" + r.model}
                              a={`${r.date} · ${r.model} · ${bridge.formatNumber(r.calls)} 次`}
                              b={bridge.formatTokens(r.totalTokens) + " Token"} />
                          ))}
                          <p style={{ fontSize: "var(--fs-12)", color: "var(--ink2)" }}>
                            SQLite 用量账本为唯一真相，duckdb 只聚合不落账
                            {snap.analytics.costComplete
                              ? ""
                              : "；含未定价模型，费用只报已知部分"}
                          </p>
                        </>)}
                </div>
                <div className="card" style={{ marginTop: 12 }}>
                  <div className="k">经营指标（口径可复算）</div>
                  {!snap.metrics || snap.metrics.unavailable
                    ? <p style={{ fontSize: 13 }}>指标面暂不可用</p>
                    : (<>
                      <Line a="任务完成率（终态口径）"
                        b={snap.metrics.completionRate == null
                          ? "暂无终态任务"
                          : (snap.metrics.completionRate * 100).toFixed(1) + "%（"
                            + bridge.formatNumber(snap.metrics.completed) + "/"
                            + bridge.formatNumber(snap.metrics.terminal) + "）"} />
                      <Line a="完成周期 p50 / p90"
                        b={snap.metrics.cycleP50Hours == null
                          ? "暂无周期样本"
                          : snap.metrics.cycleP50Hours.toFixed(1) + "h / "
                            + Number(snap.metrics.cycleP90Hours || 0).toFixed(1)
                            + "h（样本 " + bridge.formatNumber(snap.metrics.cycleSample) + "）"} />
                      <Line a="成本占比最高模型"
                        b={snap.metrics.topModelShare == null
                          ? (snap.metrics.topModel || "暂无") + "（含未定价，占比未知）"
                          : snap.metrics.topModel + " · "
                            + snap.metrics.topModelShare.toFixed(1) + "%"} />
                      <Line a="异常日花费"
                        b={snap.metrics.flaggedDates.length
                          ? snap.metrics.flaggedDates.join("、") : "无"} />
                      <Line a="负载异常员工"
                        b={snap.metrics.overloaded.length
                          ? snap.metrics.overloaded.join("、") : "无"} />
                      <p style={{ fontSize: "var(--fs-12)", color: "var(--ink2)" }}>
                        {snap.metrics.forecastNote}
                      </p>
                      <p style={{ fontSize: "var(--fs-12)", color: "var(--ink2)" }}>
                        {snap.metrics.scenarioNote}
                      </p>
                    </>)}
                </div>
                <ChartCard title="按模型" rows={d.byModel} bridge={bridge} />
                <ChartCard title="按员工" rows={d.byBot} bridge={bridge} />
                <Rows title="按任务/会话" rows={d.byTask} bridge={bridge} />
                {snap.rep && (
                  <>
                    <div className="card" style={{ marginTop: "var(--sp-3)" }}>
                      <div className="k">趋势与预测（近{bridge.formatNumber(snap.rep.days)}天）</div>
                      <Line a="与上一周期调用差" b={bridge.formatNumber(snap.rep.callsDelta)} />
                      <Line a="与上一周期 Token 差" b={bridge.formatNumber(snap.rep.tokensDelta)} />
                      <Line a="未来30天已知费用预测"
                        b={"$" + Number(snap.rep.forecast30dKnown || 0).toFixed(4)} />
                      <p style={{ fontSize: "var(--fs-12)", color: "var(--ink2)" }}>{snap.rep.forecastBasis}</p>
                      {snap.rep.savingTips.map((t, i) => (
                        <p key={i} style={{ fontSize: "var(--fs-13)", marginTop: "var(--spx-6)" }}>{t}</p>
                      ))}
                      <p style={{ fontSize: "var(--fs-12)", color: "var(--ink2)", marginTop: "var(--spx-6)" }}>
                        {snap.rep.freeQuotaNote} {snap.rep.rechargeNote}
                      </p>
                    </div>
                    <ChartCard title="按日" rows={snap.rep.daily} bridge={bridge} daily />
                  </>
                )}
                {snap.policy?.ownerCap && (
                  <div className="card" style={{ marginTop: "var(--sp-3)" }}>
                    <div className="k">后端每月总上限（硬上限）</div>
                    <Line a="上限" b={snap.policy.ownerCap.capUsd == null ? "未设置" : "$" + snap.policy.ownerCap.capUsd} />
                    <Line a="本月已花" b={formatMoney(bridge, snap.policy.ownerCap.cost,
                      snap.policy.ownerCap.costComplete, snap.policy.ownerCap.cost)} />
                    {snap.policy.ownerCap.message && (
                      <p style={{ fontSize: "var(--fs-13)" }}>{snap.policy.ownerCap.message}</p>
                    )}
                    <p style={{ fontSize: "var(--fs-12)", color: "var(--ink2)" }}>
                      这是后端硬上限，到了会停；与上方软提醒不同，本页不新建硬上限。
                    </p>
                  </div>
                )}
                {snap.policy && !snap.policy.ownerCap && snap.policy.unlimited && (
                  <p className="sub" style={{ marginTop: "var(--sp-3)" }}>{snap.policy.message || "不设上限"}</p>
                )}
                {snap.hardBudgets.length > 0 && (
                  <div className="card" style={{ marginTop: "var(--sp-3)" }}>
                    <div className="k">员工后端硬预算（已配置）</div>
                    {snap.hardBudgets.map((b) => (
                      <Line key={b.name}
                        a={`${b.name} · ${b.periodLabel} · 已用 ${bridge.formatNumber(b.calls)} 次${b.exceeded ? " · 已超限" : ""}`}
                        b={(
                          <button className="chip" onClick={() => bridge.onRemoveBudget(b.name)}>
                            {snap.confirmRemove === b.name ? "确认移除硬预算" : "移除硬预算"}
                          </button>
                        )} />
                    ))}
                    <p style={{ fontSize: "var(--fs-12)", color: "var(--ink2)" }}>
                      硬预算超限会拦派活；软提醒定版下建议移除，只保留提醒。
                    </p>
                  </div>
                )}
              </>
            )}
      {snap.live && bridge.onEAction && (
        <ActionPanel title="用量成本与账本（额度熔断 / 节省对比 / 评估 / 账本 / 回滚记录）"
          actions={E_USAGE_ACTIONS} onAction={bridge.onEAction} />
      )}
    </>
  );
}

export function mountUsageIsland(el: HTMLElement, snap: UsageSnapshot, bridge: UsageBridge) {
  return renderInto(el.id, <UsagePanel snap={snap} bridge={bridge} />);
}

// Four approval tiers. Sensitive (external send/publish) and reserved
// (payment/purchase/contract/spending/API Key) actions always ask first,
// whatever tier is chosen; the server enforces this, the select only
// records the tier.
export interface ApprovalTierSnapshot {
  live: boolean; loaded: boolean; busy: boolean; err: string; tier: string;
  tiers: [string, string][];
}
export interface ApprovalTierBridge {
  onChange(code: string): void;
  onRetry(): void;
}
function ApprovalTier({ snap, bridge }: { snap: ApprovalTierSnapshot; bridge: ApprovalTierBridge }) {
  const disabled = snap.live && (!snap.loaded || snap.busy);
  return (
    <>
      <FormSelect className="set-sel" aria-label="审批档位" disabled={disabled}
        value={snap.tier} onValueChange={(v) => bridge.onChange(v)}>
        {snap.tiers.map(([code, label]) => (
          <option key={code} value={code}>{label}</option>
        ))}
      </FormSelect>
      {snap.live && snap.err && (
        <button className="set-btn" onClick={() => bridge.onRetry()}>重试读取</button>
      )}
    </>
  );
}
export function mountApprovalTierIsland(
  el: HTMLElement, snap: ApprovalTierSnapshot, bridge: ApprovalTierBridge,
) {
  return renderInto(el.id, <ApprovalTier snap={snap} bridge={bridge} />);
}

/* 接口338 E簇用量面板：每动作对应 Adapter 真方法，经宿主
   jcEActionDispatch 分发；用量只在设置，演示模式不显示。 */
export const E_USAGE_ACTIONS: OrgAction[] = [
 {"id": "usageSpendGate", "label": "花费硬闸总览", "group": "用量与成本"},
 {"id": "costMeteringCap", "label": "员工额度熔断判定", "group": "用量与成本", "fields": [{"k": "botId", "label": "员工 ID", "req": true}]},
 {"id": "costMeteringSavings", "label": "节省对比估算", "group": "用量与成本", "fields": [{"k": "body.tokens_in", "label": "输入 Token", "def": "0", "type": "number"}, {"k": "body.tokens_out", "label": "输出 Token", "def": "0", "type": "number"}, {"k": "body.actual_model", "label": "实际模型", "req": true}, {"k": "body.baseline_model", "label": "对比模型", "req": true}]},
 {"id": "upgradeRollbackRecords", "label": "升级回滚记录", "group": "用量与成本"},
 {"id": "llmEvalSummary", "label": "LLM 评估汇总", "group": "评估", "fields": [{"k": "spaceId", "label": "空间 ID（可选）"}]},
 {"id": "llmEvalScore", "label": "LLM 评估打分入账", "group": "评估", "fields": [{"k": "body.space_id", "label": "空间 ID", "req": true}, {"k": "body.metric", "label": "指标名", "req": true}, {"k": "body.output", "label": "待评输出", "type": "textarea", "req": true}, {"k": "body.reference", "label": "参考答案（可选）", "type": "textarea"}, {"k": "body.dataset", "label": "数据集名（可选）"}]},
 {"id": "listLedgerExpenses", "label": "账本列表", "group": "账本", "fields": [{"k": "year", "label": "年份（可选）", "type": "number"}, {"k": "month", "label": "月份（可选）", "type": "number"}]},
 {"id": "createLedgerExpense", "label": "记一笔账", "group": "账本", "fields": [{"k": "body.occurred_on", "label": "日期（YYYY-MM-DD）", "req": true}, {"k": "body.amount_cents", "label": "金额（分）", "type": "number", "req": true}, {"k": "body.category", "label": "类别", "def": "其他"}, {"k": "body.merchant", "label": "商户"}, {"k": "body.note", "label": "备注"}]},
 {"id": "ledgerExpenseFromImage", "label": "拍照记账（识别草稿）", "group": "账本", "fields": [{"k": "file", "label": "收据图片", "type": "file", "req": true}]},
 {"id": "confirmLedgerExpense", "label": "确认草稿入账", "group": "账本", "fields": [{"k": "body.occurred_on", "label": "日期（YYYY-MM-DD）", "req": true}, {"k": "body.amount_cents", "label": "金额（分）", "type": "number", "req": true}, {"k": "body.category", "label": "类别", "def": "其他"}, {"k": "body.merchant", "label": "商户"}, {"k": "body.note", "label": "备注"}, {"k": "body.ocr_text", "label": "识别原文（可选）", "type": "textarea"}]},
 {"id": "deleteLedgerExpense", "label": "删除一笔账", "group": "账本", "fields": [{"k": "expenseId", "label": "账目 ID", "req": true}], "confirm": "确认删除这笔账？"},
];
