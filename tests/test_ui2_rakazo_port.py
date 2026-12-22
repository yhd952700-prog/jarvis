"""Rakazo 前端移植守卫（2026-12-19，governance/fe-rakazo-20261219）。

来源 Rakazo commit 1cf4ae3349e602973d8212eb30edb941a26698b3，Apache-2.0：
textDirection（chat-ui/text-direction.ts）、copyText（ui-web/copy-text.ts
writeClipboard/copyBySelection）、tableCsv（chat-ui/table-utils.ts
tableToCsv/neutralizeFormula）移植进 foundation.inline.js 的
JarvisClean.*，替换气泡无 dir、两处裸 navigator.clipboard、用量 CSV
手拼 join。node 实跑 foundation 验逻辑（上游 text-direction.test /
table-utils.test / copy-text.test 的关键用例），静态断言旧实现已删、
归属在位、调用点接通。
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FOUNDATION = ROOT / "ui2-clean" / "foundation.inline.js"
INDEX = ROOT / "ui2-clean" / "index.html"
NOTICE = ROOT / "NOTICE.md"
COMMIT = "1cf4ae3349e602973d8212eb30edb941a26698b3"

HARNESS = r"""
globalThis.window = globalThis;
const store = new Map();
globalThis.localStorage = {
  getItem: (k) => (store.has(k) ? store.get(k) : null),
  setItem: (k, v) => store.set(k, String(v)),
};
globalThis.document = {
  body: null,
  readyState: "complete",
  activeElement: null,
  addEventListener() {},
  querySelectorAll: () => [],
  querySelector: () => null,
  getElementById: () => null,
  createElement: () => { throw new Error("no dom in harness"); },
};
globalThis.addEventListener = () => {};
require(process.argv[2]);
const JC = globalThis.JarvisClean;
const out = {};
const td = JC.textDirection;
// 上游 text-direction.test.ts majorityDirection 用例逐字
out.majority = [
  td.majority("OTG لينك الليكدإن اللي بعته باسم مش RiwaQ والفورم طالب تحديداً"),
  td.majority("مرحبا API"),
  td.majority("שלום עולם hi"),
  td.majority("English intro."),
  td.majority("Hello مرحبا"),
  td.majority("123 !"),
  td.majority(""),
  td.majority("Total: ١٢٣٤٥٦"),
  td.majority("你好，世界"),
];
out.isRtl = [td.isRtl("مرحبا"), td.isRtl("hi مرحبا"), td.isRtl("123")];
out.containsRtl = [td.containsRtl("hi مرحبا"), td.containsRtl("hello")];
out.tableDir = [
  td.table(["الاسم", "العمر"], [["a", "1"]]),
  td.table(["123", "!"], [["مرحبا", "1"]]),
  td.table(["Name"], [["x"]]),
  td.table([], []),
];
// table-utils tableToCsv：公式中和 + 引号 + 数字/布尔/空列适配
out.csv = JC.tableCsv(
  ["section", "name", "calls", "cost", "cost_complete"],
  [
    ["model", "=SUM(A1:A9)", 3, 1.5, true],
    ["bot", 'a,"b"\nc', 0, "", undefined],
    ["task", "-12.5", 1, -3, false],
    ["task", "-", 1, "", false],
    ["task", " @cmd", 1, "", false],
  ],
);
(async () => {
  // copyText：Clipboard API 成功
  Object.defineProperty(globalThis, "navigator", {
    value: { clipboard: { writeText: async () => {} } }, configurable: true,
  });
  out.copyApi = await JC.copyText("x");
  // Clipboard API 拒绝 + isCurrent=false：不得回退选区覆盖新复制
  Object.defineProperty(globalThis, "navigator", {
    value: { clipboard: { writeText: async () => { throw new Error("denied"); } } },
    configurable: true,
  });
  out.copySuperseded = await JC.copyText("old", () => false);
  // 无 Clipboard API：走选区回退（harness 无 DOM 建元素 -> 抛错即证明走了回退路）
  Object.defineProperty(globalThis, "navigator", {
    value: {}, configurable: true,
  });
  try { out.copyFallback = await JC.copyText("y"); }
  catch (e) { out.copyFallback = "selection-path:" + e.message; }
  console.log(JSON.stringify(out));
})();
"""


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    harness = tmp_path_factory.mktemp("rakazo") / "harness.js"
    harness.write_text(HARNESS, encoding="utf-8")
    proc = subprocess.run(
        [node, str(harness), str(FOUNDATION)],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_text_direction_upstream_cases(result):
    assert result["majority"] == [
        "rtl", "rtl", "rtl", "auto", "auto", "auto", "auto", "auto", "auto",
    ]
    assert result["isRtl"] == [True, False, False]
    assert result["containsRtl"] == [True, False]
    assert result["tableDir"] == ["rtl", "rtl", "ltr", "ltr"]


def test_table_csv_formula_neutralized_and_quoted(result):
    lines = result["csv"].split("\n")
    assert lines[0] == "section,name,calls,cost,cost_complete"
    assert lines[1] == "model,'=SUM(A1:A9),3,1.5,true"
    assert 'bot,"a,""b""' in result["csv"]
    assert "task,-12.5,1,-3,false" in lines  # 纯数字不加引号前缀
    assert "task,-,1,,false" in lines
    assert "task,' @cmd,1,,false" in lines


def test_copy_text_paths(result):
    assert result["copyApi"] is True
    assert result["copySuperseded"] is False
    assert result["copyFallback"].startswith("selection-path:")


def test_old_handrolled_deleted_and_callsites_wired():
    index = INDEX.read_text(encoding="utf-8")
    foundation = FOUNDATION.read_text(encoding="utf-8")
    assert foundation in index  # 内联逐字一致（build-candidate 同口径）
    # 旧实现已删：foundation 之外无裸 navigator.clipboard、无手拼 CSV
    body = index.split("var JC = {", 1)[1]
    assert "navigator.clipboard" not in body
    # 手拼 CSV 已删（lines.join 现为打印对比正文拼接，非 CSV 面）
    assert "x.cost_complete].join" not in index
    assert "cost_complete].join" not in index
    # 调用点接通
    # 气泡 dir 已 island 化（host 算 dir 传快照，island 渲染 dir={m.dir}）
    assert 'dir:JarvisClean.textDirection.majority(m&&m.text||"")' in index
    islands = (ROOT / "frontend/src/workbench/islands.tsx").read_text(
        encoding="utf-8")
    assert 'className="bub md" dir={m.dir}' in islands
    assert index.count("JarvisClean.copyText(") >= 2
    assert index.count("JarvisClean.tableCsv(") >= 1


def test_attribution_in_place():
    foundation = FOUNDATION.read_text(encoding="utf-8")
    notice = NOTICE.read_text(encoding="utf-8")
    for text in (foundation, notice):
        assert COMMIT in text
        assert "Apache" in text
    for src in ("text-direction.ts", "copy-text.ts", "table-utils.ts"):
        assert src in foundation and src in notice
