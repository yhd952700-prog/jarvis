import assert from "node:assert/strict";
import test from "node:test";
import { dispatchDeathDiagnosis } from "./death-diagnosis.ts";

function diagnose(params: Record<string, unknown>) {
  return dispatchDeathDiagnosis({
    space_id: "global_legacy",
    method: "diagnose",
    params,
  }) as Record<string, unknown>;
}

const base = {
  death_kind: "vanished",
  planned: false,
  reason_present: false,
  killed_by_present: false,
  spawn_error_present: false,
  exit_code: { kind: "none", text: "", type_name: "NoneType" },
  signal_number: { kind: "none", text: "", type_name: "NoneType" },
  sigkill_value: 9,
  sigbus_value: 7,
  sigterm_value: 15,
  rss_peak_kb: { kind: "none", text: "", type_name: "NoneType" },
  rss_limit_kb: { kind: "none", text: "", type_name: "NoneType" },
  base_evidence: [] as string[],
  error_line_state: "unknown",
};

test("spawn and planned outrank signal and exit", () => {
  const spawn = diagnose({
    ...base,
    spawn_error_present: true,
    planned: true,
    signal_number: { kind: "int", text: "9", type_name: "int" },
  });
  assert.equal(spawn.cause_code, "spawn_failed");
  assert.equal(spawn.located, true);
  assert.equal(spawn.confidence, "certain");
  const planned = diagnose({ ...base, planned: true, reason_present: true });
  assert.equal(planned.cause_code, "planned");
});

test("sigkill oom threshold and unknown sender", () => {
  const sig = { kind: "int", text: "9", type_name: "int" };
  const oom = diagnose({
    ...base,
    death_kind: "signal",
    signal_number: sig,
    rss_peak_kb: { kind: "int", text: "900", type_name: "int" },
    rss_limit_kb: { kind: "int", text: "1000", type_name: "int" },
  });
  assert.equal(oom.cause_code, "sigkill_oom");
  assert.equal(oom.confidence, "probable");
  const unknown = diagnose({
    ...base,
    death_kind: "signal",
    signal_number: sig,
    rss_peak_kb: { kind: "int", text: "899", type_name: "int" },
    rss_limit_kb: { kind: "int", text: "1000", type_name: "int" },
  });
  assert.equal(unknown.cause_code, "sigkill_unknown");
});

test("error line is requested lazily only where needed", () => {
  const need = diagnose({
    ...base,
    death_kind: "exit_nonzero",
    exit_code: { kind: "int", text: "3", type_name: "int" },
  });
  assert.equal(need.need_error_line, true);
  const absent = diagnose({
    ...base,
    death_kind: "exit_nonzero",
    exit_code: { kind: "int", text: "3", type_name: "int" },
    error_line_state: "absent",
  });
  assert.equal(absent.cause_code, "exit_no_evidence");
  assert.equal(absent.located, false);
  const present = diagnose({
    ...base,
    death_kind: "exit_nonzero",
    exit_code: { kind: "int", text: "3", type_name: "int" },
    error_line_state: "present",
  });
  assert.equal(present.cause_code, "exit_error");
  assert.equal(present.confidence, "probable");
});

test("derive kind priority", () => {
  const derive = (params: Record<string, unknown>) =>
    dispatchDeathDiagnosis({
      space_id: "global_legacy",
      method: "derive_kind",
      params,
    }) as { kind: string };
  assert.equal(
    derive({ spawn_error_present: true, planned: true, exit_code: base.exit_code, signal_present: true }).kind,
    "spawn_failed",
  );
  assert.equal(
    derive({ spawn_error_present: false, planned: false, exit_code: { kind: "bool", text: "False", type_name: "bool" }, signal_present: true }).kind,
    "clean_exit",
  );
  assert.equal(
    derive({ spawn_error_present: false, planned: false, exit_code: base.exit_code, signal_present: false }).kind,
    "vanished",
  );
});

test("space guard refuses cross-space claim", () => {
  assert.throws(
    () =>
      dispatchDeathDiagnosis({
        space_id: "global_legacy",
        method: "diagnose",
        params: { ...base, death_diagnosis_space_id: "other" },
      }),
    /space/,
  );
});
