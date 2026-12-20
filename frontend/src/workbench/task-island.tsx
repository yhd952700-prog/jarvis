// JARVIS task island: task list + detail for the work page.
//
// List/detail presentation adapted from Paperclip issue/task surfaces
// (MIT, Copyright (c) 2025 Paperclip AI; upstream 76e93e69,
// ui/src/context/LiveUpdatesProvider.tsx task invalidation scope and
// ui/src/components/task-chat/), rendered in JARVIS three-zone form with
// the existing work-* classes — no Paperclip navigation or theme.
// State authority stays with the page store + JarvisAdapter task API
// (GET /v1/tasks, GET /v1/tasks/{id}, POST retry, POST batch cancel,
// POST /v1/goals/assign); the island renders a structured snapshot and
// emits intents. Retry/cancel/detail are offered only in live mode and
// the server remains the permission authority — a rejected action
// surfaces through the page error path, never a local fake success.
// Demo mode is labelled local data and offers only the local
// mark-done intent. No HTML-string channel, no component-local style.
//
// Task market (taskmarket shard C): the same work-page task surface
// also consumes GET /v1/team/market (candidate reputation/load +
// open tasks + review-independence state) with claim / auto-assign
// intents through the single JarvisAdapter channel. No new entry,
// no second state source: the host store owns the snapshot, the
// server stays the assignment authority, and a failed or missing
// market read is shown as-is — never dressed up as an empty market
// or as independent review. Live mode only; demo shows no card.
//
// Workflow run recovery (global3 shard B): the work page also
// consumes GET /v1/workflow/runs + /runs/{id}/recovery-status
// (durable contract {space_id, run_id, workflow_id,
// durable_enabled, state}). Labels come from the page store
// mapping of the backend state verbatim — disabled /
// unavailable / not_started are shown as-is, never dressed up
// as persisted/recovered. Live mode only; demo shows no card.
import React, { useState } from "react";
import { createRoot, type Root } from "react-dom/client";
import { DataTable, type ColumnDef } from "./data-table";
import { RichTextMount } from "./rich-text-mount";

export interface IslandTask {
  id: string;
  title: string;
  status: string;
  statusLabel: string;
  assigneeName: string;
  createdAt: string;
}
export interface IslandTaskDetail {
  title: string;
  statusLabel: string;
  error: string;
  steps: { name: string; statusLabel: string }[];
  runs: { status: string; error: string }[];
  // Peer-review verdicts (V4): projection of task_ledger
  // review_verdict events via GET /v1/tasks/{id} reviews[];
  // empty for tasks never reviewed (zero visual change).
  reviews: { verdictLabel: string; summary: string }[];
}
export interface IslandMarketCandidate {
  id: string;
  name: string;
  scoreLabel: string;
  completedLabel: string;
  failedLabel: string;
  loadLabel: string;
  available: boolean;
}
export interface IslandMarket {
  err: string;
  candidates: IslandMarketCandidate[];
  openTasks: { id: string; title: string; statusLabel: string }[];
  // Host-computed from the backend payload verbatim: independent /
  // not independent / not reported are three distinct labels.
  reviewLabel: string;
}
export interface IslandRecoveryRun {
  id: string;
  name: string;
  statusLabel: string;
  recoveryState: string;
  recoveryLabel: string;
}
export interface TaskSnapshot {
  live: boolean;
  employees: { id: string; name: string }[];
  tasks: IslandTask[];
  statusFilter: string;
  sort: string;
  detail: IslandTaskDetail | null;
  confirmCancelId: string;
  recoveryErr: string;
  recoveryRuns: IslandRecoveryRun[];
  market: IslandMarket | null;
}
export interface TaskBridge {
  onFilter(status: string, sort: string): void;
  onAssign(employeeId: string, text: string): Promise<boolean>;
  onDetail(id: string): void;
  onRetry(id: string): void;
  onCancel(id: string): void;
  onDemoDone(id: string): void;
  onMarketClaim(taskId: string, employeeId: string): void;
  onMarketAutoAssign(taskId: string): void;
  onBatchCancel(ids: string[]): void;
  onBatchDemoDone(ids: string[]): void;
}

const CANCELLABLE = ["pending", "pending_assignment", "running", "reviewing"];

// Twelfth batch A: status filter + sort are real backend query params
// (GET /v1/tasks?status=&sort_by=&sort_order=, seven ledger statuses);
// demo mode filters/sorts its local list and stays labelled local.
const STATUS_FILTERS: [string, string][] = [
  ["", "全部"], ["pending_assignment", "待指派"], ["pending", "待执行"],
  ["running", "执行中"], ["reviewing", "复核中"], ["completed", "已完成"],
  ["failed", "失败"], ["cancelled", "已取消"],
];
const SORTS: [string, string][] = [
  ["newest", "最新创建"], ["oldest", "最早创建"],
  ["updated", "最近更新"], ["title", "按标题"],
];

function TaskFilterBar({ snap, bridge }: { snap: TaskSnapshot; bridge: TaskBridge }) {
  return (
    <div className="work-form" role="group" aria-label="任务状态筛选">
      {STATUS_FILTERS.map(([value, label]) => (
        <button key={value || "all"} className="chip" type="button"
          aria-pressed={snap.statusFilter === value}
          onClick={() => bridge.onFilter(value, snap.sort)}>
          {label}
        </button>
      ))}
      <select aria-label="任务排序" value={snap.sort}
        onChange={(e) => bridge.onFilter(snap.statusFilter, e.target.value)}>
        {SORTS.map(([value, label]) => (
          <option key={value} value={value}>{label}</option>
        ))}
      </select>
    </div>
  );
}

function TaskForm({ snap, bridge }: { snap: TaskSnapshot; bridge: TaskBridge }) {
  const [employeeId, setEmployeeId] = useState("");
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  if (!snap.employees.length)
    return <p className="sub">先创建一位 AI 员工，再派任务。</p>;
  const selected = snap.employees.some((e) => e.id === employeeId)
    ? employeeId
    : snap.employees[0].id;
  async function assign() {
    const value = text.trim();
    if (!value || busy) return;
    setBusy(true);
    try {
      if (await bridge.onAssign(selected, value)) setText("");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="work-form">
      <select
        aria-label="选择员工"
        value={selected}
        onChange={(e) => setEmployeeId(e.target.value)}
      >
        {snap.employees.map((e) => (
          <option key={e.id} value={e.id}>{e.name}</option>
        ))}
      </select>
      <input
        placeholder="派一个任务，例如：整理本周客户询盘"
        aria-label="任务内容"
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.nativeEvent.isComposing) void assign();
        }}
      />
      <button className="chip" disabled={busy} onClick={() => void assign()}>
        派任务
      </button>
    </div>
  );
}

function MarketSection({ snap, bridge }: { snap: TaskSnapshot; bridge: TaskBridge }) {
  const [employeeId, setEmployeeId] = useState("");
  const market = snap.market;
  if (!snap.live || !market) return null;
  const selected = market.candidates.some((c) => c.id === employeeId)
    ? employeeId
    : (market.candidates.find((c) => c.available) || market.candidates[0] || { id: "" }).id;
  const selectedCandidate = market.candidates.find((c) => c.id === selected);
  return (
    <div className="card" style={{ marginBottom: 12 }}>
      <div className="k">任务市场</div>
      {market.err ? (
        <div className="work-row">
          <div>
            任务市场读取失败
            <small>{market.err}</small>
          </div>
        </div>
      ) : (
        <>
          <div className="work-row">
            <div>
              审查独立性
              <small>{market.reviewLabel}</small>
            </div>
          </div>
          {market.candidates.length ? (
            market.candidates.map((c) => (
              <div className="work-row" key={c.id}>
                <div>
                  <b>{c.name}</b>
                  <small>
                    {"信誉分 " + c.scoreLabel}
                    {" · 完成 " + c.completedLabel}
                    {" · 失败 " + c.failedLabel}
                    {" · 当前负载 " + c.loadLabel}
                    {c.available ? "" : " · 当前不可认领"}
                  </small>
                </div>
              </div>
            ))
          ) : (
            <div className="work-row">
              <div>
                暂无候选员工
                <small>后端未返回可认领的员工。</small>
              </div>
            </div>
          )}
          {market.openTasks.length ? (
            <>
              <div className="work-form">
                <select
                  aria-label="认领员工"
                  value={selected}
                  onChange={(e) => setEmployeeId(e.target.value)}
                >
                  {market.candidates.map((c) => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
                <span className="sub">开放任务可认领给所选员工，或自动派工。</span>
              </div>
              {market.openTasks.map((t) => (
                <div className="work-row" key={t.id}>
                  <div>
                    <b>{t.title}</b>
                    <small>{t.statusLabel}</small>
                  </div>
                  <div className="work-acts">
                    <button
                      className="chip"
                      disabled={!selected || !selectedCandidate?.available}
                      onClick={() => bridge.onMarketClaim(t.id, selected)}
                    >
                      认领
                    </button>
                    <button
                      className="chip"
                      onClick={() => bridge.onMarketAutoAssign(t.id)}
                    >
                      自动派工
                    </button>
                  </div>
                </div>
              ))}
            </>
          ) : (
            <div className="work-row">
              <div>
                暂无开放任务
                <small>有待指派任务时会出现在这里。</small>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

function TaskList({ snap, bridge }: { snap: TaskSnapshot; bridge: TaskBridge }) {
  return (
    <>
      <TaskForm snap={snap} bridge={bridge} />
      <MarketSection snap={snap} bridge={bridge} />
      <TaskFilterBar snap={snap} bridge={bridge} />
      <div className="card">
        <DataTable<IslandTask>
          ariaLabel="任务表"
          data={snap.tasks}
          getRowId={(t) => t.id}
          filterPlaceholder="筛选任务…"
          emptyText={snap.statusFilter ? "暂无此状态的任务" : "暂无任务"}
          selectable={(t) => snap.live
            ? CANCELLABLE.includes(t.status) : t.status !== "completed"}
          bulkActions={snap.live
            ? [{ label: "批量取消", onRun: bridge.onBatchCancel }]
            : [{ label: "批量标记完成", onRun: bridge.onBatchDemoDone }]}
          columns={taskColumns(snap, bridge)}
        />
      </div>
      {snap.detail && (
        <div className="card" style={{ marginTop: "var(--sp-3)" }}>
          <div className="k">任务详情</div>
          <div className="work-row">
            <div>
              <b>{snap.detail.title}</b>
              <small>
                {snap.detail.statusLabel}
                {snap.detail.error ? " · " + snap.detail.error : ""}
              </small>
            </div>
          </div>
          {snap.detail.steps.map((s, i) => (
            <div className="work-row" key={"s" + i}>
              <div>
                {s.name}
                <small>{s.statusLabel}</small>
              </div>
            </div>
          ))}
          {(snap.detail.reviews || []).map((r, i) => (
            <div className="work-row" key={"v" + i}>
              <div>
                审查辩论 · {r.verdictLabel}
                <small><RichTextMount text={r.summary} /></small>
              </div>
            </div>
          ))}
          {snap.detail.runs.map((r, i) => (
            <div className="work-row" key={"r" + i}>
              <div>
                执行记录
                <small>
                  {r.status}
                  {r.error ? " · " + r.error : ""}
                </small>
              </div>
            </div>
          ))}
        </div>
      )}
      {snap.live && (snap.recoveryRuns.length || snap.recoveryErr) ? (
        <div className="card" style={{ marginTop: "var(--sp-3)" }}>
          <div className="k">流程运行恢复</div>
          {snap.recoveryErr ? (
            <div className="work-row">
              <div>
                恢复状态读取失败
                <small>{snap.recoveryErr}</small>
              </div>
            </div>
          ) : (
            snap.recoveryRuns.map((r) => (
              <div className="work-row" key={r.id}>
                <div>
                  <b>{r.name}</b>
                  <small>
                    {r.statusLabel}
                    {" · "}
                    <span data-recovery-state={r.recoveryState}>
                      {r.recoveryLabel}
                    </span>
                  </small>
                </div>
              </div>
            ))
          )}
        </div>
      ) : null}
    </>
  );
}

function taskColumns(
  snap: TaskSnapshot, bridge: TaskBridge,
): ColumnDef<IslandTask, any>[] {
  return [
    { accessorKey: "title", header: "任务" },
    { accessorKey: "statusLabel", header: "状态" },
    { accessorKey: "assigneeName", header: "员工",
      cell: ({ getValue }) => getValue() || "—" },
    { accessorKey: "createdAt", header: "创建时间",
      cell: ({ getValue }) => getValue() || "—" },
    { id: "acts", header: "操作", enableSorting: false,
      enableGlobalFilter: false,
      cell: ({ row }) => {
        const t = row.original;
        return (
          <div className="work-acts">
            {snap.live ? (
              <>
                <button className="chip" onClick={() => bridge.onDetail(t.id)}>
                  详情
                </button>
                {t.status === "failed" && (
                  <button className="chip" onClick={() => bridge.onRetry(t.id)}>
                    重试
                  </button>
                )}
                {CANCELLABLE.includes(t.status) && (
                  <button className="chip" onClick={() => bridge.onCancel(t.id)}>
                    {snap.confirmCancelId === t.id ? "确认取消" : "取消"}
                  </button>
                )}
              </>
            ) : (
              <button className="chip" onClick={() => bridge.onDemoDone(t.id)}>
                {t.status === "completed" ? "已完成" : "标记完成"}
              </button>
            )}
          </div>
        );
      } },
  ];
}

const roots = new Map<string, Root>();
export function renderTaskIsland(
  id: string,
  snap: TaskSnapshot,
  bridge: TaskBridge,
): boolean {
  const el = document.getElementById(id);
  if (!el) return false;
  let root = roots.get(id);
  if (root && !el.firstChild) {
    try {
      root.unmount();
    } catch {
      /* already gone */
    }
    roots.delete(id);
    root = undefined;
  }
  if (!root || (root as any)._jcEl !== el) {
    if (root) {
      try {
        root.unmount();
      } catch {
        /* container already replaced */
      }
    }
    root = createRoot(el);
    (root as any)._jcEl = el;
    roots.set(id, root);
  }
  root.render(<TaskList snap={snap} bridge={bridge} />);
  return true;
}
