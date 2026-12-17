/**
 * E线 13状态前端独立模块（不覆盖集成波在途的 Workbench.tsx）。
 *
 * 左列表 / 中聊天 / 右电脑区 / 手机四区共用同一数据源：
 * GET /v1/avatar-state/snapshot 对齐 + SSE /v1/avatar-state/stream 增量。
 * 协调点见同目录 README.md。表现映射与后端
 * src/avatar_state/presentation.py 同口径，API 下发 presentation 时
 * 优先用下发值，本表为离线/旧后端兜底。
 */

export type AvatarState =
  | "idle" | "listening" | "thinking" | "planning" | "working"
  | "tool_running" | "awaiting_approval" | "completed" | "error"
  | "paused" | "offline" | "waiting_for_input" | "blocked";

export type TaskStatus =
  | "queued" | "running" | "blocked" | "completed" | "failed" | "cancelled";

export interface Presentation {
  avatar_id: string;
  state: AvatarState;
  label_zh: string;
  badge: { icon: string; tone: string; label_zh: string };
  animation_class: string;
  reduced_motion_class: string;
  static_badge: string;
  activity_badge: null | {
    activity: "collaborating"; label_zh: string; icon: string;
    tone: string; animation_class: string; reduced_motion_class: string;
    static_badge: string;
  };
  waiting_prompt?: string;
  blocked_reason?: string;
  blocked_waiting_on?: string;
}

export interface EmployeeAvatarState {
  bot_id: string;
  agent_id: string;
  employee_id: string;
  name: string;
  avatar_id: string;
  state: AvatarState;
  label_zh: string;
  locked: boolean;
  seq: number;
  detail: Record<string, unknown>;
  activity: null | {
    type: "collaborating"; collaborators: string[];
    task_id: string | null; step: string;
  };
  task_states: Record<string, {
    task_id: string; status: TaskStatus; run_id: string | null;
    detail: Record<string, unknown>;
  }>;
  blocked_tasks: Array<{
    task_id: string | null; reason: string; waiting_on: string;
  }>;
  waiting_tasks: Array<{ task_id: string | null; prompt: string }>;
  presentation: Presentation;
}

export const MASCOT_IDS = Array.from(
  { length: 14 },
  (_, i) => `jarvis-family-${String(i + 1).padStart(2, "0")}`,
);

const STATE_PRESENTATION: Record<AvatarState, {
  label_zh: string; icon: string; tone: string; animation_class: string;
}> = {
  idle: { label_zh: "待命", icon: "dot", tone: "neutral", animation_class: "mascot-anim-idle" },
  listening: { label_zh: "聆听", icon: "ear", tone: "info", animation_class: "mascot-anim-listening" },
  thinking: { label_zh: "思考", icon: "thought", tone: "info", animation_class: "mascot-anim-thinking" },
  planning: { label_zh: "规划", icon: "list", tone: "info", animation_class: "mascot-anim-planning" },
  working: { label_zh: "工作中", icon: "gear", tone: "active", animation_class: "mascot-anim-working" },
  tool_running: { label_zh: "工具运行", icon: "wrench", tone: "active", animation_class: "mascot-anim-tool" },
  awaiting_approval: { label_zh: "等待审批", icon: "shield", tone: "attention", animation_class: "mascot-anim-awaiting" },
  waiting_for_input: { label_zh: "等待输入", icon: "question", tone: "attention", animation_class: "mascot-anim-waiting-input" },
  blocked: { label_zh: "受阻", icon: "barrier", tone: "warning", animation_class: "mascot-anim-blocked" },
  completed: { label_zh: "已完成", icon: "check", tone: "success", animation_class: "mascot-anim-completed" },
  error: { label_zh: "异常", icon: "alert", tone: "danger", animation_class: "mascot-anim-error" },
  paused: { label_zh: "已暂停", icon: "pause", tone: "muted", animation_class: "mascot-anim-paused" },
  offline: { label_zh: "离线", icon: "offline", tone: "muted", animation_class: "mascot-anim-offline" },
};

/** 14吉祥物×13状态表现（徽标/动画类/reduced-motion静态降级）。 */
export function presentationFor(
  avatarId: string,
  state: AvatarState,
  employee?: Pick<EmployeeAvatarState, "activity" | "detail">,
): Presentation {
  const base = STATE_PRESENTATION[state];
  const detail = employee?.detail ?? {};
  const result: Presentation = {
    avatar_id: avatarId || "",
    state,
    label_zh: base.label_zh,
    badge: { icon: base.icon, tone: base.tone, label_zh: base.label_zh },
    animation_class: base.animation_class,
    reduced_motion_class: "mascot-static",
    static_badge: base.label_zh,
    activity_badge: employee?.activity?.type === "collaborating"
      ? {
          activity: "collaborating", label_zh: "协作中", icon: "people",
          tone: "active", animation_class: "mascot-anim-collaborating",
          reduced_motion_class: "mascot-static", static_badge: "协作中",
        }
      : null,
  };
  if (state === "waiting_for_input") {
    result.waiting_prompt = String(detail.prompt ?? "");
  }
  if (state === "blocked") {
    result.blocked_reason = String(detail.reason ?? "");
    result.blocked_waiting_on = String(detail.waiting_on ?? "");
  }
  return result;
}

/** 状态副标题：等待内容 / 受阻原因+等待对象 / 协作对象+步骤。 */
export function stateSubtitle(employee: EmployeeAvatarState): string {
  if (employee.state === "waiting_for_input") {
    const prompt = String(employee.detail.prompt ?? "");
    return prompt ? `等待输入：${prompt}` : "等待输入";
  }
  if (employee.state === "blocked") {
    const reason = String(employee.detail.reason ?? "");
    const waitingOn = String(employee.detail.waiting_on ?? "");
    return ["受阻", reason, waitingOn ? `等待 ${waitingOn}` : ""]
      .filter(Boolean).join(" · ");
  }
  if (employee.activity?.type === "collaborating") {
    const who = employee.activity.collaborators.join("、");
    const step = employee.activity.step;
    return ["协作中", who ? `与 ${who}` : "", step].filter(Boolean).join(" · ");
  }
  return employee.label_zh;
}

type Listener = () => void;

/**
 * 单一数据源 store：快照对齐 + SSE 增量；seq 乱序/重复丢弃；
 * 断线重连先拉快照再续流。四区选择器读同一份 employees。
 */
export class AvatarStateStore {
  private employees = new Map<string, EmployeeAvatarState>();
  private listeners = new Set<Listener>();
  private source: EventSource | null = null;
  lastSeq = 0;

  subscribe = (listener: Listener): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  getSnapshot = (): EmployeeAvatarState[] => [...this.employees.values()];

  get(employeeId: string): EmployeeAvatarState | undefined {
    return this.employees.get(employeeId);
  }

  private notify(): void {
    for (const listener of this.listeners) listener();
  }

  /** 全量快照对齐（初连/重连）。过期快照（seq 更小）不回滚。 */
  applySnapshot(payload: { seq: number; employees: EmployeeAvatarState[] }): boolean {
    if (payload.seq < this.lastSeq) return false;
    this.employees = new Map(payload.employees.map((e) => [e.employee_id, e]));
    this.lastSeq = payload.seq;
    this.notify();
    return true;
  }

  /** 增量事件：重复/乱序（seq <= 已见）丢弃。 */
  applyChanged(payload: { seq: number; employee: EmployeeAvatarState }): boolean {
    const current = this.employees.get(payload.employee.employee_id);
    if (current && payload.seq <= current.seq) return false;
    this.employees.set(payload.employee.employee_id, payload.employee);
    this.lastSeq = Math.max(this.lastSeq, payload.seq);
    this.notify();
    return true;
  }

  async connect(baseUrl: string, token: string): Promise<void> {
    const headers = { "X-Jarvis-Token": token };
    const resync = async (): Promise<void> => {
      const response = await fetch(`${baseUrl}/v1/avatar-state/snapshot`, { headers });
      if (response.ok) this.applySnapshot(await response.json());
    };
    await resync();
    this.disconnect();
    const url = `${baseUrl}/v1/avatar-state/stream?since_seq=${this.lastSeq}`
      + `&token=${encodeURIComponent(token)}`;
    this.source = new EventSource(url);
    this.source.addEventListener("snapshot", (event) => {
      this.applySnapshot(JSON.parse((event as MessageEvent).data));
    });
    this.source.addEventListener("avatar_state.changed", (event) => {
      this.applyChanged(JSON.parse((event as MessageEvent).data));
    });
    this.source.onerror = () => { void resync(); };
  }

  disconnect(): void {
    this.source?.close();
    this.source = null;
  }
}

/** 四区选择器：同一 store、同一员工对象，只取各区需要的字段。 */
export const selectors = {
  leftListItem: (e: EmployeeAvatarState) => ({
    employee_id: e.employee_id, name: e.name, avatar_id: e.avatar_id,
    badge: e.presentation.badge, subtitle: stateSubtitle(e),
    animation_class: e.presentation.animation_class,
  }),
  centerChatHeader: (e: EmployeeAvatarState) => ({
    employee_id: e.employee_id, name: e.name, state: e.state,
    label_zh: e.label_zh, subtitle: stateSubtitle(e),
    waiting_prompt: e.presentation.waiting_prompt ?? "",
    activity: e.activity,
  }),
  rightComputerPanel: (e: EmployeeAvatarState) => ({
    employee_id: e.employee_id, state: e.state, detail: e.detail,
    task_states: e.task_states, blocked_tasks: e.blocked_tasks,
    waiting_tasks: e.waiting_tasks, activity: e.activity,
  }),
  mobileItem: (e: EmployeeAvatarState) => ({
    employee_id: e.employee_id, name: e.name, avatar_id: e.avatar_id,
    badge: e.presentation.badge, subtitle: stateSubtitle(e),
    static_badge: e.presentation.static_badge,
  }),
};
