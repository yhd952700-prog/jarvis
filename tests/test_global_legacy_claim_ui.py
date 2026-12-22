"""global_legacy 认领清单页：adapter 单接缝 + 设置入口文案。

后端契约（B-11）：GET /v1/memory/global-legacy 清单、
POST /v1/memory/global-legacy/claim {kind,id,space_id}；
登记满 30 天未认领默认不可见、数据保留绝不自动删除，
认领到 Space 后恢复可见。页面零后端路径，经 adapter 调用。
"""
from __future__ import annotations

import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
from _ui2_adapter import write_adapter as _write_adapter
from _ui2_adapter import adapter_text as _adapter_text

ADAPTER = _adapter_text()
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
# ci-i: settings rows render in settings-island.tsx, host actions in
# host-settings.js; hook surface = index + both shipped surfaces.
SURFACE = (INDEX
           + (ROOT / "ui2-clean/assets/host-settings.js")
           .read_text(encoding="utf-8")
           + (ROOT / "frontend/src/workbench/settings-island.tsx")
           .read_text(encoding="utf-8"))


def _page_code(index):
    start = index.index("/* adapter.js 内嵌")
    seg_start = index.rindex("<script>", 0, start)
    seg_end = index.index("</script>", start) + len("</script>")
    return index[:seg_start] + index[seg_end:]


def test_legacy_claim_ui_wired_single_seam():
    for hook in ("legacyClaimSnapshot", "legacyLoad", "legacyClaim",
                 "未归属记忆认领", "认领到此空间", "默认不可见",
                 "绝不自动删除", "恢复可见", "暂无待认领记忆",
                 "原型模式未连接后端，连接后在这里查看和认领未归属记忆",
                 "listGlobalLegacy", "claimGlobalLegacy"):
        assert hook in SURFACE, hook
    # 入口在设置通用组（数据与隐私前），不加主导航
    # 第四批片A：settings-island 折叠组渲染，认领组在数据与隐私前
    assert SURFACE.index("未归属记忆认领") < SURFACE.index("数据与隐私")
    # 单接缝：后端路径只在 adapter 段
    assert "/v1/memory/global-legacy" not in _page_code(INDEX)
    assert '"/v1/memory/global-legacy?limit="' in ADAPTER
    assert '"/v1/memory/global-legacy/claim"' in ADAPTER
    assert "listGlobalLegacy: listGlobalLegacy" in ADAPTER
    assert "claimGlobalLegacy: claimGlobalLegacy" in ADAPTER


def test_legacy_adapter_contract_via_mock_fetch(tmp_path):
    harness = tmp_path / "harness.mjs"
    harness.write_text(
        """
import fs from "node:fs";
const calls = [];
globalThis.window = globalThis;
globalThis.location = { search: "?live=1", origin: "http://127.0.0.1" };
globalThis.fetch = async (url, opts = {}) => {
  const u = String(url);
  const body = opts.body ? JSON.parse(opts.body) : null;
  calls.push([opts.method || "GET", u, body]);
  let payload = { ok: true };
  if (u.includes("local-session")) {
    payload = { access_token: "t" };
  } else if (u.includes("/v1/memory/global-legacy/claim")) {
    payload = { ok: true, claimed: { kind: body.kind, id: body.id,
                                      space_id: body.space_id } };
  } else if (u.includes("/v1/memory/global-legacy")) {
    payload = { items: [
      { kind: "entry", id: "e1", text: "旧记忆一", source: "chat",
        created_at: 1765000000, legacy_registered_at: 1765000000,
        claim_deadline: 1767592000, overdue: false },
      { kind: "lt_memory", id: "m1", title: "长期标题", content: "正文",
        overdue: true } ],
      count: 2, total: 2, claim_window_days: 30,
      note: "登记满 30 天未认领默认不可见；数据保留，认领后恢复，绝不自动删除。" };
  }
  return { ok: true, status: 200,
           text: async () => JSON.stringify(payload) };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
const list = await A.listGlobalLegacy(200);
const claimed = await A.claimGlobalLegacy("entry", "e1", "space-a");
let badKind = "";
try { await A.claimGlobalLegacy("nope", "e1", "space-a"); }
catch (e) { badKind = e.code; }
console.log(JSON.stringify({ calls, list, claimed, badKind }));
""",
        encoding="utf-8",
    )
    out = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout.strip().splitlines()[-1])
    assert data["list"]["total"] == 2
    assert data["list"]["claimWindowDays"] == 30
    assert data["list"]["items"][0]["kind"] == "entry"
    assert data["list"]["items"][0]["body"] == "旧记忆一"
    assert data["list"]["items"][0]["overdue"] is False
    assert data["list"]["items"][1]["title"] == "长期标题"
    assert data["list"]["items"][1]["overdue"] is True
    assert data["claimed"]["ok"] is True
    post = [c for c in data["calls"] if c[0] == "POST" and "global-legacy" in c[1]]
    assert post == [["POST", "/v1/memory/global-legacy/claim",
                     {"kind": "entry", "id": "e1", "space_id": "space-a"}]]
    assert data["badKind"] == "validation_error"
