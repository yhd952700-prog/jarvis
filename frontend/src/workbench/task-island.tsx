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
// Workflow run recovery (global3 shard B): the work page also
// consumes GET /v1/workflow/runs + /runs/{id}/recovery-status
// (durable contract {space_id, run_id, workflow_id,
// durable_enabled, state}). Labels come from the page store
// mapping of the backend state verbatim — disabled /
// unavailable / not_started are shown as-is, never dressed up
// as persisted/recovered. Live mode only; demo shows no card.
import React, { useState } from "react";
import { createRoot, type Root } from "react-dom/client";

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
  detail: IslandTaskDetail | null;
  confirmCancelId: string;
  recoveryErr: string;
  recoveryRuns: IslandRecoveryRun[];
}
export interface TaskBridge {
  onAssign(employeeId: string, text: string): Promise<boolean>;
  onDetail(id: string): void;
  onRetry(id: string): void;
  onCancel(id: string): void;
  onDemoDone(id: string): void;
}

const CANCELLABLE = ["pending", "pending_assignment", "running", "reviewing"];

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

function TaskList({ snap, bridge }: { snap: TaskSnapshot; bridge: TaskBridge }) {
  return (
    <>
      <TaskForm snap={snap} bridge={bridge} />
      {!snap.tasks.length ? (
        <div className="empty-state">
          <h3>暂无任务</h3>
          <p></p>
        </div>
      ) : (
        <div className="card">
          {snap.tasks.map((t) => (
            <div className="work-row" key={t.id}>
              <div>
                <b>{t.title}</b>
                <small>
                  {t.statusLabel}
                  {t.assigneeName ? " · " + t.assigneeName : ""}
                  {t.createdAt ? " · " + t.createdAt : ""}
                </small>
              </div>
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
            </div>
          ))}
        </div>
      )}
      {snap.detail && (
        <div className="card" style={{ marginTop: 12 }}>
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
        <div className="card" style={{ marginTop: 12 }}>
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
