import assert from "node:assert/strict";
import test from "node:test";

import {
  LayoutRatiosCoreError,
  dispatchLayoutRatios,
} from "./layout-ratios.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchLayoutRatios({
    space_id: "global_legacy",
    method,
    params,
  }) as any;

const env = (value: string) => [...value].map((ch) => ch.codePointAt(0));
const intFact = (value: number | string) => ({
  kind: "int",
  value: String(value),
});
const resolve = (params: Record<string, unknown>) =>
  call("resolve", {
    env: env("1"),
    viewport: intFact(1440),
    roster: { kind: "none" },
    roster_collapsed_truthy: false,
    panel: { kind: "omitted" },
    panel_open_truthy: true,
    ...params,
  });

test("enabled: wordlist with python strip/lower semantics", () => {
  for (const value of ["", "1", "true", " TRUE ", "yes", "on", "\x1cyes\x1c"]) {
    assert.equal(call("enabled", { env: env(value) }).enabled, true, value);
  }
  for (const value of ["0", "false", "no", "off", "garbage", "\ufefftrue"]) {
    assert.equal(call("enabled", { env: env(value) }).enabled, false, value);
  }
});

test("clamp: contract range, no flag check, invalid refused", () => {
  assert.equal(call("clamp", { width: intFact(100) }).width, "256");
  assert.equal(call("clamp", { width: intFact(900) }).width, "480");
  assert.equal(call("clamp", { width: intFact(320) }).width, "320");
  assert.throws(
    () => call("clamp", { width: { kind: "other" } }),
    (err: any) =>
      err instanceof LayoutRatiosCoreError &&
      err.reason === "invalid_roster_width" &&
      err.message === "roster width must be an integer number of pixels",
  );
});

test("resolve desktop: defaults, panel overlay, roster collapse", () => {
  const out = resolve({});
  assert.equal(out.mode, "desktop");
  assert.equal(out.roster_width, "316");
  assert.equal(out.panel_width, "384");
  assert.equal(out.panel_inline_state, "open");
  assert.equal(out.chat_width, "740");
  assert.equal(out.chat_meets_min, true);

  const overlay = resolve({ viewport: intFact(1000) });
  assert.equal(overlay.panel_inline_state, "false");
  assert.equal(overlay.panel_overlay_state, "true");
  assert.equal(overlay.chat_width, "684");

  const collapsed = resolve({
    viewport: intFact(799),
    roster: intFact(480),
  });
  assert.equal(collapsed.roster_width, "72");
  assert.equal(collapsed.chat_width, "727");

  const closed = resolve({
    viewport: intFact(900),
    panel_open_truthy: false,
  });
  assert.equal(closed.panel_inline_state, "open");
  assert.equal(closed.panel_overlay_state, "open");
  assert.equal(closed.chat_width, "584");
});

test("resolve mobile: overlays, full-width chat, honest below-min", () => {
  const out = resolve({ viewport: intFact(390) });
  assert.equal(out.mode, "mobile");
  assert.equal(out.roster_overlay, true);
  assert.equal(out.panel_inline_state, "false");
  assert.equal(out.panel_overlay_state, "open");
  assert.equal(out.chat_width, "390");
  assert.equal(out.chat_meets_min, true);
  const tiny = resolve({ viewport: intFact(280) });
  assert.equal(tiny.chat_meets_min, false);
  assert.equal(tiny.roster_width, "280");
});

test("resolve: disabled first, then validation order", () => {
  assert.throws(
    () => resolve({ env: env("0"), viewport: { kind: "other" } }),
    (err: any) => err.reason === "disabled",
  );
  assert.throws(
    () => resolve({ viewport: intFact(0) }),
    (err: any) =>
      err.reason === "viewport_not_positive" &&
      err.message === "viewport width must be positive",
  );
  assert.throws(
    () => resolve({ panel: intFact(0) }),
    (err: any) => err.reason === "panel_not_positive",
  );
  // Mobile and collapsed-desktop never validate the roster width.
  assert.equal(
    resolve({ viewport: intFact(390), roster: { kind: "other" } }).mode,
    "mobile",
  );
  assert.equal(
    resolve({ roster: { kind: "other" }, roster_collapsed_truthy: true })
      .roster_width,
    "72",
  );
});

test("config: contract constants from the core", () => {
  assert.deepEqual(call("config", {}), {
    roster_default_width: 316,
    roster_min_width: 256,
    roster_max_width: 480,
    roster_collapsed_width: 72,
    panel_default_width: 384,
    chat_min_width: 320,
    mobile_breakpoint: 768,
  });
});

test("space claim mismatch refused", () => {
  assert.throws(
    () => call("config", { space_id: "other-space" }),
    LayoutRatiosCoreError,
  );
});
