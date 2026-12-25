"""保险库「申请使用」入口守卫（2026-12-25）。

根因：W1 单入口整合删了设置 ActionPanel 的 requestVaultEntryUse
动作行，Adapter 方法 + JC_OWNER_ACTIONS 分发 + openapi 端点悬空；
内页条目行虽有「让员工使用」，却走另一条重复 Adapter
requestVaultUse 直达同一端点。本轮收敛为唯一真入口：设置只留
「打开保险库」，内页条目行「申请使用」→ vault-use 真表单
（员工选择 + 用途）→ jcOwnerActionDispatch("requestVaultEntryUse")
→ Adapter → POST /v1/vault/entries/{id}/use-requests 建保留边界
审批；重复 Adapter 删除，不留双通道。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORG = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text(
    encoding="utf-8")
MODAL = (ROOT / "frontend/src/workbench/modal-island.tsx").read_text(
    encoding="utf-8")
SETTINGS = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
    encoding="utf-8")
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
AUTHOR = HOST.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
    HOST.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
PALETTE = (ROOT / "ui2-clean/assets/global-search.js").read_text(
    encoding="utf-8")
EN = json.loads((ROOT / "frontend/src/workbench/locales/en.json").read_text(
    encoding="utf-8"))


def test_single_entry_settings_only_opens_vault():
    # 设置保险库组只留打开保险库，不回潮申请表单/动作行。
    assert 'bridge.onGo("vault")}>打开保险库</button>' in SETTINGS
    assert "requestVaultEntryUse" not in SETTINGS
    assert "申请使用保险库条目" not in SETTINGS


def test_entry_row_has_request_use_key():
    # 内页条目行唯一申请键，走既有 onAct("use") 分发到宿主 useReq。
    assert ORG.count('bridge.onAct("use", e.id)}>申请使用</button>') == 1
    assert "让员工使用</button>" not in ORG
    assert 'else if(act==="use")useReq(id);' in AUTHOR


def test_modal_is_real_form_with_approval_semantics():
    # 真表单：条目标签 + 员工选择 + 用途 + 提交审批；无员工禁用提交。
    assert '{ kind: "vault-use"; label: string;' in MODAL
    assert "<h3>申请使用保险库条目</h3>" in MODAL
    assert "条目：{snap.label}" in MODAL
    assert 'id="jcVaultAgent"' in MODAL and 'id="jcVaultPurpose"' in MODAL
    assert "disabled={busy || !snap.employees.length}" in MODAL
    assert "提交审批" in MODAL
    assert "保留边界审批" in MODAL and "明文不经浏览器" in MODAL


def test_dispatch_chain_to_adapter_and_endpoint():
    # 宿主 useReq 经既有分发 jcOwnerActionDispatch 调
    # requestVaultEntryUse，payload 形状与后端 VaultUseRequest 对齐
    # （agent_id 必填、purpose 可选截 500）。
    assert 'jcOwnerActionDispatch("requestVaultEntryUse"' in AUTHOR
    assert "{entryId:id,body:{agent_id:agent," in AUTHOR
    assert 'purpose:String(purpose||"").slice(0,500)' in AUTHOR
    # 分发映射与 Adapter 方法都在，且只剩这一条通道。
    assert "requestVaultEntryUse:p=>JarvisAdapter.requestVaultEntryUse(p)" \
        in AUTHOR
    assert 'requestVaultEntryUse: function (p)' in AUTHOR
    assert '"/v1/vault/entries/" + enc(needId(p.entryId, "保险库条目 ID"))' \
        ' + "/use-requests"' in AUTHOR
    # 重复 Adapter 已删：同端点不留第二通道。
    assert "function requestVaultUse" not in AUTHOR
    assert "JarvisAdapter.requestVaultUse" not in AUTHOR
    # 离线诚实、成功去审批中心，语义不假装已批。
    assert "未连接后端：未生成真实审批" in AUTHOR
    assert "已提交审批，去审批中心批准后员工可一次性使用" in AUTHOR
    assert "先创建一位员工，再申请使用这条凭据。" in AUTHOR


def test_openapi_and_palette_and_i18n():
    openapi = (ROOT / "openapi.yaml").read_text(encoding="utf-8")
    assert "/v1/vault/entries/{entry_id}/use-requests:" in openapi
    assert '["保险库","vault","查看 / 申请使用 / 锁定 / 新增 / 掩码导出"]' \
        in PALETTE
    for zh in ("申请使用", "申请使用保险库条目",
               "申请让员工使用这条凭据，批准后一次性放行", "条目：",
               "查看 / 申请使用 / 锁定 / 新增 / 掩码导出"):
        assert zh in EN and EN[zh], zh
    assert "让员工使用" not in EN
