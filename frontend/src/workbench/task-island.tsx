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
import React, { useState } from "react";
import { FormSelect } from "./form-island";
import { createRoot, type Root } from "react-dom/client";
import { DataTable, type ColumnDef } from "./data-table";
import { RichTextMount } from "./rich-text-mount";
import { EmptyState } from "./state-island";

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
  err: string; configured: boolean; summaryLabel: string;
  items: IslandInquiryItem[];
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
  inquiry: IslandInquiry | null;
}
export interface TaskBridge {
  onFilter(status: string, sort: string): void;
  onAssign(employeeId: string, text: string): Promise<boolean>;
  onDetail(id: string): void;
  onRetry(id: string): void;
  onCancel(id: string): void;
  onDemoDone(id: string): void;
  onReassign(id: string, employeeId: string): Promise<boolean>;
  onSetStatus(id: string, status: string): Promise<boolean>;
  onMarketClaim(taskId: string, employeeId: string): void;
  onMarketAutoAssign(taskId: string): void;
  onBatchCancel(ids: string[]): void;
  onBatchDemoDone(ids: string[]): void;
  onInquiryCreate(text: string): Promise<boolean>;
  onInquiryRequestSend(id: string): void;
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
  ["priority", "重要先做"], ["newest", "最新创建"], ["oldest", "最早创建"],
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
  const inquiry = snap.inquiry;
  if (!snap.live || !inquiry) return null;
  async function create() {
    const value = text.trim();
    if (!value || busy) return;
    setBusy(true);
    try {
      if (await bridge.onInquiryCreate(value)) setText("");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="card" style={{ marginBottom: 12 }}>
      <div className="k">外部请求</div>
      {inquiry.err ? (
        <div className="work-row">
          <div>外部请求读取失败<small>{inquiry.err}</small></div>
        </div>
      ) : !inquiry.configured ? (
        <div className="work-row">
          <div>尚未配置目录
            <small>先为当前空间配置目录与定价，粘贴的请求才能匹配出草稿。</small>
          </div>
        </div>
      ) : (
        <>
          <div className="work-row">
            <div>请求处理<small>{inquiry.summaryLabel}</small></div>
          </div>
          <div className="work-form">
            <input placeholder="粘贴外部请求文本（询盘/咨询）"
              aria-label="外部请求文本" value={text}
              onChange={(e) => setText(e.target.value)} />
            <button className="chip" disabled={busy}
              onClick={() => void create()}>登记并出草稿</button>
          </div>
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
const STATUS_LABEL: Record<string, string> = Object.fromEntries(
  STATUS_FILTERS.filter(([v]) => v),
);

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
}: {
  task: IslandTask;
  snap: TaskSnapshot;
  pending: boolean;
  onReassign: (task: IslandTask, employeeId: string) => void;
  onSetStatus: (task: IslandTask, status: string) => void;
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
        <b>{task.title}</b>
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
        {task.assigneeName || "未指派"}
        {task.priorityLabel ? " · " + task.priorityLabel : ""}
        {task.createdAt ? " · " + task.createdAt : ""}
        {pending ? " · 保存中…" : ""}
      </small>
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
                <option key={st} value={st}>{STATUS_LABEL[st]}</option>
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
}: {
  status: string;
  tasks: IslandTask[];
  snap: TaskSnapshot;
  pendingIds: Set<string>;
  onReassign: (task: IslandTask, employeeId: string) => void;
  onSetStatus: (task: IslandTask, status: string) => void;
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
      aria-label={STATUS_LABEL[status] + "列"}
    >
      <div className="dnd-col-head">
        <b>{STATUS_LABEL[status]}</b>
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
    return {
      ...t,
      status: o.status ?? t.status,
      statusLabel: STATUS_LABEL[o.status ?? t.status] ?? t.statusLabel,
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
      return (STATUS_LABEL[id.slice(4)] ?? "") + "列";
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
        "「" + (STATUS_LABEL[status] ?? status)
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
      <p className="sub dnd-hint">
        把任务卡拖到员工身上改派，拖到状态列改状态；
        执行中、复核中、已完成、失败由系统和验证决定，不能拖入。
        {!snap.live && "演示模式：拖动只改本机演示数据。"}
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

function TaskList({ snap, bridge }: { snap: TaskSnapshot; bridge: TaskBridge }) {
  const [board, setBoard] = useState(boardView);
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
          title={snap.statusFilter ? "暂无此状态的任务" : "暂无任务"} />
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
    { accessorKey: "priorityLabel", header: "优先级",
      cell: ({ getValue }) => getValue() || "—" },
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
