import assert from "node:assert/strict";
import test from "node:test";

import {
  EdgeReadinessCoreError,
  dispatchEdgeReadiness,
} from "./edge-readiness-judgement.ts";

// Facts mirror the Python adapter: probe outcomes,
// licence sha256, exact rational numeric facts.
// The licence name never crosses IPC.
const MIT =
  "e5dcffe836b6ec8a58e492419b550e65fb8cbdc308503979e5dacb33ac7ea3b7";
const GPL =
  "0000000000000000000000000000000000000000000000000000000000000000";

function call(params: Record<string, unknown>) {
  return dispatchEdgeReadiness({
    space_id: "global_legacy",
    method: "assess_edge_readiness",
    params,
  });
}

function intFact(n: number) {
  return { kind: "int", cls: "finite", num: String(n), den: "1", value: null };
}

test("target phase gates cloud and unknown", () => {
  assert.deepEqual(
    call({ phase: "target", error_source: null, cloud_eq: true, local_neq: null }),
    { action: "cloud" },
  );
  assert.deepEqual(
    call({ phase: "target", error_source: null, cloud_eq: false, local_neq: true }),
    { action: "unknown_target" },
  );
  assert.deepEqual(
    call({ phase: "target", error_source: null, cloud_eq: false, local_neq: false }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({ phase: "target", error_source: "target_probe", cloud_eq: null, local_neq: null }),
    { action: "raise", source: "target_probe" },
  );
});

test("assess phase ready and reason order", () => {
  assert.deepEqual(
    call({
      phase: "assess", error_source: null, license_sha256: MIT,
      size: intFact(100), ram: intFact(1000), disk: intFact(500),
    }),
    { action: "verdict", ready: true, reasons: [] },
  );
  assert.deepEqual(
    call({
      phase: "assess", error_source: null, license_sha256: GPL,
      size: intFact(-1),
      ram: { kind: "bool", cls: null, num: null, den: null, value: null },
      disk: { kind: "other", cls: null, num: null, den: null, value: null },
    }),
    {
      action: "verdict", ready: false,
      reasons: ["license_not_allowed", "size_invalid", "ram_invalid", "disk_invalid"],
    },
  );
});

test("assess phase disk and ram headroom, nan quirk", () => {
  assert.deepEqual(
    call({
      phase: "assess", error_source: null, license_sha256: MIT,
      size: intFact(400), ram: intFact(500), disk: intFact(300),
    }),
    {
      action: "verdict", ready: false,
      reasons: ["disk_insufficient", "ram_insufficient"],
    },
  );
  assert.deepEqual(
    call({
      phase: "assess", error_source: null, license_sha256: MIT,
      size: { kind: "float", cls: "nan", num: null, den: null, value: "nan" },
      ram: intFact(0), disk: intFact(0),
    }),
    { action: "verdict", ready: true, reasons: [] },
  );
});

test("space guard and bad facts refuse", () => {
  assert.throws(
    () => dispatchEdgeReadiness({
      space_id: "global_legacy",
      method: "assess_edge_readiness",
      params: { phase: "target", space_id: "other" },
    }),
    EdgeReadinessCoreError,
  );
  assert.throws(
    () => call({ phase: "nope" }),
    EdgeReadinessCoreError,
  );
});
