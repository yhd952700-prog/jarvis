import assert from "node:assert/strict";
import test from "node:test";

import {
  CausalWorldCoreError,
  dispatchCausalWorld,
} from "./causal-world-judgement.ts";

// Facts mirror the Python adapter: node/key indices,
// probe outcomes, converted floats as class + exact
// IEEE-754 bits. Names and payload text never cross.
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

function bitsOf(value: number) {
  return floatFact(value).bits;
}

function causal(params: Record<string, unknown>) {
  return dispatchCausalWorld({
    space_id: "sp1",
    method: "causal_check",
    params,
  });
}

function sandbox(params: Record<string, unknown>) {
  return dispatchCausalWorld({
    space_id: "sp1",
    method: "state_sandbox",
    params,
  });
}

test("space gate refuses invalid claims", () => {
  assert.deepEqual(
    causal({
      phase: "space",
      space_kind: "blank",
      error_source: null,
    }),
    { action: "refuse_space" },
  );
  assert.deepEqual(
    causal({
      phase: "space",
      space_kind: "ok",
      error_source: "space_probe",
    }),
    { action: "raise", source: "space_probe" },
  );
});

test("edge shape short-circuits in legacy order", () => {
  assert.deepEqual(
    causal({
      phase: "edge_shape",
      error_source: null,
      is_pair_type: true,
      pair_len: 2,
      elems: [{ is_str: false, strip_truthy: false }],
    }),
    { action: "refuse_edge_pair" },
  );
  assert.deepEqual(
    causal({
      phase: "edge_shape",
      error_source: null,
      is_pair_type: true,
      pair_len: 3,
      elems: [],
    }),
    { action: "refuse_edge_pair" },
  );
});

test("causal final reasons accumulate in legacy order", () => {
  const verdict = causal({
    phase: "causal_final",
    error_source: null,
    pairs: [[0, 1], [1, 0]],
    sample_lt_floor: true,
    confounders_truthy: false,
    refutation_truthy: false,
  });
  assert.equal(verdict.action, "verdict");
  assert.equal(verdict.identifiable, false);
  assert.deepEqual(verdict.reasons, [
    "graph_has_cycle",
    "insufficient_samples",
    "confounders_not_declared",
    "refutation_not_done",
  ]);
  const clean = causal({
    phase: "causal_final",
    error_source: null,
    pairs: [[0, 1], [2, 1]],
    sample_lt_floor: false,
    confounders_truthy: true,
    refutation_truthy: true,
  });
  assert.equal(clean.identifiable, true);
  assert.deepEqual(clean.reasons, []);
});

test("sample gate refuses bool and negative", () => {
  assert.deepEqual(
    causal({
      phase: "sample_gate",
      error_source: null,
      is_bool: true,
      is_int: true,
      lt_zero: false,
    }),
    { action: "refuse_sample" },
  );
});

test("sandbox delta guard checks after each delta", () => {
  const verdict = sandbox({
    phase: "delta",
    error_source: null,
    key_index: 0,
    state_bits: [bitsOf(1)],
    guard_indices: [0],
    value_kind: "int",
    value: floatFact(-2),
  });
  assert.deepEqual(verdict, { action: "refuse_negative" });
  const ok = sandbox({
    phase: "delta",
    error_source: null,
    key_index: 0,
    state_bits: [bitsOf(1)],
    guard_indices: [0],
    value_kind: "float",
    value: floatFact(0.5),
  });
  assert.equal(ok.action, "proceed");
  assert.deepEqual(ok.state_bits, [bitsOf(1.5)]);
});

test("sandbox finite judgement and unknown key", () => {
  assert.deepEqual(
    sandbox({
      phase: "initial_entry",
      error_source: null,
      key_index: 0,
      state_bits: [],
      value_kind: "bool",
      value: null,
    }),
    { action: "refuse_number" },
  );
  assert.deepEqual(
    sandbox({
      phase: "initial_entry",
      error_source: null,
      key_index: 0,
      state_bits: [],
      value_kind: "float",
      value: floatFact(Infinity),
    }),
    { action: "refuse_finite" },
  );
  assert.deepEqual(
    sandbox({
      phase: "delta",
      error_source: null,
      key_index: -1,
      state_bits: [bitsOf(1)],
      guard_indices: [],
      value_kind: "other",
      value: null,
    }),
    { action: "refuse_unknown_key" },
  );
});

test("space mismatch and unknown method refuse", () => {
  assert.throws(
    () =>
      dispatchCausalWorld({
        space_id: "sp1",
        method: "causal_check",
        params: { phase: "space", space_id: "sp2" },
      }),
    CausalWorldCoreError,
  );
  assert.throws(
    () =>
      dispatchCausalWorld({
        space_id: "sp1",
        method: "nope",
        params: {},
      }),
    CausalWorldCoreError,
  );
});
