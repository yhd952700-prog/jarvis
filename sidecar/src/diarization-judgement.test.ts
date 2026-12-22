import assert from "node:assert/strict";
import test from "node:test";

import { dispatchDiarization } from "./diarization-judgement.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchDiarization({ space_id: "global_legacy", method, params });
}

test("model_path selection", () => {
  assert.deepEqual(
    call("model_path", {
      configured_present: true, is_file: true, size_positive: true,
    }),
    { action: "return_configured" },
  );
  assert.deepEqual(
    call("model_path", {
      configured_present: false, is_file: true, size_positive: true,
    }),
    { action: "return_default" },
  );
  assert.deepEqual(
    call("model_path", {
      configured_present: true, is_file: false, size_positive: false,
    }),
    { action: "return_none" },
  );
  assert.deepEqual(
    call("model_path", {
      configured_present: false, is_file: true, size_positive: false,
    }),
    { action: "return_none" },
  );
  assert.deepEqual(
    call("model_path", { error_source: "stat" }),
    { action: "raise", source: "stat" },
  );
});

test("engine and status selection", () => {
  assert.deepEqual(
    call("engine", { import_error: false, hasattr_result: true }),
    { action: "done", engine: true },
  );
  assert.deepEqual(
    call("engine", { import_error: true, hasattr_result: false }),
    { action: "done", engine: false },
  );
  assert.deepEqual(
    call("engine", { import_error: false, hasattr_result: false }),
    { action: "done", engine: false },
  );
  const off = call("status", {
    available_bool: false, engine_truthy_again: false,
    seg_none: true, emb_none: false,
  });
  assert.equal(off.action, "done");
  assert.equal(off.available, false);
  assert.equal(off.engine, null);
  assert.equal(off.segmentation_model_ready, false);
  assert.equal(off.embedding_model_ready, true);
  assert.match(String(off.install_hint), /说话人分离模型还没放好/);
  assert.match(String(off.note), /不猜说话人/);
  const on = call("status", {
    available_bool: true, engine_truthy_again: true,
    seg_none: false, emb_none: false,
  });
  assert.equal(on.available, true);
  assert.equal(on.engine, "sherpa-onnx");
  assert.equal(on.install_hint, "");
  assert.match(String(on.note), /不送上云/);
  assert.deepEqual(
    call("status", { error_source: "seg_call" }),
    { action: "raise", source: "seg_call" },
  );
});

test("diarize gates in old order", () => {
  const gate = (params: Record<string, unknown>) =>
    call("diarize", { phase: "gate", ...params });
  assert.deepEqual(gate({ error_source: "len" }),
    { action: "raise", source: "len" });
  assert.deepEqual(gate({ data_empty: true }), { action: "raise_empty" });
  assert.deepEqual(gate({ too_big: true }), { action: "raise_too_big" });
  assert.deepEqual(gate({ num_zero: true }), { action: "raise_num" });
  assert.deepEqual(gate({ num_below: true }), { action: "raise_num" });
  assert.deepEqual(gate({}), { action: "ok" });
  const absent = call("diarize", {
    phase: "available", available_truthy: false,
  });
  assert.equal(absent.action, "raise_unavailable");
  assert.match(String(absent.install_hint), /JARVIS_DIARIZATION/);
  assert.deepEqual(
    call("diarize", { phase: "available", available_truthy: true }),
    { action: "ok" },
  );
  assert.deepEqual(
    call("diarize", { phase: "engine", error_source: "process" }),
    { action: "raise", source: "process" },
  );
  assert.deepEqual(call("diarize", { phase: "engine" }), { action: "ok" });
});

test("turn keep/drop selection", () => {
  assert.deepEqual(
    call("turn", { phase: "condition", end_repr: "1.6", start_repr: "0.0" }),
    { action: "keep" },
  );
  assert.deepEqual(
    call("turn", { phase: "condition", end_repr: "1.0", start_repr: "1.0" }),
    { action: "drop" },
  );
  assert.deepEqual(
    call("turn", { phase: "condition", end_repr: "nan", start_repr: "0.0" }),
    { action: "drop" },
  );
  assert.deepEqual(
    call("turn", {
      phase: "condition", end_repr: "Infinity", start_repr: "1e308",
    }),
    { action: "keep" },
  );
  assert.deepEqual(
    call("turn", { phase: "condition", error_source: "end_float" }),
    { action: "raise", source: "end_float" },
  );
  assert.deepEqual(call("turn", { phase: "finish" }), { action: "append" });
});

test("assign overlap selection exact", () => {
  const turn = (params: Record<string, unknown>) =>
    call("assign", { phase: "turn", ...params });
  const first = turn({
    best: "f:0", seg_end: "f:1.5", turn_end: "f:1.6",
    seg_start: "f:0.0", turn_start: "f:0.0",
  });
  assert.equal(first.improved, true);
  assert.equal(first.best, "f:1.5");
  const tie = turn({
    best: "f:1.5", seg_end: "f:3.0", turn_end: "f:3.0",
    seg_start: "f:1.5", turn_start: "f:1.5",
  });
  assert.equal(tie.improved, false);
  assert.equal(tie.best, "f:1.5");
  const huge = turn({
    best: "i:9007199254740992", seg_end: "i:9007199254740993",
    turn_end: "i:9007199254740993", seg_start: "i:0", turn_start: "i:0",
  });
  assert.equal(huge.improved, true);
  assert.equal(huge.best, "i:9007199254740993");
  const nan = turn({
    best: "f:0", seg_end: "f:nan", turn_end: "f:1.0",
    seg_start: "f:0.0", turn_start: "f:0.0",
  });
  assert.equal(nan.improved, false);
  const overflow = turn({
    best: "f:0", seg_end: `i:${"9".repeat(400)}`, turn_end: "f:1.0",
    seg_start: "f:0.0", turn_start: "f:0.0",
  });
  // min selects the float end, so no overflow: overlap 1.0 - 0.0.
  assert.equal(overflow.improved, true);
  assert.deepEqual(
    call("assign", { phase: "segment", has_best: true }),
    { action: "append", speaker_source: "best" },
  );
  assert.deepEqual(
    call("assign", { phase: "segment", has_best: false }),
    { action: "append", speaker_source: "none" },
  );
  assert.deepEqual(
    call("assign", { phase: "error", error_source: "speaker" }),
    { action: "raise", source: "speaker" },
  );
});
