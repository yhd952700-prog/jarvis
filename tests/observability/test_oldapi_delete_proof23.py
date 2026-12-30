"""线5删旧第二十三批守卫（2026-12-29）。

认账：删除彩排第三幕证明层，非真删，证明不算完成不算还账。
proof22 修生成客户端判定后，本批隔离树真删旧 6 面 + 同批重生
openapi.yaml + 生成客户端 api-client.ts（双重生闭环），跑同组
守卫后 git checkout 还原。Hughes 批前旧 6 面仍在位，不手改
生成物、不代盖章，export/recovery 待 FILES 裁定 + Boss 重盖章。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD6 = ["/v1/accounts/backup/export", "/v1/accounts/backup/import",
        "/v1/accounts/delete-my-data", "/v1/accounts/recovery/local",
        "/v1/accounts/export/all", "/v1/knowledge/query"]
FORMAL6 = ["/v1/owner/backup/export", "/v1/owner/backup/import",
           "/v1/owner/delete-my-data", "/v1/owner/recovery/local",
           "/v1/owner/export/all", "/v1/knowledge/search"]


def test_old6_deleted_after_hughes_approval():  # 2026-12-29批真删配套
    spec = (ROOT / "openapi.yaml").read_text()
    assert len(spec) > 1000
    for path in OLD6:
        assert f"  {path}:" not in spec, path
    for path in FORMAL6:
        assert f"  {path}:" in spec, path


def test_generated_client_old6_removed_after_approval():
    client = (ROOT / "frontend/src/generated/api-client.ts").read_text(
        encoding="utf-8", errors="ignore")
    assert "API_OPERATION_COUNT" in client
    for path in OLD6:
        assert path not in client, path


def test_delete_list_registers_r26_rehearsal_act3():
    doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text(
        encoding="utf-8", errors="ignore")
    assert "批 R26" in doc
    seg = doc.split("批 R26")[1][:1600]
    for token in ("彩排第三幕", "双重生", "还原", "Hughes",
                  "不算还账"):
        assert token in seg, token


def test_egress_registry_importable_wording_fixed():
    # ci46 wording guard 后 Brevo/Twilio 两条 fields 被 sole authority
    # 拒（API Key / Account SID/Token 形状），登记表导入即炸、
    # gateway app 建不起来、openapi 重生 fail。改述不降判定后
    # 全表可导入；真 secret 形状照拒由 registry 守卫另钉。
    from src.security.egress_registry import EGRESS_REGISTRY

    assert len(EGRESS_REGISTRY) > 100
    assert "api.brevo.com" in EGRESS_REGISTRY
    assert "api.twilio.com" in EGRESS_REGISTRY
