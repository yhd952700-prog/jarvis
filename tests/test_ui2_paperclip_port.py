"""Paperclip 前端移植守卫（MIT，见 NOTICE.md）。

移植面：frontend/src/workbench/org-layout.ts（layoutOrganization/
routeReportingEdges 源 ui/src/pages/org-chart/layout.ts；层级判定
buildOrgTree/chainOfCommand/isOrgRoot 源 server/src/services/
agents.ts orgForCompany/getChainOfCommand 语义，环成员提升为根不
消失）与 ui2-clean/index.html 内 JarvisFormat（formatCents/
formatTokens，源 ui/src/lib/utils.ts），上游 commit 76e93e6。
mcporg B 起组织布局唯一权威在 typed TS 源，宿主手转 JS 旧面已删；
本测试防回潮并以 node 实跑移植算法（无重叠/边数/环安全/判定/
格式化值）。
"""
from __future__ import annotations

import pathlib
import re
import shutil
import subprocess
import tempfile

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
NOTICE = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
LAYOUT_TS = ROOT / "frontend" / "src" / "workbench" / "org-layout.ts"


def _author_html() -> str:
    return (HTML.split("/*__JARVIS_ISLANDS_START__*/")[0]
            + HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1])


def test_attribution_and_old_code_deleted():
    assert "Paperclip" in NOTICE and "Copyright (c) 2025 Paperclip AI" in NOTICE
    assert "frontend/src/workbench/org-layout.ts" in NOTICE
    src = LAYOUT_TS.read_text(encoding="utf-8")
    assert "76e93e69032b5e95ea6023fbfba7c8f02b5ffb77" in src
    assert "76e93e69032b5e95ea6023fbfba7c8f02b5ffb77" in HTML  # JarvisFormat
    assert "JarvisFormat" in HTML
    # 宿主手转 JS 旧面已删：组织算法只在 org-layout.ts 一处权威
    author = _author_html()
    for term in ("PaperclipOrgLayout", "function layoutOrganization",
                 "function routeReportingEdges", "function buildOrgTree"):
        assert term not in author, term
    # 旧实现已删：递归 flex 树类与手搓金额 toFixed 不得回潮
    assert 'class="kids' not in HTML and ".kids{" not in HTML and ".kid{" not in HTML
    assert 'return "$"+Number(c).toFixed(4)' not in HTML
    assert 'function fmt(n){return "$"' not in HTML


def _extract_format_block() -> str:
    start = HTML.index("window.JarvisFormat=")
    end = HTML.index("function renderOrg()")
    return HTML[start:end]


@pytest.mark.skipif(shutil.which("node") is None, reason="node unavailable")
def test_ported_algorithms_run():
    harness = r"""
import assert from "assert";
import {
  buildOrgTree, chainOfCommand, layoutOrganization, routeReportingEdges,
  isOrgRoot, ORG_GEOMETRY,
} from "__LAYOUT_URL__";
const emp = (id,parentAgentId,role="成员")=>({id,name:id,role,status:"idle",parentAgentId});
const staff = [emp("ceo","jarvis","空间负责人"),emp("cto","ceo"),emp("cmo","ceo"),emp("staff","ceo"),
  ...Array.from({length:12},(_,i)=>emp("eng-"+i,"cto")),
  ...Array.from({length:4},(_,i)=>emp("mkt-"+i,"cmo"))];
for (const vp of [{width:1500,height:720},{width:390,height:720}]) {
  const tree = buildOrgTree(staff,"jarvis");
  const layout = layoutOrganization(tree,vp,ORG_GEOMETRY);
  const flat=[];(function walk(ns){for(const n of ns){flat.push(n);walk(n.children)}})(layout.roots);
  assert.strictEqual(flat.length,20);
  for(let i=0;i<flat.length;i++)for(let j=i+1;j<flat.length;j++){
    const a=flat[i],b=flat[j];
    assert.ok(a.x+a.width<=b.x||b.x+b.width<=a.x||a.y+a.height<=b.y||b.y+b.height<=a.y,
      `overlap ${a.id}/${b.id}`);}
  const routes = routeReportingEdges(layout.roots,ORG_GEOMETRY.gap);
  assert.strictEqual(routes.length,19);
  for(const r of routes) assert.ok(/^M [\d.]+ [\d.]+( L [\d.]+ [\d.]+){4}$/.test(r.path),r.path);
}
// 环与孤儿：每人恰出现一次，不无限递归（旧实现缺陷）
const cyclic=[emp("a","b"),emp("b","a"),emp("c","missing"),emp("d","d")];
const ctree=buildOrgTree(cyclic,"jarvis");
const ids=[];(function walk(ns){for(const n of ns){ids.push(n.id);walk(n.reports)}})(ctree);
assert.deepStrictEqual(ids.sort(),["a","b","c","d"]);
// 层级判定：上级链最近优先、环安全、JARVIS 处停
assert.deepStrictEqual(chainOfCommand(staff,"eng-0","jarvis").map(e=>e.id),["cto","ceo"]);
assert.deepStrictEqual(chainOfCommand(staff,"ceo","jarvis"),[]);
assert.deepStrictEqual(chainOfCommand(cyclic,"a","jarvis").map(e=>e.id),["b"]);
// 结构根判定（CEO 汇报链定版 e1136fddd：组织图根是 Hughes，旧
// showJarvisRoot 首席头判定退役）：汇报 JARVIS/无人/缺失/自指为根，
// 有上级成员非根
const byId=new Map(staff.map(e=>[e.id,e]));
assert.strictEqual(isOrgRoot(staff[0],byId,"jarvis"),true);
assert.strictEqual(isOrgRoot(staff[1],byId,"jarvis"),false);
assert.strictEqual(isOrgRoot(emp("o","missing"),byId,"jarvis"),true);
assert.strictEqual(isOrgRoot(emp("s","s"),byId,"jarvis"),true);
assert.strictEqual(isOrgRoot(emp("n",""),byId,"jarvis"),true);
console.log("paperclip-port-ok");
"""
    harness = harness.replace("__LAYOUT_URL__", LAYOUT_TS.as_uri())
    with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False) as fh:
        fh.write(harness)
        path = fh.name
    try:
        out = subprocess.run(["node", path], capture_output=True,
                             text=True, timeout=60)
    finally:
        pathlib.Path(path).unlink(missing_ok=True)
    assert out.returncode == 0, out.stderr
    assert "paperclip-port-ok" in out.stdout
    # JarvisFormat 挂在 window 上，harness 先备好 window 再执行提取块
    fmt_harness = "globalThis.window=globalThis;\n" + _extract_format_block() + r"""
const assert = require("assert");
// 格式化：含上游 project-budget-format.test.ts 的 $1,200.00/$500.00/$1.50
assert.strictEqual(window.JarvisFormat.formatCents(120000),"$1,200.00");
assert.strictEqual(window.JarvisFormat.formatCents(50000),"$500.00");
assert.strictEqual(window.JarvisFormat.formatCents(150),"$1.50");
assert.strictEqual(window.JarvisFormat.formatTokens(999),"999");
assert.strictEqual(window.JarvisFormat.formatTokens(1500),"1.5k");
assert.strictEqual(window.JarvisFormat.formatTokens(2500000),"2.5M");
console.log("paperclip-format-ok");
"""
    out = subprocess.run(["node", "-e", fmt_harness], capture_output=True,
                         text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert "paperclip-format-ok" in out.stdout


@pytest.mark.skipif(shutil.which("node") is None, reason="node unavailable")
def test_all_script_blocks_parse():
    """整页 script 块逐块语法检查（移植曾引入一处逗号笔误，靠此守卫防回潮）。"""
    blocks = re.findall(r"<script[^>]*>(.*?)</script>", HTML, re.S)
    assert len(blocks) >= 20
    for i, block in enumerate(blocks):
        with tempfile.NamedTemporaryFile("w", suffix=".js",
                                         delete=False) as fh:
            fh.write(block)
            path = fh.name
        try:
            out = subprocess.run(["node", "--check", path],
                                 capture_output=True, text=True, timeout=60)
        finally:
            pathlib.Path(path).unlink(missing_ok=True)
        assert out.returncode == 0, f"script block {i}: {out.stderr[:300]}"
