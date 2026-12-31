import assert from "node:assert/strict";
import test from "node:test";

import { dispatchConsoleContract } from "./console-contract.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchConsoleContract({
    space_id: "global_legacy", method, params,
  });
}
const okSet = {
  console_index_present: true, ui2_index_present: false,
  stamp_primary_present: true, stamp_legacy_present: false,
  stamp_mirror_equal: false, stamp_parse_ok: true,
  stamp_is_dict: true, stamp_schema_match: true,
  backend_present: true, backend_extract_ok: true,
  declared_eq_backend: true,
  console_files_present: true, console_declared: true,
  console_fingerprint_match: true, console_count_parse_ok: true,
  console_count_match: true,
  ui2_files_present: false, ui2_declared: false,
  ui2_fingerprint_match: false, ui2_count_parse_ok: true,
  ui2_count_match: false,
  version_given: true, version_match: true,
};

test("build stamp surface selection", () => {
  assert.deepEqual(call("build_stamp", {
    console_present: true, ui2_present: false,
  }), { ok: true, code: "ok", sign_console: true, sign_ui2: false });
  assert.deepEqual(call("build_stamp", {
    console_present: false, ui2_present: true,
  }), { ok: true, code: "ok", sign_console: false, sign_ui2: true });
  assert.equal(call("build_stamp", {
    console_present: false, ui2_present: false,
  }).code, "empty");
});

test("verify set order and codes", () => {
  assert.deepEqual(call("verify_set", { ...okSet }),
    { ok: true, code: "ok" });
  assert.equal(call("verify_set", {
    ...okSet, console_index_present: false,
  }).code, "missing_index");
  // mirror drift beats missing/parse problems
  assert.equal(call("verify_set", {
    ...okSet, stamp_legacy_present: true, stamp_parse_ok: false,
  }).code, "stamp_mirror_mismatch");
  assert.equal(call("verify_set", {
    ...okSet, stamp_primary_present: false,
  }).code, "stamp_missing");
  assert.equal(call("verify_set", {
    ...okSet, stamp_parse_ok: false,
  }).code, "stamp_unparseable");
  assert.equal(call("verify_set", {
    ...okSet, stamp_schema_match: false,
  }).code, "stamp_schema");
  assert.equal(call("verify_set", {
    ...okSet, backend_extract_ok: false,
  }).code, "backend_unreadable");
  assert.equal(call("verify_set", {
    ...okSet, backend_present: false,
  }).code, "backend_missing");
  assert.equal(call("verify_set", {
    ...okSet, declared_eq_backend: false,
  }).code, "contract_mismatch");
  assert.equal(call("verify_set", {
    ...okSet, console_fingerprint_match: false,
  }).code, "console_fingerprint");
  assert.equal(call("verify_set", {
    ...okSet, console_count_parse_ok: false,
  }).code, "console_count_invalid");
  assert.equal(call("verify_set", {
    ...okSet, console_count_match: false,
  }).code, "console_count");
  assert.equal(call("verify_set", {
    ...okSet, console_files_present: false,
  }).code, "console_declared_absent");
  assert.equal(call("verify_set", {
    ...okSet, ui2_declared: true,
  }).code, "ui2_missing_index");
  assert.equal(call("verify_set", {
    ...okSet, ui2_files_present: true,
  }).code, "ui2_unsigned");
  assert.equal(call("verify_set", {
    ...okSet, version_match: false,
  }).code, "version_mismatch");
  // version not given skips the version check
  assert.equal(call("verify_set", {
    ...okSet, version_given: false, version_match: false,
  }).code, "ok");
});

test("health, installed, selection", () => {
  assert.deepEqual(call("verify_health", {
    running_present: true, running_eq_expected: true,
  }), { ok: true, code: "ok" });
  assert.equal(call("verify_health", {
    running_present: false, running_eq_expected: false,
  }).code, "health_missing");
  assert.equal(call("verify_health", {
    running_present: true, running_eq_expected: false,
  }).code, "health_mismatch");
  assert.deepEqual(call("installed_applicable", {
    console_dir_present: false, ui2_dir_present: false,
  }), { ok: true, code: "ok", applicable: false });
  assert.equal(call("installed_applicable", {
    console_dir_present: false, ui2_dir_present: true,
  }).applicable, true);
  assert.deepEqual(call("package_select", {
    entries: [
      { kind: "console", is_dir: false },
      { kind: "other", is_dir: false },
      { kind: "backend", is_dir: false },
      { kind: "ui2", is_dir: true },
      { kind: "stamp", is_dir: false },
    ],
  }), { ok: true, code: "ok", include: [0, 2, 4] });
  assert.deepEqual(call("files_select", {
    entries: [
      { stamp: false, console_prefix: true, ui2_prefix: false },
      { stamp: true, console_prefix: true, ui2_prefix: false },
      { stamp: false, console_prefix: false, ui2_prefix: true },
      { stamp: false, console_prefix: false, ui2_prefix: false },
    ],
  }), { ok: true, code: "ok", console: [0], ui2: [2] });
});

test("space guard and unknown method refuse", () => {
  assert.throws(() => dispatchConsoleContract({
    space_id: "global_legacy", method: "verify_health",
    params: { space_id: "other" },
  }), /space/);
  assert.throws(() => dispatchConsoleContract({
    space_id: "", method: "verify_health", params: {},
  }), /space_id/);
  assert.throws(() => dispatchConsoleContract({
    space_id: "global_legacy", method: "nope", params: {},
  }), /unknown/);
});
