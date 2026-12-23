import assert from "node:assert/strict";
import test from "node:test";

import {
  DrReadinessCoreError,
  dispatchDrReadiness,
} from "./dr-readiness-judgement.ts";

// Facts mirror the Python adapter: converted floats
// as class + exact IEEE-754 bits, the limit as its
// exact stored value. The status payload itself
// never crosses IPC.
function floatFact(value: number) {
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  return {
    cls: Number.isNaN(value)
      ? "nan"
      : value === Infinity
        ? "inf"
        : value === -Infinity
          ? "-inf"
          : "finite",
    bits: view.getBigUint64(0).toString(),
  };
}

function call(params: Record<string, unknown>) {
  return dispatchDrReadiness({
    space_id: "global_legacy",
    method: "dr_readiness_judgement",
    params,
  });
}

test("gate refuses non-dict status", () => {
  assert.deepEqual(
    call({ phase: "gate", status_is_dict: false }),
    { action: "refuse_status" },
  );
  assert.deepEqual(
    call({ phase: "gate", status_is_dict: true }),
    { action: "proceed" },
  );
});

test("latest truthiness selects the branch", () => {
  assert.deepEqual(
    call({
      phase: "latest",
      error_source: null,
      latest_truthy: false,
    }),
    { action: "no_backup" },
  );
  assert.deepEqual(
    call({
      phase: "latest",
      error_source: "latest_probe",
      latest_truthy: null,
    }),
    { action: "raise", source: "latest_probe" },
  );
});

test("age is strict-greater with NaN collapse", () => {
  const stale = call({
    phase: "age",
    now: floatFact(3600 * 100),
    timestamp: floatFact(0),
    max_age: { kind: "float", value: floatFact(48) },
  });
  assert.equal(stale.action, "age");
  assert.equal(stale.stale, true);
  // Exactly at the limit is not stale.
  const atLimit = call({
    phase: "age",
    now: floatFact(3600 * 48),
    timestamp: floatFact(0),
    max_age: { kind: "int", hex: "30" },
  });
  assert.equal(atLimit.stale, false);
  // NaN now collapses age to 0, never stale.
  const nanAge = call({
    phase: "age",
    now: floatFact(NaN),
    timestamp: floatFact(0),
    max_age: { kind: "float", value: floatFact(48) },
  });
  assert.equal(nanAge.stale, false);
  // NaN limit is never stale; Decimal NaN raises.
  const nanLimit = call({
    phase: "age",
    now: floatFact(3600 * 100),
    timestamp: floatFact(0),
    max_age: { kind: "float", value: floatFact(NaN) },
  });
  assert.equal(nanLimit.stale, false);
  assert.deepEqual(
    call({
      phase: "age",
      now: floatFact(0),
      timestamp: floatFact(0),
      max_age: { kind: "decimal_nan" },
    }),
    { action: "raise_decimal_nan" },
  );
  const typeRaise = call({
    phase: "age",
    now: floatFact(0),
    timestamp: floatFact(0),
    max_age: { kind: "other", type_name: "str" },
  });
  assert.equal(typeRaise.action, "raise_type");
  assert.match(String(typeRaise.message), /'float' and 'str'/);
});

test("final assembly keeps probe results in place", () => {
  const verdict = call({
    phase: "final",
    branch: "has_latest",
    stale: false,
    encrypted_truthy: true,
    restore_is_true: true,
    offsite_p1: true,
    offsite_p2: false,
    offsite_p3: true,
    offsite_p4: false,
    error_source: null,
  });
  assert.equal(verdict.local_ready, true);
  // ready uses the p2 probe, configured p3, action p4.
  assert.equal(verdict.ready, false);
  assert.deepEqual(verdict.findings, []);
  const offsite = verdict.offsite as Record<string, unknown>;
  assert.equal(offsite.configured, true);
  assert.equal(offsite.action, "hughes_approval_required");
  assert.equal(offsite.uploaded, false);
});

test("no backup findings and space guard", () => {
  const verdict = call({
    phase: "final",
    branch: "no_backup",
    stale: null,
    encrypted_truthy: null,
    restore_is_true: false,
    offsite_p1: false,
    offsite_p2: null,
    offsite_p3: false,
    offsite_p4: false,
    error_source: null,
  });
  assert.equal(verdict.local_ready, false);
  assert.equal(verdict.ready, false);
  const kinds = (
    verdict.findings as Array<Record<string, unknown>>
  ).map((f) => f.kind);
  assert.deepEqual(kinds, [
    "no_local_backup",
    "restore_drill_unverified",
    "offsite_not_configured",
  ]);
  assert.throws(
    () =>
      dispatchDrReadiness({
        space_id: "global_legacy",
        method: "dr_readiness_judgement",
        params: { phase: "gate", space_id: "other-space" },
      }),
    (error: unknown) =>
      error instanceof DrReadinessCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () => call({ phase: "bogus" }),
    (error: unknown) =>
      error instanceof DrReadinessCoreError &&
      error.reason === "bad_facts",
  );
});
