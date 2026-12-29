import assert from "node:assert/strict";
import test from "node:test";
import { UploadScanCoreError, dispatchUploadScan }
  from "./upload-scan-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchUploadScan(
    { space_id: "acct1", method: "scan", params });
}
const clean = { phase: "preliminary", eicar: false,
  archive_kind: "none", archive_corrupt: false,
  entry_count: 0, total_uncompressed: 0, data_len: 3,
  any_bad_member: false, any_macro: false,
  ole_compound: false };

test("preliminary findings in legacy order", () => {
  assert.deepEqual(call(clean),
    { findings: [], run_clamav: true });
  assert.deepEqual(call({ ...clean, eicar: true,
    archive_kind: "zip", entry_count: 10001,
    total_uncompressed: 2 * 1024 ** 3 + 1,
    data_len: 100, any_bad_member: true,
    any_macro: true, ole_compound: true }), {
    findings: ["eicar_test_signature",
      "archive_too_many_entries",
      "archive_uncompressed_too_large",
      "archive_bomb_ratio", "archive_path_traversal",
      "office_macro_present",
      "ole_compound_legacy_office"],
    run_clamav: false });
  assert.deepEqual(call({ ...clean, archive_kind: "tar",
    archive_corrupt: true, entry_count: 99999 }), {
    findings: ["archive_corrupt"], run_clamav: false });
  // tar macro + corrupt-without-kind fail closed (scan-check-f)
  assert.deepEqual(call({ ...clean, archive_kind: "tar",
    any_macro: true }), {
    findings: ["office_macro_present"], run_clamav: false });
  assert.deepEqual(call({ ...clean, archive_corrupt: true }), {
    findings: ["archive_corrupt"], run_clamav: false });
  // ratio floor: small total never bomb, at-cap entries ok
  assert.deepEqual(call({ ...clean, archive_kind: "zip",
    entry_count: 10000, total_uncompressed: 10 * 1024 ** 2,
    data_len: 1 }), { findings: [], run_clamav: true });
});

test("final clamav sequencing and ok verdict", () => {
  const fin = { phase: "final", finding_count: 0,
    clamav_present: true, clamav_ran: true,
    clamav_error: false, clamav_returncode: 0 };
  assert.deepEqual(call(fin), { append: null,
    scanner: "clamav+builtin-archive", ok: true });
  assert.deepEqual(call({ ...fin, clamav_returncode: 1 }),
    { append: "clamav_infected",
      scanner: "clamav+builtin-archive", ok: false });
  assert.deepEqual(call({ ...fin, clamav_error: true,
    clamav_ran: false, clamav_returncode: null }),
    { append: "clamav_unavailable",
      scanner: "builtin-archive", ok: false });
  assert.deepEqual(call({ ...fin, finding_count: 2,
    clamav_ran: false, clamav_returncode: null }),
    { append: null, scanner: "builtin-archive",
      ok: false });
  assert.deepEqual(call({ ...fin, clamav_present: false,
    clamav_ran: false, clamav_returncode: null }),
    { append: null, scanner: "builtin-archive",
      ok: true });
});

test("space mismatch and unknown method refuse", () => {
  assert.throws(() => dispatchUploadScan({
    space_id: "a1", method: "scan",
    params: { ...clean, space_id: "a2" },
  }), UploadScanCoreError);
  assert.throws(() => dispatchUploadScan({
    space_id: "a1", method: "nope", params: {},
  }), UploadScanCoreError);
  assert.throws(() => call({ phase: "preliminary" }),
    UploadScanCoreError);
});
