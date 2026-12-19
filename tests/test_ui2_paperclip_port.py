"""Paperclip 前端移植守卫（MIT，见 NOTICE.md）。

移植面：ui2-clean/index.html 内 PaperclipOrgLayout
（layoutOrganization/routeReportingEdges，源 ui/src/pages/org-chart/layout.ts）
与 JarvisFormat（formatCents/formatTokens，源 ui/src/lib/utils.ts），
上游 commit 76e93e6。旧递归 flex 组织树与两处手搓金额格式化已删，
本测试防回潮并以 node 实跑移植算法（无重叠/边数/环安全/格式化值）。
"""
from __future__ import annotations

import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
NOTICE = (ROOT / "NOTICE.md").read_text(encoding="utf-8")


def test_attribution_and_old_code_deleted():
    assert "Paperclip" in NOTICE and "Copyright (c) 2025 Paperclip AI" in NOTICE
    assert "76e93e69032b5e95ea6023fbfba7c8f02b5ffb77" in HTML
    assert "PaperclipOrgLayout" in HTML and "JarvisFormat" in HTML
    # 旧实现已删：递归 flex 树类与手搓金额 toFixed 不得回潮
    assert 'class="kids' not in HTML and ".kids{" not in HTML and ".kid{" not in HTML
    assert 'return "$"+Number(c).toFixed(4)' not in HTML
    assert 'function fmt(n){return "$"' not in HTML


def _extract_block() -> str:
    start = HTML.index("const PaperclipOrgLayout=")
    end = HTML.index("function renderOrg()")
    return HTML[start:end]


@pytest.mark.skipif(shutil.which("node") is None, reason="node unavailable")
def test_ported_algorithms_run():
    harness = _extract_block() + r"""
globalThis.window = globalThis;
const assert = require("assert");
const geo = {leaderWidth:250,leaderHeight:88,managerWidth:250,managerHeight:88,
  memberWidth:250,memberHeight:88,gap:32,levelGap:44,padding:40,taskHeight:0,
  sparsePadding:48,fitZoomMax:1,sparseFitZoomMax:1};
const emp = (id,parentAgentId)=>({id,name:id,role:"成员",dept:"",parentAgentId});
const staff = [emp("ceo","jarvis"),emp("cto","ceo"),emp("cmo","ceo"),emp("staff","ceo"),
  ...Array.from({length:12},(_,i)=>emp("eng-"+i,"cto")),
  ...Array.from({length:4},(_,i)=>emp("mkt-"+i,"cmo"))];
for (const vp of [{width:1500,height:720},{width:390,height:720}]) {
  const tree = PaperclipOrgLayout.buildOrgTree(staff,"jarvis");
  const layout = PaperclipOrgLayout.layoutOrganization(tree,vp,geo);
  const flat=[];(function walk(ns){for(const n of ns){flat.push(n);walk(n.children)}})(layout.roots);
  assert.strictEqual(flat.length,20);
  for(let i=0;i<flat.length;i++)for(let j=i+1;j<flat.length;j++){
    const a=flat[i],b=flat[j];
    assert.ok(a.x+a.width<=b.x||b.x+b.width<=a.x||a.y+a.height<=b.y||b.y+b.height<=a.y,
      `overlap ${a.id}/${b.id}`);}
  const routes = PaperclipOrgLayout.routeReportingEdges(layout.roots,geo.gap);
  assert.strictEqual(routes.length,19);
  for(const r of routes) assert.ok(/^M [\d.]+ [\d.]+( L [\d.]+ [\d.]+){4}$/.test(r.path),r.path);
}
// 环与孤儿：每人恰出现一次，不无限递归（旧实现缺陷）
const cyclic=[emp("a","b"),emp("b","a"),emp("c","missing"),emp("d","d")];
const ctree=PaperclipOrgLayout.buildOrgTree(cyclic,"jarvis");
const ids=[];(function walk(ns){for(const n of ns){ids.push(n.id);walk(n.reports)}})(ctree);
assert.deepStrictEqual(ids.sort(),["a","b","c","d"]);
// 格式化：含上游 project-budget-format.test.ts 的 $1,200.00/$500.00/$1.50
assert.strictEqual(window.JarvisFormat.formatCents(120000),"$1,200.00");
assert.strictEqual(window.JarvisFormat.formatCents(50000),"$500.00");
assert.strictEqual(window.JarvisFormat.formatCents(150),"$1.50");
assert.strictEqual(window.JarvisFormat.formatTokens(999),"999");
assert.strictEqual(window.JarvisFormat.formatTokens(1500),"1.5k");
assert.strictEqual(window.JarvisFormat.formatTokens(2500000),"2.5M");
console.log("paperclip-port-ok");
"""
    # JarvisFormat 挂在 window 上，harness 先备好 window 再执行提取块
    harness = "globalThis.window=globalThis;\n" + harness
    out = subprocess.run(["node", "-e", harness], capture_output=True,
                         text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert "paperclip-port-ok" in out.stdout


@pytest.mark.skipif(shutil.which("node") is None, reason="node unavailable")
def test_all_script_blocks_parse():
    """整页 script 块逐块语法检查（移植曾引入一处逗号笔误，靠此守卫防回潮）。"""
    blocks = re.findall(r"<script[^>]*>(.*?)</script>", HTML, re.S)
    assert len(blocks) >= 20
    import tempfile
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
