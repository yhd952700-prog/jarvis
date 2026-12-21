import assert from "node:assert/strict";
import test from "node:test";

import {
  CompatMatrixCoreError,
  dispatchCompatMatrix,
} from "./compat-matrix.ts";

const SURFACES = [
  "plugin", "connector", "provider", "db",
  "api", "config", "credential", "signing",
];
const rows = (surfaces: string[]) =>
  surfaces.map((surface) => ({
    surface, note_empty: false, evidence_empty: false,
  }));
const call = (params: Record<string, unknown>) =>
  dispatchCompatMatrix({
    space_id: "global_legacy", method: "validate", params,
  });

test("validate: eight surfaces present passes, duplicates collapse", () => {
  assert.deepEqual(call({ rows: rows(SURFACES) }), { valid: true });
  assert.deepEqual(
    call({ rows: rows([...SURFACES].reverse().concat("db")) }),
    { valid: true },
  );
});

test("validate: missing surfaces sorted, judged before row gaps", () => {
  const gap = rows(["signing", "plugin"]);
  gap[0].note_empty = true;
  assert.deepEqual(call({ rows: gap }), {
    valid: false,
    kind: "missing",
    missing: ["api", "config", "connector", "credential", "db", "provider"],
  });
  assert.deepEqual(call({ rows: [] }), {
    valid: false,
    kind: "missing",
    missing: [...SURFACES].sort(),
  });
});

test("validate: first row lacking note/evidence reported by index", () => {
  const all = rows(SURFACES);
  all[5].evidence_empty = true;
  all[2].note_empty = true;
  assert.deepEqual(call({ rows: all }), {
    valid: false, kind: "lacks", index: 2,
  });
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () => dispatchCompatMatrix({
      space_id: "", method: "validate", params: {},
    }),
    CompatMatrixCoreError,
  );
  assert.throws(
    () => call({ rows: rows(SURFACES), compat_matrix_space_id: "other" }),
    CompatMatrixCoreError,
  );
  assert.throws(
    () => dispatchCompatMatrix({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    CompatMatrixCoreError,
  );
});
