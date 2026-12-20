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
import React from "react";
import { renderInto } from "./islands";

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
      {rows.map((r, i) => (
        <Line key={i} a={r.label} b={formatMoney(bridge, r.cost, r.costComplete, r.costKnown)} />
      ))}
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
        <select value={String(g)} onChange={(e) => bridge.onSoftThreshold(Number(e.target.value))}
          style={{ display: "block", width: "100%", marginTop: "var(--spx-6)", minHeight: 44 }}>
          {[0, 5, 10, 20, 50, 100].map((v) => (
            <option key={v} value={v}>{v === 0 ? "不提醒" : "$" + v}</option>
          ))}
        </select>
      </label>
    </div>
  );
}
function EmptyUsage({ snap, bridge, withSoft }: {
  snap: UsageSnapshot; bridge: UsageBridge; withSoft: boolean;
}) {
  return (
    <>
      <div className="empty-state usage-empty">
        <h3>暂无真实用量</h3>
        <p>连接{snap.live ? "模型" : "后端与模型"}并开始工作后，这里按下面维度显示真实消耗。
          {snap.live ? "上方筛选可切换时间与空间。" : ""}</p>
        <div className="dim-row">
          <span>按模型</span><span>按员工</span><span>按任务</span><span>按日</span><span>费用</span>
        </div>
        <div className="next-steps">下一步：<b>1</b> 去连接模型 → <b>2</b> 创建员工派活 → <b>3</b> 回这里看真实消耗与预算。</div>
      </div>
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
          <select className="chip" aria-label="按空间筛选" style={{ minHeight: 44 }}
            value={snap.spaceId} onChange={(e) => bridge.onSpace(e.target.value)}>
            <option value="">全部空间</option>
            {snap.companies.map((c) => (
              <option key={c.spaceId} value={c.spaceId}>{c.name}</option>
            ))}
          </select>
        )}
        <button className="chip" onClick={() => bridge.onRefresh()}>刷新</button>
        {snap.live && d && <button className="chip" onClick={() => bridge.onExport()}>导出 CSV</button>}
      </div>
      {snap.err && <p role="alert" style={{ color: "var(--red)", marginBottom: "var(--sp-3)" }}>{snap.err}</p>}
      {!snap.live
        ? <EmptyUsage snap={snap} bridge={bridge} withSoft />
        : snap.loading && !d
          ? <p className="sub">正在读取真实用量…</p>
          : !d
            ? <EmptyUsage snap={snap} bridge={bridge} withSoft />
            : (
              <>
                {!d.calls && (
                  <p className="sub" style={{ textAlign: "center", margin: "var(--sp-3) 0" }}>
                    这个范围暂无调用记录，下面是真实的零，不放假数字。
                  </p>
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
                          a={`${m.metric} · ${num(m.count)} 次`}
                          b={"均分 " + Number(m.avg).toFixed(3)} />
                      ))}
                </div>
                <Rows title="按模型" rows={d.byModel} bridge={bridge} />
                <Rows title="按员工" rows={d.byBot} bridge={bridge} />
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
                    <Rows title="按日" rows={snap.rep.daily} bridge={bridge} />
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
      <select className="set-sel" aria-label="审批档位" disabled={disabled}
        value={snap.tier} onChange={(e) => bridge.onChange(e.target.value)}>
        {snap.tiers.map(([code, label]) => (
          <option key={code} value={code}>{label}</option>
        ))}
      </select>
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
