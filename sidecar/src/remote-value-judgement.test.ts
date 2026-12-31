import assert from "node:assert/strict";
import test from "node:test";
import { RemoteValueCoreError, dispatchRemoteValue }
  from "./remote-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchRemoteValue(
    { space_id: "global_legacy", method, params });
}
const i = (value: string) =>
  ({ kind: "int", int: value, float: value, text: null });
const f = (value: string) =>
  ({ kind: "float", int: null, float: value, text: null });
const s = (value: string) =>
  ({ kind: "str", int: null, float: null,
     text: [...value].map((c) => c.codePointAt(0)) });
const bad = { kind: "invalid", int: null, float: null,
  text: null };
const bool = { kind: "bool", int: null, float: null,
  text: null };

test("remote numeric verdicts", () => {
  const port = (value: unknown) =>
    call("listen_port", { value });
  assert.deepEqual(port(i("8080")),
    { ok: true, value: "8080" });
  assert.deepEqual(port(s("65535")),
    { ok: true, value: "65535" });
  assert.deepEqual(port(s("080")),
    { ok: true, value: "80" });
  for (const b of [i("0"), i("65536"), f("80.0"), bool,
      bad, s("+8080"), s("8_080"), s("99999"), s("")]) {
    assert.deepEqual(port(b), { ok: false, value: null });
  }
  const timeout = (value: unknown) =>
    call("probe_timeout", { value });
  assert.deepEqual(timeout(f("0.05")),
    { ok: true, value: "0.1" });
  assert.deepEqual(timeout(i("100")),
    { ok: true, value: "30" });
  for (const b of [f("0"), f("-1"), f("nan"), f("inf"),
      bool, bad, s("5")]) {
    assert.deepEqual(timeout(b),
      { ok: false, value: null });
  }
});

test("remote space guard and unknown method", () => {
  assert.throws(
    () => dispatchRemoteValue(
      { space_id: "", method: "listen_port", params: {} }),
    RemoteValueCoreError);
  assert.throws(
    () => call("listen_port",
      { value: i("80"), space_id: "other" }),
    RemoteValueCoreError);
  assert.throws(() => call("nope"), RemoteValueCoreError);
});
