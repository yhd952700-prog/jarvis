import assert from "node:assert/strict";
import test from "node:test";

import {
  LocalModelCoreError,
  dispatchLocalModel,
} from "./local-model.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchLocalModel({
    space_id: "global_legacy",
    method,
    params,
  }) as any;

const assess = (over: Record<string, unknown> = {}) =>
  call("assess", {
    llama_spec_present: false,
    llama_model_file_present: false,
    ollama_probe_ok: true,
    ollama_state: "not_installed",
    ollama_has_models: false,
    ...over,
  });

test("assess: stub always available, real backends tiered", () => {
  const out = assess();
  assert.deepEqual(
    out.backends.map((b: any) => [b.backend, b.tier, b.available]),
    [
      ["stub", "test_double", true],
      ["llama_cpp", "engine_missing", false],
      ["ollama", "engine_missing", false],
    ],
  );
  assert.equal(out.ready, false);
  assert.equal(out.status_tier, "engine_missing");
  assert.equal(out.pick, null);
});

test("assess: llama model missing vs available, ollama states", () => {
  const missing = assess({ llama_spec_present: true });
  assert.equal(missing.backends[1].tier, "model_missing");
  assert.equal(missing.status_tier, "installed_no_model");

  const ready = assess({
    llama_spec_present: true,
    llama_model_file_present: true,
    ollama_state: "running_no_model",
  });
  assert.equal(ready.backends[1].tier, "available");
  assert.equal(ready.backends[1].model_source, "llama_path");
  assert.equal(ready.backends[2].tier, "no_model_pulled");
  assert.equal(ready.ready, true);
  assert.equal(ready.status_tier, "available");
  assert.equal(ready.pick, "llama_cpp");

  const ollama = assess({
    ollama_state: "available",
    ollama_has_models: true,
  });
  assert.equal(ollama.backends[2].available, true);
  assert.equal(ollama.backends[2].model_source, "probe_first");
  assert.equal(ollama.pick, "ollama");

  const daemon = assess({ ollama_state: "installed_not_running" });
  assert.equal(daemon.backends[2].tier, "daemon_not_running");
  assert.equal(daemon.status_tier, "installed_no_model");

  const weird = assess({ ollama_state: "something_else" });
  assert.equal(weird.backends[2].tier, "daemon_unreachable");
  assert.equal(weird.status_tier, "engine_missing");

  const failed = assess({ ollama_probe_ok: false, ollama_state: null });
  assert.equal(failed.backends[2].tier, "daemon_unreachable");
  assert.equal(failed.backends[2].model_source, "none");
  assert.equal(failed.backends[2].detail_kind, "ollama_probe_failed");
});

test("route: empty prompt, explicit, unknown, pick flow", () => {
  assert.deepEqual(
    call("route", {
      prompt_empty: true,
      requested_backend: "stub",
      pick_computed: false,
      pick_backend: null,
    }),
    { chosen: null, error_code: "empty_prompt", needs_pick: false },
  );
  assert.deepEqual(
    call("route", {
      prompt_empty: false,
      requested_backend: "bogus",
      pick_computed: false,
      pick_backend: null,
    }),
    { chosen: null, error_code: "unknown_backend", needs_pick: false },
  );
  assert.deepEqual(
    call("route", {
      prompt_empty: false,
      requested_backend: null,
      pick_computed: false,
      pick_backend: null,
    }),
    { chosen: null, error_code: null, needs_pick: true },
  );
  assert.deepEqual(
    call("route", {
      prompt_empty: false,
      requested_backend: "",
      pick_computed: true,
      pick_backend: null,
    }),
    { chosen: null, error_code: "no_local_model", needs_pick: false },
  );
  assert.deepEqual(
    call("route", {
      prompt_empty: false,
      requested_backend: null,
      pick_computed: true,
      pick_backend: "ollama",
    }),
    { chosen: "ollama", error_code: null, needs_pick: false },
  );
});

test("space claim mismatch and unknown method refused", () => {
  assert.throws(
    () =>
      dispatchLocalModel({
        space_id: "global_legacy",
        method: "assess",
        params: { space_id: "other-space" },
      }),
    LocalModelCoreError,
  );
  assert.throws(() => call("nope", {}), LocalModelCoreError);
});
