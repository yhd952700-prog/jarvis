import assert from "node:assert/strict";
import test from "node:test";

import {
  RosterPayloadCoreError,
  dispatchRosterPayload,
} from "./roster-payload.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchRosterPayload({
    space_id: "global_legacy",
    method,
    params,
  }) as any;

test("registry: domain and band grouping judgement", () => {
  const out = call("registry", {
    kernels: [{ kernel: "context" }, { kernel: "policy" }, { kernel: "nope" }],
    layers: [
      { phase_text: "Phase 9", tests_truthy: true },
      { phase_text: "Phase 21", tests_truthy: false },
      { phase_text: "none", tests_truthy: true },
      { phase_text: "Phase 99", tests_truthy: true },
    ],
    error_stage: null,
    error_index: null,
  });
  assert.equal(out.error, null);
  assert.deepEqual(
    out.kernels.map((k: any) => k.domain),
    ["cognition", "governance", "other"],
  );
  assert.deepEqual(
    out.layers.map((l: any) => l.band),
    ["loop", "evo", "other", "other"],
  );
  assert.equal(out.layers[1].tests_use_value, false);
  assert.equal(out.domains.length, 4);
  assert.equal(out.bands.length, 4);
});

test("registry: unicode phase digits and superscript error", () => {
  const ok = call("registry", {
    kernels: [],
    layers: [{ phase_text: "Phase ١٢", tests_truthy: true }],
    error_stage: null,
    error_index: null,
  });
  assert.equal(ok.layers[0].band, "org");
  const bad = call("registry", {
    kernels: [],
    layers: [{ phase_text: "Phase ²", tests_truthy: true }],
    error_stage: null,
    error_index: null,
  });
  assert.equal(bad.error, "ValueError");
  assert.equal(bad.error_digits, "²");
});

test("providers: configured, mock and counts judgement", () => {
  const cat = call("provider_catalogue", {
    types: [{ kind: "str", value: "openai" }, { kind: "str", value: "mock" }],
  });
  assert.deepEqual(cat.items[0].required_env, ["OPENAI_API_KEY"]);
  assert.deepEqual(cat.items[1].required_env, []);
  const out = call("providers", {
    items: [
      {
        kind: "str", value: "openai", required_env: ["OPENAI_API_KEY"],
        keys_present: [], generic_key: false, equals_active: true,
        is_mock: false,
      },
      {
        kind: "str", value: "mock", required_env: [],
        keys_present: [], generic_key: false, equals_active: false,
        is_mock: true,
      },
      {
        kind: "str", value: "ollama", required_env: ["OLLAMA_BASE_URL"],
        keys_present: [], generic_key: false, equals_active: false,
        is_mock: false,
      },
    ],
    mode: { kind: "str", value: "mock" },
    error_index: null,
  });
  assert.deepEqual(
    out.items.map((i: any) => i.configured),
    [false, true, true],
  );
  assert.equal(out.registered_count, 3);
  assert.equal(out.configured_count, 2);
  assert.equal(out.items[0].is_active_provider_mock, true);
  assert.equal(out.items[1].label, "模拟服务（内置）");
});

test("totals and space guard", () => {
  const out = call("totals", {
    kernels: 14, layers: 14, employees: 2, available_truthy: true,
  });
  assert.deepEqual(out.totals, {
    kernels: 14, layers: 14, registry_entries: 28, employees: 2,
  });
  assert.equal(out.available, true);
  assert.throws(
    () =>
      dispatchRosterPayload({
        space_id: "global_legacy",
        method: "totals",
        params: { space_id: "other" },
      }),
    RosterPayloadCoreError,
  );
});
