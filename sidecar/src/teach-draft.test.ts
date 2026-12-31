import assert from "node:assert/strict";
import test from "node:test";
import { dispatchTeachDraft } from "./teach-draft.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchTeachDraft({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

const num = (value: number) => ({
  state: "value",
  text: String(value),
  error: "",
  type_name: "float",
});

function ev(kind: string, ts: number, extra: Record<string, unknown> = {}) {
  return {
    is_dict: true,
    kind_state: "present",
    kind,
    kind_type: "str",
    ts: num(ts),
    params_state: "dict",
    params_type: "dict",
    x: num(0),
    y: num(0),
    seconds: num(0),
    ...extra,
  };
}

test("filter merges close mouse moves and adjacent waits", () => {
  const verdict = call("filter", {
    events: [
      ev("mouse_move", 0, { x: num(0), y: num(0) }),
      ev("mouse_move", 0.05, { x: num(1), y: num(1) }),
      ev("mouse_click", 0.2),
      ev("wait", 0.3, { seconds: num(1.5) }),
      ev("wait", 0.4, { seconds: num(2) }),
    ],
  });
  assert.equal(verdict.state, "ok");
  const stats = verdict.stats as Record<string, unknown>;
  assert.equal(stats.raw_count, 5);
  assert.equal(stats.kept_count, 3);
  assert.equal(stats.mouse_move_dropped, 1);
  assert.equal(stats.wait_merged, 1);
});

test("summarize typing buffer and risky key", () => {
  const verdict = call("summarize", {
    events: [
      {
        is_dict: true, kind_state: "present", kind: "key_text",
        kind_type: "str", params_state: "dict", params_type: "dict",
        seq: { state: "value", text: "1", error: "", type_name: "int" },
        marker_state: "redaction",
        marker_length: { state: "value", text: "5", error: "", type_name: "int" },
        url_present: false, target_present: false,
        key_present: false, key_risky: false,
      },
      {
        is_dict: true, kind_state: "present", kind: "key_press",
        kind_type: "str", params_state: "dict", params_type: "dict",
        seq: { state: "value", text: "2", error: "", type_name: "int" },
        marker_state: "other",
        marker_length: { state: "value", text: "0", error: "", type_name: "int" },
        url_present: false, target_present: false,
        key_present: true, key_risky: true,
      },
    ],
  });
  assert.equal(verdict.state, "ok");
  const steps = verdict.steps as Array<Record<string, unknown>>;
  assert.equal(steps.length, 2);
  assert.equal(steps[0].step_kind, "typing");
  assert.equal(steps[0].total_chars, "5");
  assert.equal(steps[1].step_kind, "key");
  assert.equal(steps[1].risky, true);
});

test("risks order and cross-space claim refused", () => {
  const verdict = call("risks", {
    steps: [
      {
        is_dict: true, risk: "medium", risk_type: "str",
        title_state: "str", title_input: true, title_nav: false,
        title_hashable: true,
        approval_truthy: true,
      },
    ],
  });
  assert.deepEqual(verdict.risk_codes, ["typing", "approval", "first_run"]);
  assert.throws(
    () => call("risks", { steps: [], teach_draft_space_id: "other" }),
    /space/,
  );
});
