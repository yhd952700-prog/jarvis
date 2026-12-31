// E线 13状态前端 store 直测（node --experimental-strip-types --test）。
// 覆盖：14×13表现、桌面/手机同源选择器、断线重连快照对齐、
// 增量乱序/重复丢弃、过期快照不回滚。数据源为模拟 payload（与
// API 契约同形）；真实 API 同步在 test_avatar_state_13states_api.py。
import test from "node:test";
import assert from "node:assert/strict";
import {
  AvatarStateStore, MASCOT_IDS, presentationFor, selectors, stateSubtitle,
} from "../console-src/src/avatar-state/avatarState.ts";

const STATES = ["idle","listening","thinking","planning","working",
  "tool_running","awaiting_approval","completed","error","paused",
  "offline","waiting_for_input","blocked"];

function employee(overrides = {}) {
  const base = {
    bot_id: "emp-1", agent_id: "emp-1", employee_id: "emp-1",
    name: "员工一", avatar_id: "jarvis-family-01", state: "working",
    label_zh: "工作中", locked: false, seq: 1, detail: {}, activity: null,
    task_states: {}, blocked_tasks: [], waiting_tasks: [],
  };
  const merged = { ...base, ...overrides };
  merged.presentation = presentationFor(
    merged.avatar_id, merged.state, merged);
  return merged;
}

test("14 mascots x 13 states presentation", () => {
  assert.equal(MASCOT_IDS.length, 14);
  for (const id of MASCOT_IDS) {
    for (const state of STATES) {
      const p = presentationFor(id, state);
      assert.ok(p.badge.label_zh && p.badge.icon);
      assert.ok(p.animation_class.startsWith("mascot-anim-"));
      assert.equal(p.reduced_motion_class, "mascot-static");
      assert.ok(p.static_badge);
    }
  }
});

test("desktop and mobile selectors read the same store object", () => {
  const store = new AvatarStateStore();
  const waiting = employee({
    state: "waiting_for_input", label_zh: "等待输入", locked: true,
    detail: { prompt: "选 A 还是 B？" },
  });
  store.applySnapshot({ seq: 5, employees: [waiting] });
  const fromStore = store.get("emp-1");
  assert.equal(selectors.leftListItem(fromStore).subtitle, "等待输入：选 A 还是 B？");
  assert.equal(selectors.mobileItem(fromStore).subtitle, "等待输入：选 A 还是 B？");
  assert.equal(selectors.centerChatHeader(fromStore).waiting_prompt, "选 A 还是 B？");
  assert.equal(selectors.rightComputerPanel(fromStore).state, "waiting_for_input");
});

test("blocked subtitle shows reason and waiting_on; collaborating is activity", () => {
  const blocked = employee({
    state: "blocked", label_zh: "受阻",
    detail: { reason: "等接口", waiting_on: "emp-2" },
  });
  assert.equal(stateSubtitle(blocked), "受阻 · 等接口 · 等待 emp-2");
  const collab = employee({
    activity: { type: "collaborating", collaborators: ["emp-2"],
      task_id: "t1", step: "联调" },
  });
  assert.equal(collab.state, "working");
  assert.equal(stateSubtitle(collab), "协作中 · 与 emp-2 · 联调");
});

test("reconnect snapshot resync, stale snapshot and duplicate/out-of-order dropped", () => {
  const store = new AvatarStateStore();
  store.applySnapshot({ seq: 5, employees: [employee({ seq: 5 })] });
  // 增量乱序/重复丢弃
  assert.equal(store.applyChanged({ seq: 5, employee: employee({ seq: 5, state: "blocked" }) }), false);
  assert.equal(store.applyChanged({ seq: 3, employee: employee({ seq: 3, state: "blocked" }) }), false);
  assert.equal(store.get("emp-1").state, "working");
  // 新增量生效
  assert.equal(store.applyChanged({ seq: 6, employee: employee({ seq: 6, state: "blocked", label_zh: "受阻", detail: { reason: "r", waiting_on: "w" } }) }), true);
  assert.equal(store.get("emp-1").state, "blocked");
  // 过期快照不回滚
  assert.equal(store.applySnapshot({ seq: 4, employees: [employee({ seq: 4 })] }), false);
  assert.equal(store.get("emp-1").state, "blocked");
  // 重连全量对齐
  assert.equal(store.applySnapshot({ seq: 9, employees: [employee({ seq: 9 })] }), true);
  assert.equal(store.get("emp-1").state, "working");
  assert.equal(store.lastSeq, 9);
});
