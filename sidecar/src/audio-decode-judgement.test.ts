import assert from "node:assert/strict";
import test from "node:test";

import { dispatchAudioDecode } from "./audio-decode-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchAudioDecode({
    space_id: "global_legacy",
    method: "decode",
    params,
  });
}

test("engine gate", () => {
  assert.deepEqual(call({ phase: "engine", import_error: false }), {
    action: "ok",
  });
  const bad = call({ phase: "engine", import_error: true });
  assert.equal(bad.action, "raise_engine");
  assert.match(String(bad.message), /PyAV 没装好/);
  assert.match(String(bad.hint), /av>=18\.1,<19/);
});

test("empty and open gates", () => {
  assert.deepEqual(call({ phase: "empty", data_empty: false }), {
    action: "ok",
  });
  const empty = call({ phase: "empty", data_empty: true });
  assert.equal(empty.action, "raise_empty");
  assert.match(String(empty.message), /录音是空的/);
  assert.deepEqual(
    call({ phase: "empty", error_source: "data_bool", data_empty: true }),
    { action: "raise", source: "data_bool" },
  );
  assert.deepEqual(call({ phase: "open", error: false }), { action: "ok" });
  const open = call({ phase: "open", error: true });
  assert.equal(open.action, "raise_open");
  assert.match(String(open.message), /读不出来/);
});

test("streams gate", () => {
  assert.deepEqual(call({ phase: "streams", stream_count: 1 }), {
    action: "ok",
  });
  assert.deepEqual(call({ phase: "streams", stream_count: 3 }), {
    action: "ok",
  });
  const none = call({ phase: "streams", stream_count: 0 });
  assert.equal(none.action, "raise_no_stream");
  assert.match(String(none.message), /没有声音轨道/);
  assert.deepEqual(
    call({ phase: "streams", error_source: "streams", stream_count: 0 }),
    { action: "raise", source: "streams" },
  );
});

test("chunk cap exact comparison", () => {
  assert.deepEqual(
    call({ phase: "chunk", total: "i:19200000", max: "i:19200000" }),
    { action: "append" },
  );
  const over = call({
    phase: "chunk",
    total: "i:19200001",
    max: "i:19200000",
  });
  assert.equal(over.action, "raise_too_long");
  assert.match(String(over.message), /超过 20 分钟/);
  // Huge ints compare exactly, never through float.
  assert.deepEqual(
    call({
      phase: "chunk",
      total: "i:10000000000000000000000001",
      max: "i:10000000000000000000000000",
    }).action,
    "raise_too_long",
  );
  assert.deepEqual(
    call({ phase: "chunk", local_over: true }).action,
    "raise_too_long",
  );
  assert.deepEqual(call({ phase: "chunk", local_over: false }), {
    action: "append",
  });
});

test("decode error and finish selection", () => {
  assert.deepEqual(
    call({ phase: "decode_error", is_value_error: true }),
    { action: "raise_original" },
  );
  const wrapped = call({ phase: "decode_error", is_value_error: false });
  assert.equal(wrapped.action, "raise_wrapped");
  assert.match(String(wrapped.message), /解不出来/);
  const silent = call({
    phase: "finish",
    total_zero: true,
    chunk_count: 1,
  });
  assert.equal(silent.action, "raise_no_sound");
  assert.match(String(silent.message), /没有声音/);
  assert.deepEqual(
    call({ phase: "finish", total_zero: false, chunk_count: 1 }),
    { action: "single" },
  );
  assert.deepEqual(
    call({ phase: "finish", total_zero: false, chunk_count: 2 }),
    { action: "concat" },
  );
});

test("space guard and unknown phase", () => {
  assert.throws(
    () =>
      dispatchAudioDecode({
        space_id: "global_legacy",
        method: "decode",
        params: { phase: "engine", space_id: "other" },
      }),
    /space/,
  );
  assert.throws(() => call({ phase: "nope" }), /unknown decode phase/);
  assert.throws(
    () =>
      dispatchAudioDecode({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    /unknown audio decode method/,
  );
});
