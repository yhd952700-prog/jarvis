import assert from "node:assert/strict";
import test from "node:test";
import { dispatchEmployeeQuality } from "./employee-quality.ts";

function call(params: Record<string, unknown>) {
  return dispatchEmployeeQuality({
    space_id: "global_legacy",
    method: "quality",
    params,
  }) as Record<string, unknown>;
}

function reason(params: Record<string, unknown>): string {
  try {
    call(params);
  } catch (error) {
    return (error as { reason: string }).reason;
  }
  throw new Error("expected refusal");
}

const intFact = (value: string) => ({ kind: "int", value });
const floatFact = (value: unknown) => ({ kind: "float", value });
const NULL = { kind: "null" };

test("quality judgement counts rates durations rework notes", () => {
  const out = call({
    rows: [
      {
        status: "completed", attempt: intFact("2"),
        created: floatFact(1000), started: floatFact(100),
        completed: floatFact(160),
      },
      {
        status: "completed", attempt: intFact("1"),
        created: floatFact(2000), started: NULL,
        completed: floatFact(200),
      },
      {
        status: "failed", attempt: intFact("3"),
        created: floatFact(1500), started: NULL, completed: NULL,
      },
      {
        status: "running", attempt: intFact("0"),
        created: floatFact(500), started: NULL, completed: NULL,
      },
    ],
    takeovers: [
      { kind: "match", matched: true },
      { kind: "match", matched: false },
      { kind: "skip" },
    ],
    retry_count: 2,
  });
  assert.equal(out.available, true);
  assert.equal(out.sample, 4);
  assert.deepEqual(out.status_counts, [
    { status: "completed", count: 2 },
    { status: "failed", count: 1 },
    { status: "running", count: 1 },
  ]);
  assert.equal(out.terminal, 3);
  assert.equal(out.in_progress, 1);
  assert.equal(out.completion_rate, "0.6667");
  assert.equal(out.failure_rate, "0.3333");
  assert.equal(out.avg_duration_seconds, "60");
  assert.equal(out.duration_missing, 1);
  assert.equal(out.manual_rework_count, 3);
  assert.equal(out.auto_retry_attempts, "6");
  assert.deepEqual(out.last_task_at, { present: true, value: 2000 });
  assert.equal((out.notes as string[]).length, 2);
});

test("empty batch and python max/nan semantics", () => {
  const out = call({ rows: [], takeovers: [], retry_count: 0 });
  assert.equal(out.available, false);
  assert.equal(out.completion_rate, null);
  assert.deepEqual(out.last_task_at, { present: false, value: null });
  const nanOut = call({
    rows: [
      {
        status: "completed", attempt: intFact("0"),
        created: floatFact("NaN"), started: floatFact(10),
        completed: floatFact("NaN"),
      },
      {
        status: "failed", attempt: intFact("0"),
        created: floatFact(5), started: NULL, completed: NULL,
      },
    ],
    takeovers: [],
    retry_count: 0,
  });
  // Python max(nan, 5) is nan; duration max(0.0, nan) is 0.0.
  assert.deepEqual(nanOut.last_task_at, {
    present: true, value: "NaN",
  });
  assert.equal(nanOut.avg_duration_seconds, "0");
});

test("python error facts replay in row order", () => {
  assert.equal(
    reason({
      rows: [
        {
          status: "failed",
          attempt: {
            kind: "error", error_type: "ValueError",
            message: "bad attempt",
          },
          created: floatFact(1), started: NULL, completed: NULL,
        },
      ],
      takeovers: [],
      retry_count: 0,
    }),
    "python_error_ValueError",
  );
  assert.equal(
    reason({
      rows: [],
      takeovers: [{
        kind: "error", error_type: "AttributeError",
        message: "no get",
      }],
      retry_count: 0,
    }),
    "python_error_AttributeError",
  );
});

test("space guard refuses cross-space claim", () => {
  assert.equal(
    reason({ rows: [], takeovers: [], retry_count: 0, space_id: "x" }),
    "space_mismatch",
  );
  assert.equal(
    reason({
      rows: [], takeovers: [], retry_count: 0,
      employee_quality_space_id: "x",
    }),
    "space_mismatch",
  );
});
