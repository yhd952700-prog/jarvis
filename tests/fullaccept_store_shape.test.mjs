// fullaccept 分片1：损坏 localStorage 形状守卫行为测试（真执行 e4/e5/e6 store）
import test from "node:test";
import assert from "node:assert";
const mem = new Map();
globalThis.localStorage = {
  getItem: (k) => (mem.has(k) ? mem.get(k) : null),
  setItem: (k, v) => mem.set(k, String(v)),
  removeItem: (k) => mem.delete(k),
};
const { e4store } = await import("../console-src/src/lib/e4store.ts");
const { e5store } = await import("../console-src/src/lib/e5store.ts");
const { e6store } = await import("../console-src/src/lib/e6store.ts");

test("wrong-shape JSON falls back instead of crashing callers", () => {
  mem.set("jarvis.e4.v1:bot.templates", "{}");           // object where array expected
  assert.deepEqual(e4store.botTemplates(), []);
  mem.set("jarvis.e4.v1:ui.nightSchedule", '"yes"');     // string where object expected
  assert.equal(e4store.nightSchedule.enabled, false);
  mem.set("jarvis.e4.v1:ui.fontSize", "123");            // number where string expected
  assert.equal(e4store.fontSize, "标准");
  mem.set("jarvis.e4.v1:ui.sidebarCollapsed", '"true"'); // string where boolean expected
  assert.equal(e4store.sidebarCollapsed, false);
  mem.set("jarvis.e5.v1:ui.railWidth", '"wide"');
  assert.equal(e5store.railWidth, 320);
  mem.set("jarvis.e6.v1:ui.shortcutsEnabled", "[]");
  assert.equal(e6store.shortcutsEnabled, true);
  mem.set("jarvis.e4.v1:bot.templates", "{{{not json");
  assert.deepEqual(e4store.botTemplates(), []);
});
test("well-shaped values still round-trip", () => {
  e4store.setFontSize("大");
  assert.equal(e4store.fontSize, "大");
  e4store.setNightSchedule({ enabled: true, start: "23:00", end: "06:00" });
  assert.equal(e4store.nightSchedule.start, "23:00");
});
