"""modelset 分片B 前端：连接模型页单通道 + 默认/备用 + 订阅诚实态。

审计结论钉死：
- 前端只消费 /api/v2/model-hub/*（旧 model_config 前端零消费）；
- 供应商/模型/全局默认+备用/订阅预设只经 loadModelHub(当前 Space)
  单通道读齐，旧 listProviders/listModelsAll/getGlobalDefault/
  discoverProviderModels 双消费包装与 putOwnershipB2/spaceQsB2
  重复实现整删；
- 全局备用 fallback_model_pk 真接（省略=保持、null=清除，与后端
  model_fields_set 语义一致），逐模型设默认/备用；
- 订阅入口 supported 状态进快照，未提供明示无可用应用 ID；
- API Key 表单带归属空间（与订阅/自定义订阅同形）。
Node harness mock fetch 实跑 adapter，不连真实后端。
"""
from __future__ import annotations

import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
from _ui2_adapter import write_adapter as _write_adapter

INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
CONNECT = (ROOT / "frontend/src/workbench/connect-island.tsx").read_text(
    encoding="utf-8")
SETTINGS = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
    encoding="utf-8")


def _author(index: str) -> str:
    i = index.index("/*__JARVIS_ISLANDS_START__*/")
    j = index.index("/*__JARVIS_ISLANDS_END__*/")
    return index[:i] + index[j:]


def test_single_channel_no_dual_consumption():
    author = _author(INDEX)
    # 旧双消费包装与重复 helper 整删（注释提及除外：查定义与导出键）
    for dead in ("function listProviders", "function listModelsAll",
                 "function getGlobalDefault",
                 "function discoverProviderModels",
                 "listProviders: listProviders",
                 "discoverProviderModels: discoverProviderModels",
                 "putOwnershipB2", "spaceQsB2"):
        assert dead not in author, dead
    # 单通道读齐 + live 层委托同一实现
    assert "JarvisAdapter.loadModelHub(curSpaceId())" in author
    assert author.count("loadModelHub(curSpaceId())") == 1
    assert "return mhSyncLive()" in author
    # 发现模型单包装带 Space
    assert "JarvisAdapter.discoverModels(id,spaceId)" in author
    # 前端不消费旧 model_config 中心
    assert "model-config" not in author
    assert "/api/v2/model-hub/global-default" in author


def test_default_fallback_and_subscription_honesty_wired():
    author = _author(INDEX) + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # ci-i host-modular
    for hook in ("__mhFallbackPk", "mhSetFallback", "fallback_model_pk",
                 "fallbackPk", "后端还没提供入口", "无可用应用 ID",  # connect-beauty 2026-12-24 人话改词，诚实语义不变
                 "modelDefaultDesc", "尚未设置全局默认"):
        assert hook in author or hook in CONNECT or hook in SETTINGS, hook
    for hook in ("设为默认", "设为备用", "清除备用", "全局备用",
                 "正在读取订阅入口", "归属空间"):
        assert hook in CONNECT, hook
    # ci-i: host produces modelDefaultDesc; settings island does
    # not consume it yet -- UI-owner gap listed in JOURNAL-ci-f.
    assert "modelDefaultDesc:" in author
    # Key 表单归属随创建请求发出（spaceId/companyId）
    assert "spaceId:form.spaceId" in author


def test_adapter_fallback_semantics_via_mock_fetch(tmp_path):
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
  } else if (u.includes("/global-default") && opts.method === "GET") {
    payload = { model_pk: "m1", fallback_model_pk: "m2",
      fallback_invalid: false, invalid: false };
  } else if (u.includes("/subscription-presets")) {
    payload = { custom_oauth_supported: true, presets: [
      { id: "chatgpt", display_name: "ChatGPT", supported: false }] };
  } else if (u.includes("/providers")) {
    payload = { providers: [] };
  } else if (u.includes("/models")) {
    payload = { models: [] };
  }
  return { ok: true, status: 200,
    text: async () => JSON.stringify(payload),
    headers: { get: () => "application/json" } };
};
eval(fs.readFileSync(process.argv[2], "utf8"));
const A = globalThis.JarvisAdapter;
const hub = await A.loadModelHub("space-a");
await A.setGlobalDefault("m3");            // 省略备用 = 保持
await A.setGlobalDefault("m3", "m4");      // 设备用
await A.setGlobalDefault("m3", null);      // 显式清除备用
console.log(JSON.stringify({ gd: hub.globalDefault, presets: hub.presets,
  calls: calls.filter(c => !c[1].includes("local-session")) }));
""", encoding="utf-8")
    r = subprocess.run(
        ["node", str(harness), str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["gd"]["modelPk"] == "m1"
    assert out["gd"]["fallbackPk"] == "m2"
    assert out["presets"][0]["supported"] is False
    puts = [b for m, u, b in out["calls"]
            if m == "PUT" and "/global-default" in u]
    assert puts == [{"model_pk": "m3"},
                    {"model_pk": "m3", "fallback_model_pk": "m4"},
                    {"model_pk": "m3", "fallback_model_pk": None}]
    gets = [u for m, u, b in out["calls"] if m == "GET"]
    assert any(u.endswith("/providers?space_id=space-a") for u in gets)
    assert any(u.endswith("/models?space_id=space-a") for u in gets)
