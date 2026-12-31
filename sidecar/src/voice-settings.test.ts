import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchVoiceSettings,
  parsePythonInt,
  VoiceSettingsCoreError,
} from "./voice-settings.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchVoiceSettings({ space_id: "global_legacy", method, params });

const intFact = (value: number) => ({ kind: "int", value: String(value) });

test("resolve_load: stored legal values kept, illegal sanitised", () => {
  assert.deepEqual(
    call("resolve_load", {
      silence: intFact(600),
      interrupt_min: intFact(200),
      cooldown: intFact(0),
      env_raw: null,
    }),
    {
      silence_source: "stored",
      silence_value: 800,
      env_override: false,
      interrupt_source: "stored",
      interrupt_value: 300,
      cooldown_source: "stored",
      cooldown_value: 500,
    },
  );
  const bad = call("resolve_load", {
    silence: intFact(500),
    interrupt_min: intFact(5),
    cooldown: intFact(99999),
    env_raw: null,
  });
  assert.equal(bad.silence_source, "default");
  assert.equal(bad.interrupt_source, "default");
  assert.equal(bad.cooldown_source, "default");
});

test("resolve_load: float silence option kept, bool cooldown kept", () => {
  const outcome = call("resolve_load", {
    silence: { kind: "float", value: 800.0 },
    interrupt_min: { kind: "float", value: 300.0 },
    cooldown: { kind: "bool", value: true },
    env_raw: null,
  });
  assert.equal(outcome.silence_source, "stored");
  assert.equal(outcome.interrupt_source, "default");
  assert.equal(outcome.cooldown_source, "stored");
});

test("resolve_load: env override only on exact option", () => {
  for (const [raw, expected] of [
    ["1200", true],
    [" 600 ", true],
    ["+400", true],
    ["1_200", true],
    ["999", false],
    ["800.0", false],
    ["_800", false],
    ["", false],
  ] as const) {
    const outcome = call("resolve_load", {
      silence: intFact(600),
      interrupt_min: intFact(300),
      cooldown: intFact(500),
      env_raw: raw,
    });
    assert.equal(outcome.env_override, expected, raw);
    assert.equal(
      outcome.silence_source,
      expected ? "env" : "stored",
      raw,
    );
  }
});

test("parsePythonInt: Python int() quirks", () => {
  assert.equal(parsePythonInt("٨٠٠"), 800);
  assert.equal(parsePythonInt("\u001c400\u0085"), 400);
  assert.equal(parsePythonInt("8__00"), null);
  assert.equal(parsePythonInt("800_"), null);
  assert.equal(parsePythonInt("+"), null);
  assert.equal(parsePythonInt("9".repeat(4301)), null);
  assert.equal(parsePythonInt("²00"), null);
});

test("validate_save: first refused field order", () => {
  assert.deepEqual(
    call("validate_save", {
      silence: intFact(800),
      interrupt_min: intFact(300),
      cooldown: intFact(500),
    }),
    { ok: true, field: null },
  );
  assert.deepEqual(
    call("validate_save", {
      silence: intFact(500),
      interrupt_min: intFact(5),
      cooldown: intFact(-1),
    }),
    { ok: false, field: "silence" },
  );
  assert.deepEqual(
    call("validate_save", {
      silence: intFact(800),
      interrupt_min: { kind: "bool", value: true },
      cooldown: intFact(-1),
    }),
    { ok: false, field: "interrupt_min" },
  );
  assert.deepEqual(
    call("validate_save", {
      silence: { kind: "float", value: 800.0 },
      interrupt_min: intFact(300),
      cooldown: { kind: "bool", value: false },
    }),
    { ok: true, field: null },
  );
});

test("space guard: missing envelope and cross-space claim refused", () => {
  assert.throws(
    () =>
      dispatchVoiceSettings({
        space_id: "",
        method: "validate_save",
        params: {},
      }),
    VoiceSettingsCoreError,
  );
  assert.throws(
    () =>
      call("validate_save", {
        voice_settings_space_id: "other-space",
        silence: intFact(800),
        interrupt_min: intFact(300),
        cooldown: intFact(500),
      }),
    /space/,
  );
  assert.throws(() => call("nope", {}), VoiceSettingsCoreError);
});
