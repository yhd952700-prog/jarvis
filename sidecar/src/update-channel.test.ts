import assert from "node:assert/strict";
import test from "node:test";

import {
  UpdateChannelCoreError,
  dispatchUpdateChannel,
} from "./update-channel.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchUpdateChannel({
    space_id: "global_legacy",
    method,
    params,
  });
}

const str = (value: string) => ({ kind: "str", value });

test("normalize: blank means stable, unknown refused verbatim", () => {
  assert.equal(call("normalize", { value: { kind: "none" } }).channel, "stable");
  assert.equal(call("normalize", { value: str("  ") }).channel, "stable");
  assert.equal(call("normalize", { value: str(" TESTING ") }).channel, "testing");
  assert.throws(
    () => call("normalize", { value: str("beta"), context: "更新通道配置" }),
    (error: unknown) =>
      error instanceof UpdateChannelCoreError &&
      error.reason === "update_channel_invalid" &&
      error.message === "更新通道配置无效：'beta'（只支持 stable / testing）",
  );
});

test("prerelease: PEP 440 pre/dev segments only", () => {
  for (const [version, expected] of [
    ["2.1.0", false],
    ["2.1.0rc1", true],
    ["1.0a1.dev1", true],
    ["1.0.dev1", true],
    ["1.0.post1", false],
    ["1.0-1", false],
    ["1.0+dev", false],
    ["v1.2.3", false],
    ["1!1.0a1", true],
    ["not-a-version", false],
    ["", false],
  ] as const) {
    assert.equal(
      call("is_prerelease", { version_text: version }).is_prerelease,
      expected,
      version,
    );
  }
});

test("infer: explicit wins, legacy inferred from prerelease", () => {
  assert.equal(
    call("infer", { version_text: "2.1.0rc1", explicit: null }).channel,
    "testing",
  );
  assert.equal(
    call("infer", { version_text: "2.1.0", explicit: null }).channel,
    "stable",
  );
  assert.equal(
    call("infer", { version_text: "2.1.0", explicit: str("testing") }).channel,
    "testing",
  );
  assert.throws(
    () => call("infer", { version_text: "2.1.0", explicit: str("nightly") }),
    /发布清单 channel无效：'nightly'/,
  );
});

test("eligible: testing sees all, stable double-checks prerelease", () => {
  const items = [
    { channel: str("stable"), version_text: "2.0.0" },
    { channel: str("stable"), version_text: "2.1.0rc1" },
    { channel: str("Stable"), version_text: "2.0.0" },
    { channel: null, version_text: "2.0.0" },
    { channel: null, version_text: "2.1.0rc1" },
    { channel: str("testing"), version_text: "2.0.0" },
  ];
  assert.deepEqual(
    call("eligible", { channel: str("stable"), items }).eligible,
    [true, false, false, true, false, false],
  );
  assert.deepEqual(
    call("eligible", { channel: str("testing"), items }).eligible,
    [true, true, true, true, true, true],
  );
  // Empty list never validates the channel (old semantics).
  assert.deepEqual(
    call("eligible", { channel: str("beta"), items: [] }).eligible,
    [],
  );
});

test("space guard refuses cross-space claim", () => {
  assert.throws(
    () =>
      dispatchUpdateChannel({
        space_id: "global_legacy",
        method: "normalize",
        params: { value: str("stable"), update_channel_space_id: "other" },
      }),
    (error: unknown) =>
      error instanceof UpdateChannelCoreError &&
      error.reason === "space_mismatch",
  );
});
