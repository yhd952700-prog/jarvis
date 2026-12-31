import assert from "node:assert/strict";
import test from "node:test";

import { dispatchTwaStatus, TwaStatusCoreError } from "./twa-status.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchTwaStatus({ space_id: "global_legacy", method, params });

test("inspect_pwa: short-circuit states keep icons_ok false", () => {
  for (const [state, kind] of [
    ["no_dir", "no_dir"],
    ["no_manifest", "no_manifest"],
    ["parse_error", "parse_error"],
  ]) {
    assert.deepEqual(call("inspect_pwa", { manifest_state: state }), {
      ready: false,
      icons_ok: false,
      missing: [{ kind }],
    });
  }
});

test("inspect_pwa: display complaint precedes icons, icons_ok ignores it", () => {
  const icons = [
    { sizes: "512x512", purpose: "any", file_present: true },
    { sizes: "512x512", purpose: "maskable", file_present: true },
  ];
  assert.deepEqual(
    call("inspect_pwa", {
      manifest_state: "ok",
      display: "browser",
      icons,
    }),
    {
      ready: false,
      icons_ok: true,
      missing: [{ kind: "display_not_standalone" }],
    },
  );
  assert.deepEqual(
    call("inspect_pwa", {
      manifest_state: "ok",
      display: "standalone",
      icons,
    }),
    { ready: true, icons_ok: true, missing: [] },
  );
});

test("inspect_pwa: purpose substring + any default quirks preserved", () => {
  // "company" contains "any"; missing purpose defaults to "any".
  const outcome = call("inspect_pwa", {
    manifest_state: "ok",
    display: "standalone",
    icons: [
      { sizes: "512x512", purpose: "company", file_present: false },
      { sizes: "512x512", purpose: "", file_present: true },
    ],
  });
  assert.deepEqual(outcome, {
    ready: false,
    icons_ok: false,
    missing: [
      { kind: "icon_file_missing", icon_index: 0 },
      {
        kind: "icon_entry_missing",
        sizes: "512x512",
        purpose: "maskable",
      },
    ],
  });
});

test("inspect_kit: absent kit zeroes every flag", () => {
  assert.deepEqual(
    call("inspect_kit", {
      present: false,
      build_script_present: true,
      host_nonempty: true,
      fingerprint_count: 1,
      fingerprint_placeholder_count: 0,
    }),
    {
      present: false,
      host_configured: false,
      assetlinks_filled: false,
      build_script_present: false,
      guide_present: false,
      keystore_present: false,
    },
  );
});

test("inspect_kit: placeholder markers block host and assetlinks", () => {
  const base = {
    present: true,
    build_script_present: true,
    guide_present: true,
    keystore_present: false,
    host_nonempty: true,
    host_has_example_marker: false,
    host_has_replace_marker: false,
    fingerprint_count: 2,
    fingerprint_placeholder_count: 0,
  };
  assert.equal(call("inspect_kit", base).host_configured, true);
  assert.equal(call("inspect_kit", base).assetlinks_filled, true);
  assert.equal(
    call("inspect_kit", { ...base, host_has_example_marker: true })
      .host_configured,
    false,
  );
  assert.equal(
    call("inspect_kit", { ...base, fingerprint_placeholder_count: 1 })
      .assetlinks_filled,
    false,
  );
  assert.equal(
    call("inspect_kit", { ...base, fingerprint_count: 0 })
      .assetlinks_filled,
    false,
  );
});

test("summarize: step order and ready_to_build quirks", () => {
  assert.deepEqual(
    call("summarize", {
      pwa_ready: false,
      kit_present: false,
      host_configured: false,
      keystore_present: true,
      assetlinks_filled: false,
    }),
    {
      ready_to_build: false,
      step_kinds: ["pwa_not_ready", "kit_absent", "keystore_warning"],
    },
  );
  // Keystore warning + unfilled assetlinks never block ready_to_build.
  assert.deepEqual(
    call("summarize", {
      pwa_ready: true,
      kit_present: true,
      host_configured: true,
      keystore_present: true,
      assetlinks_filled: false,
    }),
    {
      ready_to_build: true,
      step_kinds: ["keystore_warning", "assetlinks_unfilled"],
    },
  );
  assert.deepEqual(
    call("summarize", {
      pwa_ready: true,
      kit_present: true,
      host_configured: true,
      keystore_present: false,
      assetlinks_filled: true,
    }),
    { ready_to_build: true, step_kinds: ["ready"] },
  );
});

test("space guard refuses cross-space payload claims", () => {
  assert.throws(
    () => call("summarize", { space_id: "other-space" }),
    (error: unknown) =>
      error instanceof TwaStatusCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () => call("summarize", { twa_status_space_id: "other-space" }),
    (error: unknown) =>
      error instanceof TwaStatusCoreError &&
      error.reason === "space_mismatch",
  );
});
