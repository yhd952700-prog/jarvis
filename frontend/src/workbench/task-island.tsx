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
// Drag board (fe-preview B): @dnd-kit/core single drag authority;
// manual transitions only, system states reject drops honestly.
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
// External requests (capability round 2 shard C): the same work
// page consumes GET /v1/external-requests/status + POST register /
// request-send-approval through the single adapter channel. Trade
// is one configured profile; the card is generic. Sending only
// creates an approval; approved means ready-to-send, never sent.
// Workflow run recovery (global3 shard B): the work page also
// consumes GET /v1/workflow/runs + /runs/{id}/recovery-status
// (durable contract {space_id, run_id, workflow_id,
// durable_enabled, state}). Labels come from the page store
// mapping of the backend state verbatim — disabled /
// unavailable / not_started are shown as-is, never dressed up
// as persisted/recovered. Live mode only; demo shows no card.
import React, { useEffect, useRef, useState } from "react";
import { FormSelect } from "./form-island";
import { COPY, TASK_STATUS_LABEL } from "./copy";
import { createRoot, type Root } from "react-dom/client";
import { DataTable, type BatchResult, type ColumnDef } from "./data-table";
import { RichTextMount } from "./rich-text-mount";
import { EmptyState, VerificationLine, type VerificationSnap } from "./state-island";
import { ActionPanel, type OrgAction, type OrgActionFn }
  from "./org-stage-island";
import { F_TASK_ACTIONS } from "./iface-f-actions";
import { G_TASK_ACTIONS } from "./iface-g-actions";
import { H_TASK_ACTIONS } from "./iface-h-actions";
import { I_TASK_ACTIONS } from "./iface-i-actions";

import {
  DndContext,
  DragOverlay,
  useDraggable,
  useDroppable,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import {
  JARVIS_DND_INSTRUCTIONS,
  jarvisCollisionDetection,
  jarvisDndAnnouncements,
  useJarvisDndSensors,
} from "./dnd-shared";

export interface IslandTask {
  id: string;
  title: string;
  status: string;
  statusLabel: string;
  assigneeName: string;
  assigneeId: string;
  createdAt: string;
  // Priority scheduling label from the host snapshot (backend
  // canonical tier + effective tier when aging promoted it).
  priorityLabel?: string;
  // Host outcome projection (W1): statusLabel is outcome.label;
  // error/humanHold ride along verbatim, never derived island-side.
  error?: string | null;
  humanHold?: boolean;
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
  // Backend verification conclusion projection; null/absent when the
  // detail payload carries no verification field (never fabricated).
  verification?: VerificationSnap | null;
  // Host outcome projection (W1): badge label/state, result body
  // (null = backend returned none, shown honestly), artifact names,
  // and the manual-takeover hold. Absent on old/demo snapshots.
  outcomeState?: string;
  outcomeLabel?: string;
  resultText?: string | null;
  artifacts?: (string | {
    name?: string; title?: string; path?: string; url?: string;
  })[];
  humanHold?: boolean;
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
  openTasks: { id: string; title: string; statusLabel: string; priorityLabel?: string }[];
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
export interface IslandInquiryItem {
  id: string; statusLabel: string; contact: string;
  belowFloor: boolean; lineLabel: string;
}
export interface IslandInquiry {
  err: string; configured: boolean; noSpace?: boolean;
  summaryLabel: string;
  items: IslandInquiryItem[];
}
export interface TaskSnapshot {
  live: boolean;
  employees: { id: string; name: string }[];
  tasks: IslandTask[];
  // Backend total across pages; tasks holds loaded pages only.
  total?: number;
  loadingMore?: boolean;
  confirmBatch?: number;
  batchResult?: { label: string; result: BatchResult } | null;
  statusFilter: string;
  sort: string;
  detail: IslandTaskDetail | null;
  confirmCancelId: string;
  recoveryErr: string;
  recoveryRuns: IslandRecoveryRun[];
  market: IslandMarket | null;
  inquiry: IslandInquiry | null;
}
export interface TaskBridge {
  onFilter(status: string, sort: string): void;
  onAssign(employeeId: string, text: string): Promise<boolean>;
  onDetail(id: string): void;
  onCloseDetail?(): void;
  onRetry(id: string): void;
  onCancel(id: string): void;
  onDemoDone(id: string): void;
  onReassign(id: string, employeeId: string): Promise<boolean>;
  onSetStatus(id: string, status: string): Promise<boolean>;
  onMarketClaim(taskId: string, employeeId: string): void;
  onMarketAutoAssign(taskId: string): void;
  onBatchCancel(ids: string[]): Promise<BatchResult | void>;
  onBatchDemoDone(ids: string[]): BatchResult;
  onLoadMoreTasks?(): void;
  onRetryBatch?(ids: string[]): void;
  onCloseBatchResult?(): void;
  // Workflow graph editor (global29 shard C): backend definition
  // truth via adapter single channel; save rejects on failure.
  onLoadWorkflowGraph?(): Promise<IslandWorkflowGraphData>;
  onSaveWorkflowGraph?(
    defId: string,
    payload: Record<string, unknown>,
    expectedVersion: number,
  ): Promise<IslandWorkflowDefinition>;
  onInquiryCreate(text: string): Promise<boolean>;
  onInquiryRequestSend(id: string): void;
  onTeamAction?: OrgActionFn;
  onEAction?: OrgActionFn;
  // iface338 F: briefing/radar + scheduler/task-ledger panel.
  onFAction?: OrgActionFn;
  // iface338 G: approval center management panel.
  onGAction?: OrgActionFn;
  // iface338 H: plans/goals + projects + evidence panel.
  onHAction?: OrgActionFn;
  // iface338 I: teach recordings/drafts + external requests panel.
  onIAction?: OrgActionFn;
}

const CANCELLABLE = ["pending", "pending_assignment", "running", "reviewing"];

// Twelfth batch A: status filter + sort are real backend query params
// (GET /v1/tasks?status=&sort_by=&sort_order=, seven ledger statuses);
// demo mode filters/sorts its local list and stays labelled local.
// 状态说法唯一权威在 copy.ts 按域注册表；筛选顺序即注册表顺序。
const STATUS_FILTERS: [string, string][] = [
  ["", "全部"],
  ...(Object.entries(TASK_STATUS_LABEL) as [string, string][]),
];
const SORTS: [string, string][] = [
  ["priority", "重要先做"], ["newest", "最新创建"], ["oldest", "最早创建"],
  ["updated", "最近更新"], ["title", "按标题"],
];

// Manual-takeover tag: token class only (set-tag), non-interactive
// span so 44px touch targets around it are untouched.
function HumanHoldTag() {
  return (
    <span className="set-tag" data-human-hold="1">
      已人工接管 · 自动执行已停
    </span>
  );
}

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
      <FormSelect aria-label="任务排序" value={snap.sort}
        onValueChange={(v) => bridge.onFilter(snap.statusFilter, v)}>
        {SORTS.map(([value, label]) => (
          <option key={value} value={value}>{label}</option>
        ))}
      </FormSelect>
    </div>
  );
}

function TaskForm({ snap, bridge }: { snap: TaskSnapshot; bridge: TaskBridge }) {
  const [employeeId, setEmployeeId] = useState("");
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  if (!snap.employees.length)
    return <p className="sub">先创建一位 AI 员工，再派任务。</p>;
  const selected = snap.employees.some((e) => e.id === employeeId)
    ? employeeId
    : snap.employees[0].id;
  async function assign() {
    const value = text.trim();
    if (busy) return;
    if (!value) { setErr("先写任务内容，再点派任务。"); return; }
    setErr("");
    setBusy(true);
    try {
      if (await bridge.onAssign(selected, value)) setText("");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
    <div className="work-form task-form">
      <FormSelect
        aria-label="选择员工"
        value={selected}
        onValueChange={(v) => setEmployeeId(v)}
       searchable>
        {snap.employees.map((e) => (
          <option key={e.id} value={e.id}>{e.name}</option>
        ))}
      </FormSelect>
      <input
        placeholder="派一个任务，例如：整理本周客户询盘"
        aria-label="任务内容"
        value={text}
        aria-invalid={err ? true : undefined}
        onChange={(e) => { setText(e.target.value); if (err) setErr(""); }}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.nativeEvent.isComposing) void assign();
        }}
      />
      <button className="chip" disabled={busy} onClick={() => void assign()}>
        派任务
      </button>
    </div>
    {err && <p className="dnd-error work-form-err" role="alert">{err}</p>}
    </>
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
    <div className="card jc-card-mb">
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
                <FormSelect searchable
                  aria-label="认领员工"
                  value={selected}
                  onValueChange={(v) => setEmployeeId(v)}
                >
                  {market.candidates.map((c) => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </FormSelect>
                <span className="sub">开放任务可认领给所选员工，或自动派工。</span>
              </div>
              {market.openTasks.map((t) => (
                <div className="work-row" key={t.id}>
                  <div>
                    <b>{t.title}</b>
                    <small>{t.statusLabel}{t.priorityLabel ? " · " + t.priorityLabel : ""}</small>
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

function InquirySection({ snap, bridge }: { snap: TaskSnapshot; bridge: TaskBridge }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const inquiry = snap.inquiry;
  if (!snap.live || !inquiry) return null;
  async function create() {
    const value = text.trim();
    if (busy) return;
    if (!value) { setErr("先粘贴外部请求文本，再登记。"); return; }
    setErr("");
    setBusy(true);
    try {
      if (await bridge.onInquiryCreate(value)) setText("");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="card jc-card-mb">
      <div className="k">外部请求</div>
      {inquiry.err ? (
        <div className="work-row">
          <div>外部请求读取失败<small>{inquiry.err}</small></div>
        </div>
      ) : inquiry.noSpace ? (
        <div className="work-row">
          <div>先选择一个空间
            <small>外部请求按空间隔离，先在左栏选具体空间再登记，不显示假数据。</small>
          </div>
          <span className="set-tag">未选空间</span>
        </div>
      ) : !inquiry.configured ? (
        <div className="work-row">
          <div>尚未配置目录
            <small>先为当前空间配置目录与定价，粘贴的请求才能匹配出草稿。</small>
          </div>
          <span className="set-tag">未配置</span>
        </div>
      ) : (
        <>
          <div className="work-row">
            <div>请求处理<small>{inquiry.summaryLabel}</small></div>
          </div>
          <div className="work-form">
            <input placeholder="粘贴外部请求文本（询盘/咨询）"
              aria-label="外部请求文本" value={text}
              aria-invalid={err ? true : undefined}
              onChange={(e) => { setText(e.target.value); if (err) setErr(""); }} />
            <button className="chip" disabled={busy}
              onClick={() => void create()}>登记并出草稿</button>
          </div>
          {err && <p className="dnd-error work-form-err" role="alert">{err}</p>}
          {inquiry.items.length ? inquiry.items.map((r) => (
            <div className="work-row" key={r.id}>
              <div>
                <b>{r.contact || "外部请求"}</b>
                <small>{r.statusLabel + (r.lineLabel ? " · " + r.lineLabel : "")
                  + (r.belowFloor ? " · 破底线标红" : "")}</small>
              </div>
              <div className="work-acts">
                <button className="chip" disabled={r.belowFloor}
                  onClick={() => bridge.onInquiryRequestSend(r.id)}>
                  申请发送审批
                </button>
              </div>
            </div>
          )) : (
            <div className="work-row">
              <div>暂无外部请求<small>粘贴文本登记后，草稿与跟进会出现在这里。</small></div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

/* ---------- drag board ---------- */

// Manual status transitions a person may set by dragging. Running /
// reviewing / completed / failed belong to execution and
// verification; they are never drop targets.
const MANUAL_TARGETS: Record<string, string[]> = {
  pending_assignment: ["pending", "cancelled"],
  pending: ["pending_assignment", "cancelled"],
  running: ["cancelled"],
  reviewing: ["cancelled"],
  failed: [],
  completed: [],
  cancelled: [],
};
const REASSIGNABLE = ["pending_assignment", "pending", "failed"];
interface TaskOverride {
  status?: string;
  assigneeId?: string;
  assigneeName?: string;
}

function EmployeeDrop({
  employee,
}: {
  employee: { id: string; name: string };
}) {
  const { isOver, setNodeRef } = useDroppable({
    id: "emp:" + employee.id,
    data: { kind: "employee", employeeId: employee.id },
  });
  return (
    <span
      ref={setNodeRef}
      className={"dnd-drop dnd-emp" + (isOver ? " is-over" : "")}
      data-dnd-employee={employee.id}
    >
      {employee.name}
    </span>
  );
}

function TaskCard({
  task,
  snap,
  pending,
  onReassign,
  onSetStatus,
  onDetail,
}: {
  task: IslandTask;
  snap: TaskSnapshot;
  pending: boolean;
  onReassign: (task: IslandTask, employeeId: string) => void;
  onSetStatus: (task: IslandTask, status: string) => void;
  onDetail: (id: string) => void;
}) {
  const draggable = (MANUAL_TARGETS[task.status] || []).length > 0
    || REASSIGNABLE.includes(task.status);
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id: "task:" + task.id,
    data: { kind: "task", taskId: task.id },
    disabled: !draggable || pending,
  });
  const targets = MANUAL_TARGETS[task.status] || [];
  return (
    <div
      ref={setNodeRef}
      className={"dnd-card" + (isDragging ? " is-dragging" : "")}
      data-dnd-task={task.id}
    >
      <div className="dnd-card-head">
        <button type="button" className="work-task-open"
          title="查看任务详情" aria-label={"查看任务「" + task.title + "」详情"}
          onClick={() => onDetail(task.id)}>
          <span>{task.title}</span>
          <span aria-hidden="true">›</span>
        </button>
        <button
          type="button"
          className="dnd-handle"
          disabled={!draggable || pending}
          aria-label={"拖动任务「" + task.title + "」改派或改状态"}
          title={draggable
            ? "拖到员工改派，拖到状态列改状态"
            : "这个状态不能拖动改动"}
          {...attributes}
          {...listeners}
        >
          ⠿
        </button>
      </div>
      <small>
        {task.humanHold ? "你（人工接管）" : task.assigneeName || "未指派"}
        {task.priorityLabel ? " · " + task.priorityLabel : ""}
        {task.createdAt ? " · " + task.createdAt : ""}
        {pending ? " · 保存中…" : ""}
      </small>
      {task.humanHold && <small><HumanHoldTag /></small>}
      {task.error && <small>{task.error}</small>}
      {(REASSIGNABLE.includes(task.status) || targets.length > 0) && (
        <div className="dnd-card-acts">
          {REASSIGNABLE.includes(task.status) && snap.employees.length > 0 && (
            <FormSelect searchable
              aria-label={"改派任务「" + task.title + "」"}
              value=""
              disabled={pending}
              onValueChange={(v) => {
                if (v) onReassign(task, v);
              }}
            >
              <option value="">改派给…</option>
              {snap.employees
                .filter((e) => e.id !== task.assigneeId)
                .map((e) => (
                  <option key={e.id} value={e.id}>{e.name}</option>
                ))}
            </FormSelect>
          )}
          {targets.length > 0 && (
            <FormSelect
              aria-label={"改任务「" + task.title + "」状态"}
              value=""
              disabled={pending}
              onValueChange={(v) => {
                if (v) onSetStatus(task, v);
              }}
            >
              <option value="">改状态…</option>
              {targets.map((st) => (
                <option key={st} value={st}>{TASK_STATUS_LABEL[st]}</option>
              ))}
            </FormSelect>
          )}
        </div>
      )}
    </div>
  );
}

function StatusColumn({
  status,
  tasks,
  snap,
  pendingIds,
  onReassign,
  onSetStatus,
  onDetail,
}: {
  status: string;
  tasks: IslandTask[];
  snap: TaskSnapshot;
  pendingIds: Set<string>;
  onReassign: (task: IslandTask, employeeId: string) => void;
  onSetStatus: (task: IslandTask, status: string) => void;
  onDetail: (id: string) => void;
}) {
  const manual = ["pending_assignment", "pending", "cancelled"]
    .includes(status);
  const { isOver, setNodeRef } = useDroppable({
    id: "col:" + status,
    data: { kind: "column", status },
  });
  return (
    <section
      ref={setNodeRef}
      className={"dnd-col" + (isOver ? " is-over" : "")
        + (manual ? "" : " is-system")}
      data-dnd-column={status}
      aria-label={TASK_STATUS_LABEL[status] + "列"}
    >
      <div className="dnd-col-head">
        <b>{TASK_STATUS_LABEL[status]}</b>
        <span>{tasks.length}</span>
      </div>
      {!manual && <p className="dnd-col-note">系统状态，不能拖入</p>}
      {tasks.map((t) => (
        <TaskCard
          key={t.id}
          task={t}
          snap={snap}
          pending={pendingIds.has(t.id)}
          onReassign={onReassign}
          onSetStatus={onSetStatus}
          onDetail={onDetail}
        />
      ))}
      {!tasks.length && <p className="dnd-col-note">暂无</p>}
    </section>
  );
}

function TaskBoard({ snap, bridge }: { snap: TaskSnapshot; bridge: TaskBridge }) {
  const sensors = useJarvisDndSensors();
  const [overrides, setOverrides] = useState<Record<string, TaskOverride>>({});
  const [pendingIds, setPendingIds] = useState<Set<string>>(new Set());
  const [error, setError] = useState("");
  const [activeId, setActiveId] = useState("");
  const tasks = snap.tasks.map((t) => {
    const o = overrides[t.id];
    if (!o) return t;
    // Optimistic move only: statusLabel is the host outcome label
    // and is never rewritten island-side; 保存中 + rollback cover
    // the in-flight state until the host snapshot lands.
    return {
      ...t,
      status: o.status ?? t.status,
      assigneeId: o.assigneeId ?? t.assigneeId,
      assigneeName: o.assigneeName ?? t.assigneeName,
    };
  });
  const labelOf = (id: string) => {
    if (id.startsWith("task:"))
      return "任务「" + (tasks.find((t) => t.id === id.slice(5))?.title ?? "") + "」";
    if (id.startsWith("emp:"))
      return "员工" + (snap.employees.find((e) => e.id === id.slice(4))?.name ?? "");
    if (id.startsWith("col:"))
      return (TASK_STATUS_LABEL[id.slice(4)] ?? "") + "列";
    return id;
  };

  async function save(
    task: IslandTask,
    override: TaskOverride,
    call: () => Promise<boolean>,
  ) {
    setError("");
    setOverrides((prev) => ({ ...prev, [task.id]: override }));
    setPendingIds((prev) => new Set(prev).add(task.id));
    let ok = false;
    try {
      ok = await call();
    } catch {
      ok = false;
    }
    setPendingIds((prev) => {
      const next = new Set(prev);
      next.delete(task.id);
      return next;
    });
    if (!ok) {
      // Roll the optimistic card back; the host error banner carries
      // the server's reason.
      setOverrides((prev) => {
        const next = { ...prev };
        delete next[task.id];
        return next;
      });
      setError("保存失败，任务「" + task.title + "」已回到原处。");
    }
  }

  function reassign(task: IslandTask, employeeId: string) {
    const employee = snap.employees.find((e) => e.id === employeeId);
    if (!employee) return;
    if (!REASSIGNABLE.includes(task.status)) {
      setError("任务「" + task.title + "」正在执行或已结束，不能改派。");
      return;
    }
    if (employeeId === task.assigneeId) return;
    void save(
      task,
      { assigneeId: employee.id, assigneeName: employee.name },
      () => bridge.onReassign(task.id, employee.id),
    );
  }

  function setStatus(task: IslandTask, status: string) {
    if (status === task.status) return;
    if (!(MANUAL_TARGETS[task.status] || []).includes(status)) {
      setError(
        "「" + (TASK_STATUS_LABEL[status] ?? status)
        + "」由执行和验证决定，不能拖动改成这个状态。",
      );
      return;
    }
    if (status === "pending" && !task.assigneeId && !task.assigneeName) {
      setError("任务「" + task.title + "」还没有负责人，先拖到员工改派。");
      return;
    }
    void save(task, { status }, () => bridge.onSetStatus(task.id, status));
  }

  function onDragStart(event: DragStartEvent) {
    setActiveId(String(event.active.id));
    setError("");
  }
  function onDragEnd(event: DragEndEvent) {
    setActiveId("");
    const taskId = String(event.active.data.current?.taskId ?? "");
    const task = tasks.find((t) => t.id === taskId);
    const over = event.over;
    if (!task || !over) return;
    const data = over.data.current || {};
    if (data.kind === "employee") reassign(task, String(data.employeeId));
    else if (data.kind === "column") setStatus(task, String(data.status));
  }

  const activeTask = tasks.find((t) => "task:" + t.id === activeId);
  return (
    <DndContext
      sensors={sensors}
      collisionDetection={jarvisCollisionDetection}
      onDragStart={onDragStart}
      onDragEnd={onDragEnd}
      onDragCancel={() => setActiveId("")}
      accessibility={{
        announcements: jarvisDndAnnouncements(labelOf),
        screenReaderInstructions: { draggable: JARVIS_DND_INSTRUCTIONS },
      }}
    >
      {!tasks.length && (
        <EmptyState variant="page" title="暂无任务"
          text="在上方派第一个任务，它会按状态出现在这块看板上；点任务标题可看详情。" />
      )}
      <p className="sub dnd-hint">
        把任务卡拖到员工身上改派，拖到状态列改状态；
        执行中、复核中、已完成、失败由系统和验证决定，不能拖入。
        {!snap.live && "未连接后端：拖动只改本机数据。"}
      </p>
      {snap.employees.length > 0 && (
        <div className="dnd-emp-strip" aria-label="拖到员工改派">
          <span className="sub">改派给：</span>
          {snap.employees.map((e) => (
            <EmployeeDrop key={e.id} employee={e} />
          ))}
        </div>
      )}
      {error && <p className="dnd-error" role="alert">{error}</p>}
      <div className="dnd-cols">
        {STATUS_FILTERS.filter(([v]) => v).map(([status]) => (
          <StatusColumn
            key={status}
            status={status}
            tasks={tasks.filter((t) => t.status === status)}
            snap={snap}
            pendingIds={pendingIds}
            onReassign={reassign}
            onSetStatus={setStatus}
            onDetail={bridge.onDetail}
          />
        ))}
      </div>
      <DragOverlay>
        {activeTask ? (
          <div className="dnd-card dnd-overlay"><b>{activeTask.title}</b></div>
        ) : null}
      </DragOverlay>
    </DndContext>
  );
}

// Board/list choice survives host re-renders (the host replaces the
// island mount node on every reload, which remounts this island).
let boardView = false;

/* ---------- workflow graph editor entry (global29 shard C) ---------- */
// Work-page entry to the xyflow lazy chunk editor. Backend
// definition is the sole truth (GET /v1/workflow/definitions via
// the host bridge/adapter single channel); the chunk only edits a
// presentation draft, saving PUTs with expected_version and a
// failure (409 stale / validation / Space gate) is shown verbatim
// with the draft kept — never a fake success. Live mode only;
// definitions + chunk load only when Hughes opens the editor, so
// the first-screen bundle and work page stay free of xyflow.
export interface IslandWorkflowNode {
  id: string; type: string; name: string;
  config?: Record<string, unknown>;
  position?: { x: number; y: number };
}
export interface IslandWorkflowEdge {
  id?: string; from: string; to: string;
  condition?: Record<string, unknown> | null;
}
export interface IslandWorkflowDefinition {
  def_id: string; name: string; description: string; enabled: boolean;
  version: number; schema_version: number; space_id: string;
  nodes: IslandWorkflowNode[]; edges: IslandWorkflowEdge[];
  variables: Record<string, unknown>;
  triggers: Array<Record<string, unknown>>;
}
export interface IslandWorkflowGraphData {
  definitions: IslandWorkflowDefinition[];
  nodeTypes: Array<{ type: string; label: string }>;
}

interface WorkflowEditorModule {
  mountWorkflow(el: HTMLElement, props: {
    graphKey: string;
    graph: { nodes: IslandWorkflowNode[]; edges: IslandWorkflowEdge[] };
    nodeTypes: Array<{ type: string; label: string }>;
    availWidth: number;
  }, bridge: {
    onChange(graph: {
      nodes: IslandWorkflowNode[]; edges: IslandWorkflowEdge[];
    }): void;
  }): { update(props: unknown): void; unmount(): void };
}
let workflowEditorModule: Promise<WorkflowEditorModule> | null = null;
function loadWorkflowEditor(): Promise<WorkflowEditorModule> {
  if (!workflowEditorModule) {
    let base = window.location.pathname.replace(/\/index\.html$/, "/");
    if (!base.endsWith("/")) base += "/";
    workflowEditorModule = import(
      /* @vite-ignore */ base + "assets/org-flow.js"
    ) as Promise<WorkflowEditorModule>;
    workflowEditorModule.catch(() => { workflowEditorModule = null; });
  }
  return workflowEditorModule;
}

// Editor state survives host re-renders (mount node replaced on
// every reload, same pattern as boardView above).
const wfCache: {
  open: boolean; loading: boolean; saving: boolean;
  data: IslandWorkflowGraphData | null;
  selectedId: string; draft: {
    nodes: IslandWorkflowNode[]; edges: IslandWorkflowEdge[];
  } | null;
  dirty: boolean; err: string; status: string; chunkErr: string;
  mountedKey: string;
  hostEl: HTMLElement | null;
  handle: { unmount(): void } | null;
} = {
  open: false, loading: false, saving: false, data: null,
  selectedId: "", draft: null, dirty: false, err: "", status: "",
  chunkErr: "", mountedKey: "", hostEl: null, handle: null,
};

function WorkflowGraphSection({ snap, bridge }: {
  snap: TaskSnapshot; bridge: TaskBridge;
}) {
  const [, setTick] = useState(0);
  const bump = () => setTick((t) => t + 1);
  // Persistent editor host: the island re-renders on poll and the
  // placeholder node is replaced; moving one host element (with its
  // xyflow root) into the live placeholder preserves editor state.
  // Only the visible placeholder (desktop vs mobile island) owns it.
  function attachHost(el: HTMLDivElement | null) {
    if (!el || !el.clientWidth) return;
    if (!wfCache.hostEl) {
      wfCache.hostEl = document.createElement("div");
      wfCache.hostEl.setAttribute("data-workflow-editor-host", "1");
    }
    if (wfCache.hostEl.parentElement !== el) {
      el.appendChild(wfCache.hostEl);
    }
  }
  if (!snap.live || !bridge.onLoadWorkflowGraph
      || !bridge.onSaveWorkflowGraph) return null;
  const data = wfCache.data;
  const selected = data?.definitions.find(
    (d) => d.def_id === wfCache.selectedId) || null;

  useEffect(() => {
    if (wfCache.open && wfCache.data && selected) mountChunk();
  });
  async function openEditor() {
    wfCache.open = true; wfCache.err = ""; bump();
    if (wfCache.data) { mountChunk(); return; }
    wfCache.loading = true; bump();
    try {
      const loaded = await bridge.onLoadWorkflowGraph!();
      wfCache.data = loaded;
      const first = loaded.definitions[0] || null;
      wfCache.selectedId = first ? first.def_id : "";
      wfCache.draft = first
        ? { nodes: first.nodes, edges: first.edges } : null;
      wfCache.dirty = false;
    } catch (e) {
      wfCache.err = "流程定义读取失败：" + String(
        (e as Error)?.message || e);
    } finally {
      wfCache.loading = false; bump(); mountChunk();
    }
  }
  function mountChunk() {
    const current = wfCache.data?.definitions.find(
      (d) => d.def_id === wfCache.selectedId);
    if (!current || !wfCache.data) return;
    const key = current.def_id + "@" + current.version;
    if (wfCache.mountedKey === key && wfCache.handle) return;
    loadWorkflowEditor().then((mod) => {
      if (!wfCache.hostEl) return;
      if (wfCache.mountedKey === key && wfCache.handle) return;
      wfCache.handle?.unmount();
      const width = wfCache.hostEl.clientWidth || 720;
      wfCache.handle = mod.mountWorkflow(wfCache.hostEl, {
        graphKey: key,
        graph: wfCache.draft || { nodes: current.nodes, edges: current.edges },
        nodeTypes: wfCache.data!.nodeTypes,
        availWidth: width,
      }, {
        onChange(graph) {
          wfCache.draft = graph; wfCache.dirty = true;
          wfCache.status = ""; bump();
        },
      });
      wfCache.mountedKey = key;
      wfCache.chunkErr = ""; bump();
    }).catch(() => {
      wfCache.chunkErr = "流程图编辑层未加载（离线或资源缺失），"
        + "下面是后端定义的节点/连线清单，只读。";
      bump();
    });
  }
  function pickDefinition(defId: string) {
    wfCache.selectedId = defId;
    const def = wfCache.data?.definitions.find((d) => d.def_id === defId);
    wfCache.draft = def ? { nodes: def.nodes, edges: def.edges } : null;
    wfCache.dirty = false; wfCache.err = ""; wfCache.status = "";
    bump(); mountChunk();
  }
  async function save() {
    if (!selected || !wfCache.draft || wfCache.saving) return;
    wfCache.saving = true; wfCache.err = ""; bump();
    try {
      const saved = await bridge.onSaveWorkflowGraph!(selected.def_id, {
        schema_version: selected.schema_version,
        name: selected.name, description: selected.description,
        enabled: selected.enabled, variables: selected.variables,
        triggers: selected.triggers, space_id: selected.space_id,
        nodes: wfCache.draft.nodes, edges: wfCache.draft.edges,
      }, selected.version);
      if (wfCache.data) {
        wfCache.data = {
          ...wfCache.data,
          definitions: wfCache.data.definitions.map(
            (d) => d.def_id === saved.def_id ? saved : d),
        };
      }
      wfCache.draft = { nodes: saved.nodes, edges: saved.edges };
      wfCache.dirty = false;
      wfCache.status = `已保存「${saved.name}」版本 ${saved.version}。`;
      bump(); mountChunk();
    } catch (e) {
      // Honest failure: draft and dirty flag stay, nothing is
      // marked saved; 409 asks for a reload instead of overwriting.
      wfCache.err = "保存失败，未覆盖后端内容："
        + String((e as Error)?.message || e);
    } finally {
      wfCache.saving = false; bump();
    }
  }
  async function createDefinition() {
    if (wfCache.saving) return;
    wfCache.saving = true; wfCache.err = ""; bump();
    try {
      const saved = await bridge.onSaveWorkflowGraph!("", {
        schema_version: 1, name: "新流程", description: "",
        enabled: true, variables: {}, triggers: [{ type: "manual" }],
        space_id: "",
        nodes: [
          { id: "start", type: "start", name: "开始", config: {},
            position: { x: 80, y: 160 } },
          { id: "execute", type: "agent", name: "Agent 执行", config: {},
            position: { x: 320, y: 160 } },
          { id: "end", type: "end", name: "结束", config: {},
            position: { x: 560, y: 160 } },
        ],
        edges: [
          { id: "e1", from: "start", to: "execute", condition: null },
          { id: "e2", from: "execute", to: "end", condition: null },
        ],
      }, 0);
      if (wfCache.data) {
        wfCache.data = { ...wfCache.data,
          definitions: [saved, ...wfCache.data.definitions] };
      }
      wfCache.selectedId = saved.def_id;
      wfCache.draft = { nodes: saved.nodes, edges: saved.edges };
      wfCache.dirty = false;
      wfCache.status = `已新建「${saved.name}」，改完记得保存。`;
      bump(); mountChunk();
    } catch (e) {
      wfCache.err = "新建失败：" + String((e as Error)?.message || e);
    } finally {
      wfCache.saving = false; bump();
    }
  }
  async function reload() {
    wfCache.data = null; wfCache.dirty = false; wfCache.status = "";
    await openEditor();
  }

  return (
    <div className="card jc-card-mt"
      data-workflow-graph-entry="1">
      <div className="k">流程图编辑</div>
      {!wfCache.open ? (
        <div className="work-row">
          <div>
            <b>工作流定义</b>
            <small>节点与连线来自后端流程定义，编辑后保存回后端。</small>
          </div>
          <button type="button" className="chip"
            onClick={() => void openEditor()}>
            打开流程图编辑
          </button>
        </div>
      ) : (<>
        <div className="work-form jc-wrap-flex" role="group" aria-label="流程图编辑">
          <FormSelect aria-label="选择流程定义" value={wfCache.selectedId}
            onValueChange={pickDefinition}>
            {(data?.definitions || []).map((d) => (
              <option key={d.def_id} value={d.def_id}>
                {d.name}（版本 {d.version}）
              </option>
            ))}
          </FormSelect>
          <button type="button" className="chip" disabled={wfCache.saving}
            onClick={() => void createDefinition()}>
            ＋ 新建流程
          </button>
          <button type="button" className="chip"
            disabled={!selected || !wfCache.dirty || wfCache.saving}
            onClick={() => void save()}>
            {wfCache.saving ? "保存中…" : "保存流程图"}
          </button>
          <button type="button" className="chip" disabled={wfCache.loading}
            onClick={() => void reload()}>
            重新加载
          </button>
          {wfCache.dirty && <span className="sub">有未保存的修改</span>}
        </div>
        {wfCache.loading && <p className="sub">正在读取流程定义…</p>}
        {wfCache.err && <p className="dnd-error" role="alert">{wfCache.err}</p>}
        {wfCache.status && <p className="sub" role="status">{wfCache.status}</p>}
        {wfCache.chunkErr && (
          <p className="sub" role="status">{wfCache.chunkErr}</p>)}
        {data && !data.definitions.length && !wfCache.loading && (
          <p className="sub">还没有流程定义，点「＋ 新建流程」创建第一条。</p>)}
        <div ref={attachHost} />
        {wfCache.chunkErr && selected && (
          <div>
            {selected.nodes.map((n) => (
              <div className="work-row" key={n.id}>
                <div>{n.name}<small>{n.type}</small></div>
              </div>
            ))}
            {selected.edges.map((e, i) => (
              <div className="work-row" key={e.id || i}>
                <div>{e.from} → {e.to}</div>
              </div>
            ))}
          </div>
        )}
      </>)}
    </div>
  );
}

function TaskList({ snap, bridge }: { snap: TaskSnapshot; bridge: TaskBridge }) {
  const [board, setBoard] = useState(boardView);
  /* 任务详情定位（产品升级 P1）：详情在列表下方打开时滚入视野并
     焦点落标题，不再落在折叠下方找不到。 */
  const detailRef = useRef<HTMLDivElement | null>(null);
  const detailKey = snap.detail
    ? snap.detail.title + "|" + snap.detail.statusLabel : "";
  useEffect(() => {
    if (!detailKey || !detailRef.current) return;
    /* 双端双挂载：只让可见那份滚动/聚焦，隐藏副本不抢焦点。 */
    if (!detailRef.current.getBoundingClientRect().width) return;
    detailRef.current.scrollIntoView({ block: "start" });
    detailRef.current.focus({ preventScroll: true });
  }, [detailKey]);
  function pickBoard(next: boolean) {
    boardView = next;
    setBoard(next);
    if (next && snap.statusFilter) bridge.onFilter("", snap.sort);
  }
  return (
    <>
      <TaskForm snap={snap} bridge={bridge} />
      <MarketSection snap={snap} bridge={bridge} />
      <InquirySection snap={snap} bridge={bridge} />
      <div className="work-form" role="group" aria-label="任务视图">
        <button className="chip" type="button" aria-pressed={!board}
          onClick={() => pickBoard(false)}>
          列表
        </button>
        <button className="chip" type="button" aria-pressed={board}
          onClick={() => pickBoard(true)}>
          看板（拖拽排任务）
        </button>
      </div>
      {board ? (
        <TaskBoard snap={snap} bridge={bridge} />
      ) : (
      <>
      <TaskFilterBar snap={snap} bridge={bridge} />
      {!snap.tasks.length ? (
        <EmptyState variant="page"
          title={snap.statusFilter ? "暂无此状态的任务" : "暂无任务"}
          text={snap.statusFilter
            ? "换个状态筛选看看，或在上方派一个新任务。"
            : "在上方选一位员工、写清要做的事，派第一个任务；点任务标题可看详情。"} />
      ) : (
      <div className="card">
        <DataTable<IslandTask>
          ariaLabel="任务表"
          data={snap.tasks}
          getRowId={(t) => t.id}
          filterPlaceholder="筛选任务…"
          emptyText={snap.statusFilter ? "暂无此状态的任务" : "暂无任务"}
          selectable={(t) => snap.live
            ? CANCELLABLE.includes(t.status) : t.status !== "completed"}
          serverTotal={snap.live ? snap.total ?? null : null}
          hasMore={!!snap.live && snap.total != null
            && snap.total > snap.tasks.length}
          loadingMore={!!snap.loadingMore}
          onLoadMore={bridge.onLoadMoreTasks}
          confirmCount={snap.confirmBatch || 0}
          externalBatch={snap.batchResult ?? null}
          onRetryExternal={bridge.onRetryBatch}
          onCloseExternal={bridge.onCloseBatchResult}
          bulkActions={snap.live
            ? [{ label: "批量取消", onRun: bridge.onBatchCancel }]
            : [{ label: "批量标记完成", onRun: bridge.onBatchDemoDone }]}
          columns={taskColumns(snap, bridge)}
        />
      </div>
      )}
      </>
      )}
      {snap.detail && (
        <div className="card task-detail jc-card-mt" role="region"
          ref={detailRef} tabIndex={-1}
          aria-label="任务详情">
          <div className="jc-card-head">
            <div className="k jc-grow">任务详情</div>
            {bridge.onCloseDetail && (
              <button type="button" className="chip"
                onClick={() => bridge.onCloseDetail?.()}>关闭详情</button>
            )}
          </div>
          <VerificationLine snap={snap.detail.verification} />
          <div className="work-row">
            <div>
              <b>{snap.detail.title}</b>
              <small>
                <span className="set-tag"
                  data-outcome-state={snap.detail.outcomeState}>
                  {snap.detail.outcomeLabel || snap.detail.statusLabel}
                </span>
                {snap.detail.humanHold && (
                  <> <HumanHoldTag /> <span>你（人工接管）</span></>
                )}
                {snap.detail.error ? " · " + snap.detail.error : ""}
              </small>
            </div>
          </div>
          {snap.detail.resultText !== undefined && (
            <div className="work-row">
              <div>
                {snap.detail.resultText ? (
                  <RichTextMount text={snap.detail.resultText} />
                ) : (
                  <span className="sub">后端未返回成果正文</span>
                )}
              </div>
            </div>
          )}
          {!!snap.detail.artifacts?.length && (
            <div className="work-row">
              <div>
                成果
                <small>
                  {snap.detail.artifacts.map((a) =>
                    typeof a === "string"
                      ? a
                      : a.name || a.title || a.path || a.url || "",
                  ).filter(Boolean).join("、")}
                </small>
              </div>
            </div>
          )}
          {!snap.detail.steps.length && !snap.detail.runs.length && (
            <p className="sub">{snap.live
              ? "后端还没有返回执行步骤与记录，有进展会显示在这里。"
              : "未连接后端：这是本机任务，只有标题与状态，没有执行步骤与验证结论。"}</p>
          )}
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
        <div className="card jc-card-mt">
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
      {snap.live && bridge.onTeamAction && (
        <ActionPanel title="团队任务管理（派活 / 队员任务 / 小队成员）"
          actions={TEAM_ACTIONS} onAction={bridge.onTeamAction} />
      )}
      <WorkflowGraphSection snap={snap} bridge={bridge} />
      {snap.live && bridge.onEAction && (
        <ActionPanel title="工作流与例行（流程定义 / 触发 / 例行设置 / 电脑自动化）"
          actions={E_WORKFLOW_ACTIONS} onAction={bridge.onEAction} />
       )}
      {snap.live && bridge.onFAction && (
        <ActionPanel title="简报雷达与任务台账管理" actions={F_TASK_ACTIONS}
          onAction={bridge.onFAction} />
       )}
      {snap.live && bridge.onGAction ? (
        <ActionPanel title="审批中心管理"
          sub="待批清单与左栏待审批同一口径；批准、拒绝与常驻规则都走后端真调用，执行前先确认。"
          actions={G_TASK_ACTIONS}
          onAction={bridge.onGAction} />
       ) : (
        <div className="card">
          <div className="work-row">
            <div>
              <b>审批中心管理</b>
              <small>还没连接后端：待审批清单连接后在这里显示真实情况，不显示假数据。</small>
            </div>
            <span className="set-tag">{COPY.unconnected}</span>
          </div>
        </div>
       )}
      {snap.live && bridge.onHAction && (
        <ActionPanel title="计划目标、项目与证据管理" actions={H_TASK_ACTIONS}
          onAction={bridge.onHAction} />
       )}
      {snap.live && bridge.onIAction && (
        <ActionPanel title="示教与对外请求管理" actions={I_TASK_ACTIONS}
          onAction={bridge.onIAction} />
      )}
    </>
  );
}


/* 接口338 D簇：团队任务真管理面板（目录式动作，每动作对应
   Adapter 真方法经宿主分发；演示模式不显示假入口）。
   a2b/delegate 后端已删不在此造入口。 */
const TEAM_ACTIONS: OrgAction[] = [
 {"id": "delegateTeamTask", "label": "队长派活", "group": "团队派活", "fields": [{"k": "body.role", "label": "队员角色"}, {"k": "body.task", "label": "任务", "type": "textarea", "req": true}, {"k": "body.plan_id", "label": "计划 ID"}, {"k": "body.step_total", "label": "步数", "type": "number", "def": "1"}, {"k": "body.timeout", "label": "超时秒（1-600）", "type": "number", "def": "120"}, {"k": "body.approval_required", "label": "危险动作先审批", "type": "checkbox"}, {"k": "body.danger_kind", "label": "危险类型"}], "confirm": "确认派活给队员？"},
 {"id": "createTeamTask", "label": "交团队任务", "group": "团队派活", "fields": [{"k": "body.title", "label": "任务标题", "req": true}, {"k": "body.auto_advance", "label": "建完立即推进", "type": "checkbox", "def": "true"}], "confirm": "确认交团队任务并拆子任务？"},
 {"id": "listTeamTasks", "label": "团队任务列表", "group": "团队任务", "fields": [{"k": "limit", "label": "条数", "type": "number", "def": "20"}]},
 {"id": "getTeamTask", "label": "团队任务详情", "group": "团队任务", "fields": [{"k": "taskId", "label": "团队任务 ID", "req": true}]},
 {"id": "advanceTeamTask", "label": "推进团队任务", "group": "团队任务", "fields": [{"k": "taskId", "label": "团队任务 ID", "req": true}], "confirm": "确认推进该团队任务？"},
 {"id": "listTeamTaskEvents", "label": "团队任务事件", "group": "团队任务", "fields": [{"k": "taskId", "label": "团队任务 ID", "req": true}]},
 {"id": "listTeamMemberTasks", "label": "队员任务列表", "group": "队员任务", "fields": [{"k": "role", "label": "队员角色"}, {"k": "status", "label": "状态"}, {"k": "limit", "label": "条数", "type": "number", "def": "50"}]},
 {"id": "getTeamMemberTask", "label": "队员任务详情", "group": "队员任务", "fields": [{"k": "taskId", "label": "队员任务 ID", "req": true}]},
 {"id": "approveTeamMemberTask", "label": "批准队员任务", "group": "队员任务", "fields": [{"k": "taskId", "label": "队员任务 ID", "req": true}], "confirm": "确认批准该队员任务？"},
 {"id": "rejectTeamMemberTask", "label": "驳回队员任务", "group": "队员任务", "fields": [{"k": "taskId", "label": "队员任务 ID", "req": true}, {"k": "body.reason", "label": "驳回原因"}], "confirm": "确认驳回该队员任务？"},
 {"id": "cancelTeamMemberTask", "label": "叫停队员任务", "group": "队员任务", "fields": [{"k": "taskId", "label": "队员任务 ID", "req": true}], "confirm": "确认叫停该队员任务？"},
 {"id": "getTeamMemberTaskArtifact", "label": "读任务产物", "group": "队员任务", "fields": [{"k": "taskId", "label": "队员任务 ID", "req": true}, {"k": "name", "label": "产物名", "req": true}]},
 {"id": "listTeamMembers", "label": "小队成员", "group": "小队成员"},
 {"id": "createTeamMember", "label": "新增小队成员", "group": "小队成员", "fields": [{"k": "body.kind", "label": "成员类型", "req": true}, {"k": "body.name", "label": "成员名字", "req": true}, {"k": "body.model_id", "label": "模型配置 ID（可选）"}]},
 {"id": "patchTeamMember", "label": "改小队成员", "group": "小队成员", "fields": [{"k": "memberId", "label": "成员 ID", "req": true}, {"k": "body.name", "label": "新名"}, {"k": "body.kind", "label": "新类型"}, {"k": "body.model_id", "label": "模型配置 ID"}, {"k": "body.active", "label": "启用", "type": "boolselect"}]},
 {"id": "getTeamMemberModel", "label": "队员模型", "group": "小队成员", "fields": [{"k": "role", "label": "队员角色", "req": true}]},
 {"id": "setTeamMemberModel", "label": "配队员模型", "group": "小队成员", "fields": [{"k": "role", "label": "队员角色", "req": true}, {"k": "body.model_config_id", "label": "模型配置 ID（空=共用默认）"}]},
 {"id": "claimNextMarketTask", "label": "认领下一单", "group": "团队运维", "fields": [{"k": "body.bot_id", "label": "员工 ID", "req": true}], "confirm": "确认让该员工认领下一单？"},
 {"id": "recoverTeamTasks", "label": "恢复团队任务", "group": "团队运维", "confirm": "确认恢复中断的团队任务？"},
 {"id": "stopAllTeamTasks", "label": "叫停全部团队任务", "group": "团队运维", "confirm": "确认叫停全部在跑团队任务？"},
 {"id": "summarizeTeamTasks", "label": "汇总团队任务", "group": "团队运维", "fields": [{"k": "body.plan_id", "label": "计划 ID"}, {"k": "body.task_ids", "label": "任务 ID（逗号分隔）", "type": "list"}]},
];
function taskColumns(
  snap: TaskSnapshot, bridge: TaskBridge,
): ColumnDef<IslandTask, any>[] {
  return [
    { accessorKey: "title", header: "任务",
      cell: ({ row }) => (
        <button type="button" className="work-task-open"
          title="查看任务详情"
          aria-label={"查看任务「" + row.original.title + "」详情"}
          onClick={() => bridge.onDetail(row.original.id)}>
          <span>{row.original.title}</span>
          <span aria-hidden="true">›</span>
        </button>
      ) },
    { accessorKey: "statusLabel", header: "状态",
      cell: ({ row }) => (
        <>
          <span className="jc-task-status">
            {row.original.statusLabel}
            {row.original.humanHold && <> <HumanHoldTag /></>}
          </span>
          {row.original.error && (
            <small className="jc-task-err">{row.original.error}</small>
          )}
        </>
      ) },
    { accessorKey: "priorityLabel", header: "优先级",
      cell: ({ getValue }) => getValue() || "—" },
    { accessorKey: "assigneeName", header: "员工",
      cell: ({ row }) => row.original.humanHold
        ? "你（人工接管）"
        : row.original.assigneeName || "—" },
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

/* 接口338 E簇工作流面板：每动作对应 Adapter 真方法，经宿主
   jcEActionDispatch 分发；演示模式不显示，危险动作先确认。 */
export const E_WORKFLOW_ACTIONS: OrgAction[] = [
 {"id": "workflowTemplates", "label": "流程模板", "group": "工作流"},
 {"id": "workflowDuplicate", "label": "复制流程定义", "group": "工作流", "fields": [{"k": "defId", "label": "流程定义 ID", "req": true}, {"k": "body.name", "label": "副本名（可选）"}]},
 {"id": "workflowSetEnabled", "label": "启用/停用流程定义", "group": "工作流", "fields": [{"k": "defId", "label": "流程定义 ID", "req": true}, {"k": "body.enabled", "label": "启用", "def": "true", "type": "boolselect"}]},
 {"id": "workflowExport", "label": "导出流程定义", "group": "工作流", "fields": [{"k": "defId", "label": "流程定义 ID", "req": true}]},
 {"id": "workflowImport", "label": "导入流程定义", "group": "工作流", "fields": [{"k": "body", "label": "导出的流程 JSON", "type": "json", "req": true}], "confirm": "确认导入该流程定义？"},
 {"id": "workflowRunDefinition", "label": "运行流程定义", "group": "工作流", "fields": [{"k": "defId", "label": "流程定义 ID", "req": true}, {"k": "body.bot_id", "label": "执行员工 ID（可选）"}, {"k": "body.inputs", "label": "输入变量 JSON（可选）", "type": "json"}], "confirm": "确认真实运行该流程？"},
 {"id": "workflowCancelRun", "label": "取消流程运行", "group": "工作流", "fields": [{"k": "runId", "label": "运行 ID", "req": true}], "confirm": "确认取消该流程运行？"},
 {"id": "workflowFireEvent", "label": "触发流程事件", "group": "工作流", "fields": [{"k": "eventName", "label": "事件名", "req": true}, {"k": "body.payload", "label": "事件载荷 JSON（可选）", "type": "json"}], "confirm": "确认触发该事件？可能启动流程。"},
 {"id": "workflowTriggersTick", "label": "手动推进触发器", "group": "工作流", "confirm": "确认手动推进一次触发器？"},
 {"id": "listGoalWorkflows", "label": "目标工作流状态列表", "group": "目标工作流"},
 {"id": "getGoalWorkflow", "label": "目标工作流详情", "group": "目标工作流", "fields": [{"k": "goalId", "label": "目标 ID", "req": true}]},
 {"id": "routinesSettings", "label": "例行程序全局设置", "group": "例行"},
 {"id": "automationObserve", "label": "观察前台窗口（只读）", "group": "电脑自动化", "fields": [{"k": "body.space_id", "label": "空间 ID"}, {"k": "body.scope", "label": "范围", "def": "window", "type": "select", "options": ["window", "screen"]}, {"k": "body.include_elements", "label": "读控件结构", "type": "checkbox"}]},
 {"id": "automationAction", "label": "电脑操作（打开/聚焦/关闭）", "group": "电脑自动化", "fields": [{"k": "body.space_id", "label": "空间 ID"}, {"k": "body.action", "label": "动作", "def": "list_windows", "type": "select", "req": true, "options": ["list_windows", "foreground", "open", "focus", "close"]}, {"k": "body.app", "label": "程序（open 时）", "type": "select", "options": ["notepad", "explorer", "browser"]}, {"k": "body.window_title", "label": "窗口标题（focus/close 时）"}, {"k": "body.confirmed", "label": "已确认执行", "type": "checkbox"}], "confirm": "确认执行该电脑操作？"},
 {"id": "automationEstop", "label": "急停电脑自动化", "group": "电脑自动化", "fields": [{"k": "body.reason", "label": "原因", "def": "manual"}], "confirm": "确认急停？后续电脑操作将被冻结。"},
 {"id": "automationEstopReset", "label": "解除急停", "group": "电脑自动化", "confirm": "确认解除急停？"},
 {"id": "automationShell", "label": "Shell 命令（危险命令进审批）", "group": "电脑自动化", "fields": [{"k": "body.command", "label": "命令", "type": "textarea", "req": true}, {"k": "body.use_shell", "label": "经 shell 解释", "type": "checkbox"}, {"k": "body.space_id", "label": "空间 ID（可选）"}], "confirm": "确认提交该命令？危险命令只建审批单，不直接执行。"},
 {"id": "automationShellExecute", "label": "执行已批准的 Shell 命令", "group": "电脑自动化", "fields": [{"k": "approvalId", "label": "审批 ID", "req": true}], "confirm": "确认执行这条已批准命令？批准只能用一次。"},
];
