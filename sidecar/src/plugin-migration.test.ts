import assert from "node:assert/strict";
import test from "node:test";

import {
  PluginMigrationCoreError,
  dispatchPluginMigration,
} from "./plugin-migration.ts";

const call = (params: Record<string, unknown>) =>
  dispatchPluginMigration({
    space_id: "global_legacy",
    method: "classify",
    params,
  });

test("migratable: notes in network/optional/write/soft order", () => {
  assert.deepEqual(call({}), {
    status: "migratable",
    needs_network: false,
    reason_kind: "migratable",
    notes: [],
  });
  assert.deepEqual(
    call({
      has_network_calls: true,
      has_optional: true,
      has_param_write: true,
      has_soft_state: true,
    }),
    {
      status: "migratable",
      needs_network: true,
      reason_kind: "migratable",
      notes: ["network", "optional", "param_write", "soft_state"],
    },
  );
});

test("blocker order: credential gate, deps, subprocess, fixed, state", () => {
  assert.deepEqual(
    call({
      requires_internet: true,
      credential_gated: true,
      has_third_party: true,
      subprocess: true,
    }),
    {
      status: "blocked_network",
      needs_network: true,
      reason_kind: "blocked_network",
      notes: [],
    },
  );
  // Real network calls alone never credential-block.
  assert.equal(
    call({ has_network_calls: true, credential_gated: true }).status,
    "migratable",
  );
  assert.deepEqual(
    call({ has_network_calls: true, has_third_party: true, subprocess: true }),
    {
      status: "blocked_third_party_deps",
      needs_network: true,
      reason_kind: "blocked_third_party_deps",
      notes: ["network"],
    },
  );
  assert.equal(
    call({ subprocess: true, has_fixed_write: true }).reason_kind,
    "blocked_subprocess",
  );
  assert.equal(
    call({ has_fixed_write: true, has_data_state: true }).reason_kind,
    "blocked_fixed_write",
  );
  assert.deepEqual(call({ has_data_state: true, has_soft_state: true }), {
    status: "blocked_stateful",
    needs_network: false,
    reason_kind: "blocked_stateful",
    notes: [],
  });
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () => dispatchPluginMigration({
      space_id: "", method: "classify", params: {},
    }),
    PluginMigrationCoreError,
  );
  assert.throws(
    () => call({ plugin_migration_space_id: "other" }),
    PluginMigrationCoreError,
  );
  assert.throws(
    () => dispatchPluginMigration({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    PluginMigrationCoreError,
  );
});
