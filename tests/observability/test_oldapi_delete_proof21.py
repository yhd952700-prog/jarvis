"""线5删旧第二十一批守卫（2026-12-29）。

认账：删除批彩排第二幕证明层，非真删，证明不算完成不算还账。
proof20 彩排唯一红为 openapi.yaml 未重生；本批隔离树真删旧 6 面
+ 同批重生 openapi.yaml（verify_openapi_contract.py --write）+
生成客户端（generate_api_client.py），跑同组守卫后 git checkout
还原。Hughes 批前旧 6 面仍在位，不手改生成物、不代盖章，
export/recovery 待 FILES 裁定 + Boss 重盖章。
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


def test_regen_entrypoints_exist():
    verify = (ROOT / "scripts/verify_openapi_contract.py").read_text(
        encoding="utf-8", errors="ignore")
    assert len(verify) > 1000 and "--write" in verify
    gen = (ROOT / "scripts/generate_api_client.py").read_text(
        encoding="utf-8", errors="ignore")
    assert "api-client.ts" in gen and "openapi.yaml" in gen


def test_delete_list_registers_r24_rehearsal_act2():
    doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text(
        encoding="utf-8", errors="ignore")
    assert "批 R24" in doc
    seg = doc.split("批 R24")[1][:1600]
    for token in ("彩排第二幕", "重生", "还原", "Hughes", "不算还账"):
        assert token in seg, token


# 生成客户端重生既有阻塞（2026-12-29 彩排第二幕真发现）：
# generate_ts_client 对 HEAD openapi.yaml 即 fail-closed——以下 5 条
# 与旧 6 面无关的路径被 schema_value 路径判定拒（secret 形状误拒）。
# 批删同批重生生成客户端前须先修判定或生成器；本钉只许降不许增。
GEN_CLIENT_BLOCKERS = {
    "/v1/cross-device/devices/{device_id}/employee-bindings/{agent_id}",
    "/v1/ops/token-efficiency/ranking",
    "/v1/ops/token-efficiency/weekly",
    "/v1/policy/host-command-confirmation",
    "/v1/voice/voiceprint/model/download",
}


def test_gen_client_blockers_pinned_only_decrease():
    import re

    from src.common.schema_value import _openapi_path_ok

    spec = (ROOT / "openapi.yaml").read_text()
    paths = re.findall(r"^  (/[^:\s]+):$", spec, flags=re.M)
    assert len(paths) > 900, len(paths)
    bad = {p for p in paths if not _openapi_path_ok(p)}
    assert bad <= GEN_CLIENT_BLOCKERS, bad - GEN_CLIENT_BLOCKERS
