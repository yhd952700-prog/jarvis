import assert from "node:assert/strict";
import test from "node:test";

import {
  DiskFullCoreError,
  dispatchDiskFull,
} from "./disk-full-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchDiskFull({
    space_id: "global_legacy",
    method: "disk_full_judgement",
    params,
  });
}

test("head phase: none false, audit class true, else code", () => {
  assert.deepEqual(
    call({ phase: "head", is_none: true, type_name: null, error_source: null }),
    { action: "verdict", value: false },
  );
  assert.deepEqual(
    call({
      phase: "head",
      is_none: false,
      type_name: "AuditDiskFullError",
      error_source: null,
    }),
    { action: "verdict", value: true },
  );
  assert.deepEqual(
    call({
      phase: "head",
      is_none: false,
      type_name: "OSError",
      error_source: null,
    }),
    { action: "continue", next: "code" },
  );
  assert.deepEqual(
    call({
      phase: "head",
      is_none: false,
      type_name: null,
      error_source: "type_name_probe",
    }),
    { action: "raise", source: "type_name_probe" },
  );
});

test("code phase: FULL true, IOERR to text, else errno", () => {
  const code = (value: string) => ({
    phase: "code",
    code: { kind: "int", value },
    error_source: null,
  });
  assert.deepEqual(call(code("13")), { action: "verdict", value: true });
  // Extended codes mask to the primary result code.
  assert.deepEqual(call(code(String(13 + 256 * 7))), {
    action: "verdict",
    value: true,
  });
  assert.deepEqual(call(code("10")), { action: "continue", next: "text" });
  assert.deepEqual(call(code("5")), { action: "continue", next: "errno" });
  assert.deepEqual(call(code("-243")), { action: "verdict", value: true });
  assert.deepEqual(
    call({ phase: "code", code: { kind: "other" }, error_source: null }),
    { action: "continue", next: "errno" },
  );
  assert.deepEqual(
    call({ phase: "code", code: { kind: "none" }, error_source: null }),
    { action: "continue", next: "errno" },
  );
});

test("errno phase: ENOSPC/EDQUOT true, else final text", () => {
  const errno = (value: string, edquot = true) => ({
    phase: "errno",
    errno: { kind: "int", value },
    edquot_present: edquot,
    error_source: null,
  });
  assert.deepEqual(call(errno("28")), { action: "verdict", value: true });
  assert.deepEqual(call(errno("122")), { action: "verdict", value: true });
  assert.deepEqual(call(errno("122", false)), {
    action: "continue",
    next: "text",
  });
  assert.deepEqual(call(errno("13")), { action: "continue", next: "text" });
  assert.deepEqual(
    call({
      phase: "errno",
      errno: { kind: "other" },
      edquot_present: true,
      error_source: null,
    }),
    { action: "continue", next: "text" },
  );
});

test("text phase: any substring flag decides", () => {
  const text = (present: boolean[]) => ({
    phase: "text",
    present,
    error_source: null,
  });
  assert.deepEqual(call(text([false, false, false, false, false, true])), {
    action: "verdict",
    value: true,
  });
  assert.deepEqual(call(text([false, false, false, false, false, false])), {
    action: "verdict",
    value: false,
  });
});

test("space guard, bad facts and unknown method refuse", () => {
  assert.throws(
    () =>
      dispatchDiskFull({
        space_id: "global_legacy",
        method: "disk_full_judgement",
        params: {
          phase: "head",
          is_none: true,
          type_name: null,
          error_source: null,
          space_id: "space-a",
        },
      }),
    DiskFullCoreError,
  );
  assert.throws(
    () =>
      dispatchDiskFull({
        space_id: "",
        method: "disk_full_judgement",
        params: {},
      }),
    DiskFullCoreError,
  );
  assert.throws(() => call({ phase: "nope" }), DiskFullCoreError);
  assert.throws(
    () => call({ phase: "text", present: [true], error_source: null }),
    DiskFullCoreError,
  );
  assert.throws(
    () =>
      dispatchDiskFull({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    DiskFullCoreError,
  );
});
