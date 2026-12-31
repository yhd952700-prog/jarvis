import assert from "node:assert/strict";
import test from "node:test";

import { dispatchDeletionProof } from "./deletion-proof.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchDeletionProof({
    space_id: "global_legacy",
    method,
    params,
  });
}

const num = (value: number) => ({ value });

test("tier: absent or unmeasured residual is unknown, never irrecoverable", () => {
  assert.deepEqual(call("tier", { residual_present: false }), {
    tier: "residual_unknown",
    irrecoverable_claim: false,
  });
  assert.equal(
    call("tier", {
      residual_present: true,
      residual_values: [num(0), null],
    }).tier,
    "residual_unknown",
  );
  // Unmeasured wins before malformed values are read (Python order).
  assert.equal(
    call("tier", {
      residual_present: true,
      residual_values: [null, { text: "bogus" }],
    }).tier,
    "residual_unknown",
  );
});

test("tier: positive is present; empty/negative measured nothing honest", () => {
  assert.deepEqual(
    call("tier", {
      residual_present: true,
      residual_values: [num(0), num(2)],
    }),
    { tier: "residual_present", irrecoverable_claim: false },
  );
  // 2026-12-24 closeout: negative/empty residual is a corrupt
  // or absent measurement -- unknown, never irrecoverable.
  assert.deepEqual(
    call("tier", {
      residual_present: true,
      residual_values: [num(0), num(-3)],
    }),
    { tier: "residual_unknown", irrecoverable_claim: false },
  );
  assert.deepEqual(
    call("tier", { residual_present: true, residual_values: [] }),
    { tier: "residual_unknown", irrecoverable_claim: false },
  );
  assert.deepEqual(
    call("tier", {
      residual_present: true,
      residual_values: [num(0), num(0)],
    }),
    { tier: "residual_zero", irrecoverable_claim: true },
  );
});

test("tier: Python int() semantics for bool/float/text, malformed refuses", () => {
  assert.equal(
    call("tier", {
      residual_present: true,
      residual_values: [{ bool: true }],
    }).tier,
    "residual_present",
  );
  // Fractional residual is corrupt, not a truncatable zero.
  assert.equal(
    call("tier", {
      residual_present: true,
      residual_values: [num(0.9)],
    }).tier,
    "residual_unknown",
  );
  assert.equal(
    call("tier", {
      residual_present: true,
      residual_values: [{ text: " 1_0 " }],
    }).tier,
    "residual_present",
  );
  assert.throws(
    () =>
      call("tier", {
        residual_present: true,
        residual_values: [{ text: "1.5" }],
      }),
    /malformed/,
  );
  assert.throws(
    () =>
      call("tier", {
        residual_present: true,
        residual_values: [{ special: "inf" }],
      }),
    /malformed/,
  );
});

const goodVerify = {
  schema: "jarvis.deletion-proof/v1",
  digest_match: true,
  space_checked: true,
  space_match: true,
  principal_checked: true,
  principal_match: true,
  audit_event_present: true,
  audit_found: true,
  audit_digest_match: true,
  audit_proof_match: true,
  audit_hash_state: "match",
};

test("verify: all facts good is ok, schema mismatch short-circuits", () => {
  assert.deepEqual(call("verify", goodVerify), { ok: true, reasons: [] });
  assert.deepEqual(
    call("verify", { ...goodVerify, schema: "other", digest_match: false }),
    { ok: false, reasons: ["schema_mismatch"] },
  );
});

test("verify: reasons aggregate in Python order", () => {
  const out = call("verify", {
    ...goodVerify,
    digest_match: false,
    space_match: false,
    principal_match: false,
    audit_digest_match: false,
    audit_proof_match: false,
    audit_hash_state: "mismatch",
  });
  assert.deepEqual(out.reasons, [
    "digest_mismatch",
    "space_mismatch",
    "principal_mismatch",
    "audit_digest_mismatch",
    "audit_proof_id_mismatch",
    "audit_event_hash_mismatch",
  ]);
  assert.equal(out.ok, false);
});

test("verify: unchecked bindings and audit absence states", () => {
  assert.deepEqual(
    call("verify", {
      ...goodVerify,
      space_checked: false,
      space_match: false,
      principal_checked: false,
      principal_match: false,
      audit_hash_state: "unchecked",
    }),
    { ok: true, reasons: [] },
  );
  assert.deepEqual(
    call("verify", { ...goodVerify, audit_event_present: false }).reasons,
    ["audit_event_missing"],
  );
  assert.deepEqual(
    call("verify", { ...goodVerify, audit_found: false }).reasons,
    ["audit_event_not_found"],
  );
});

test("status: proof filter, tier counts, latest tier, scanned", () => {
  const out = call("status", {
    events: [
      { action: "data.deletion_proof", tier: "residual_zero" },
      { action: "other", tier: "residual_zero" },
      { action: "data.deletion_proof", tier: "" },
      { action: "data.deletion_proof", tier: "residual_zero" },
    ],
  });
  assert.deepEqual(out, {
    proof_count: 3,
    tiers: { residual_zero: 2, unknown: 1 },
    last_tier: "residual_zero",
    scanned_events: 4,
  });
  assert.deepEqual(call("status", { events: [] }), {
    proof_count: 0,
    tiers: {},
    last_tier: "",
    scanned_events: 0,
  });
  // Ledger-wide total fact wins over the windowed count.
  const totalled = call("status", {
    events: [{ action: "data.deletion_proof", tier: "residual_zero" }],
    total_count: 42,
  });
  assert.equal(totalled.proof_count, 42);
  assert.equal(totalled.scanned_events, 1);
});

test("cross-space payload claim refused", () => {
  assert.throws(
    () =>
      call("tier", {
        deletion_proof_space_id: "other",
        residual_present: false,
      }),
    /space/,
  );
});

test("verify: tier/claim must match residual facts and coverage", () => {
  const consistent = {
    ...goodVerify,
    tier: "residual_zero",
    irrecoverable_claim: true,
    residual_present: true,
    residual_values: [{ value: 0 }],
    uncovered_categories: 0,
  };
  assert.deepEqual(call("verify", consistent), { ok: true, reasons: [] });
  // Semantically false claim with digest/audit facts all good.
  assert.deepEqual(
    call("verify", {
      ...consistent,
      residual_values: [{ value: 2 }],
    }).reasons,
    ["tier_claim_mismatch"],
  );
  assert.deepEqual(
    call("verify", { ...consistent, uncovered_categories: 1 }).reasons,
    ["residual_coverage_mismatch"],
  );
});
