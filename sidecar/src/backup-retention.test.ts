import assert from "node:assert/strict";
import test from "node:test";

import { dispatchBackupRetention } from "./backup-retention.ts";

function call(params: Record<string, unknown>) {
  return dispatchBackupRetention({
    space_id: "global_legacy",
    method: "apply",
    params,
  });
}

const text = (value: string) => ({ kind: "text", text: value });
const other = { kind: "other" };
const int = (value: number) => ({ number: value, integer: true });
const float = (value: number) => ({ number: value, integer: false });
const entry = (
  status: unknown,
  backupType: unknown,
  timestamp: unknown,
) => ({ status, backup_type: backupType, timestamp });
const done = (ts: number, type = "full") =>
  entry(text("completed"), text(type), float(ts));

function params(overrides: Record<string, unknown> = {}) {
  return {
    entries: [],
    policy_type: text("both"),
    max_backups: int(7),
    max_age_days: int(7),
    always_keep_full: true,
    now: float(1_700_000_000),
    ...overrides,
  };
}

test("count policy removes oldest excess, stable on ties", () => {
  const verdict = call(params({
    entries: [done(30), done(10), done(20), done(10)],
    policy_type: text("count_based"),
    max_backups: int(2),
    always_keep_full: false,
  }));
  // Sorted oldest first: idx1(10), idx3(10), idx2(20), idx0(30);
  // excess 2 removes idx1 and idx3.
  assert.deepEqual(verdict.remove_indices, [1, 3]);
  assert.equal(verdict.remove_count, 2);
});

test("only completed/verified entries are judged", () => {
  const verdict = call(params({
    entries: [
      entry(text("failed"), text("full"), float(1)),
      entry(text("verified"), text("full"), float(2)),
      entry(other, text("full"), float(3)),
      done(4),
    ],
    policy_type: text("count_based"),
    max_backups: int(1),
    always_keep_full: false,
  }));
  assert.deepEqual(verdict.remove_indices, [1]);
});

test("time policy removes strictly past the cutoff only", () => {
  const now = 1_700_000_000;
  const cutoff = now - 7 * 86400;
  const verdict = call(params({
    entries: [done(cutoff - 1), done(cutoff), done(cutoff + 1)],
    policy_type: text("time_based"),
    always_keep_full: false,
    now: float(now),
  }));
  assert.deepEqual(verdict.remove_indices, [0]);
});

test("both policy unions count and time removals", () => {
  const now = 1_700_000_000;
  const verdict = call(params({
    entries: [done(now - 30 * 86400), done(now - 20 * 86400), done(now)],
    max_backups: int(2),
    max_age_days: int(7),
    always_keep_full: false,
    now: float(now),
  }));
  assert.deepEqual(verdict.remove_indices, [0, 1]);
});

test("always_keep_full spares the newest full archive", () => {
  const verdict = call(params({
    entries: [done(10), done(20, "incremental"), done(30)],
    policy_type: text("count_based"),
    max_backups: int(0),
    always_keep_full: true,
  }));
  assert.deepEqual(verdict.remove_indices, [0, 1]);
  const off = call(params({
    entries: [done(10), done(20, "incremental"), done(30)],
    policy_type: text("count_based"),
    max_backups: int(0),
    always_keep_full: false,
  }));
  assert.deepEqual(off.remove_indices, [0, 1, 2]);
});

test("unknown policy type removes nothing", () => {
  const verdict = call(params({
    entries: [done(1), done(2)],
    policy_type: text("bogus"),
    max_backups: int(0),
    max_age_days: int(0),
    always_keep_full: false,
  }));
  assert.deepEqual(verdict.remove_indices, []);
});

test("negative integer cap removes all completed", () => {
  const verdict = call(params({
    entries: [done(1), done(2)],
    policy_type: text("count_based"),
    max_backups: int(-5),
    always_keep_full: false,
  }));
  assert.deepEqual(verdict.remove_indices, [0, 1]);
});

test("float cap refuses like the Python slice TypeError", () => {
  assert.throws(
    () => call(params({
      entries: [done(1), done(2)],
      policy_type: text("count_based"),
      max_backups: float(1),
      always_keep_full: false,
    })),
    /malformed/,
  );
});

test("non-numeric timestamp among completed refuses when compared", () => {
  assert.throws(
    () => call(params({
      entries: [done(1), entry(text("completed"), text("full"), { kind: "other" })],
      policy_type: text("count_based"),
      max_backups: int(7),
      always_keep_full: false,
    })),
    /malformed/,
  );
});

test("string timestamps sort among themselves by batch rank", () => {
  const str = (rank: number) => ({ kind: "str", rank });
  const verdict = call(params({
    entries: [
      entry(text("completed"), text("full"), str(2)),
      entry(text("completed"), text("full"), str(0)),
      entry(text("completed"), text("full"), str(1)),
    ],
    policy_type: text("count_based"),
    max_backups: int(1),
    always_keep_full: false,
  }));
  assert.deepEqual(verdict.remove_indices, [1, 2]);
});

test("nan timestamp sorts with CPython timsort semantics", () => {
  const nan = { special: "nan", integer: false };
  const verdict = call(params({
    entries: [
      entry(text("completed"), text("full"), float(3)),
      entry(text("completed"), text("full"), nan),
      entry(text("completed"), text("full"), float(1)),
      entry(text("completed"), text("full"), float(2)),
    ],
    policy_type: text("count_based"),
    max_backups: int(2),
    always_keep_full: false,
  }));
  // CPython: [(0,3),(1,nan),(2,1),(3,2)].sort(key=ts) keeps
  // [0,1,2,3] order, so excess 2 removes idx0 and idx1.
  assert.deepEqual(verdict.remove_indices, [0, 1]);
});

test("cross-space payload claim is refused", () => {
  assert.throws(
    () => call(params({ backup_retention_space_id: "other-space" })),
    /space/,
  );
});
