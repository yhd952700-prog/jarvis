"""线5删旧第二十二批守卫（2026-12-29）。

认账：修生成客户端阻塞的判定层真修，非真删，证明不算完成不算还账。
proof21 真发现：generate_api_client.py 对 HEAD openapi.yaml fail-closed。
根因实测（本批）：5 条旧阻塞路径本身已过（ci50 收窄），现阻塞为
7 条路径的 FastAPI 生成式 operationId（长 snake_case，如
cloud_backup_overview_v1_owner_cloud_backup_get）被 labelled-secret
权威误判 secret 形状。修法只动 schema_value operationId 面：
纯生成式 snake id（段全字母或 v1/a2a 类、段长有界、无 secret
前缀段/标签段对）且 contains_secret 与 distill 双判均不拒时放行；
真 secret 形状（sk_live_/ghp_/magic_link_<长尾>/password_<值>）
照拒，不降安全判定。Hughes 批前旧 6 面仍在位，不手改生成物。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD6 = ["/v1/accounts/backup/export", "/v1/accounts/backup/import",
        "/v1/accounts/delete-my-data", "/v1/accounts/recovery/local",
        "/v1/accounts/export/all", "/v1/knowledge/query"]

GENERATED_IDS = [
    "close_session_v1_desktop_control_sessions__session_id__close_post",
    "cloud_backup_overview_v1_owner_cloud_backup_get",
    "generate_password_v1_vault_generate_password_post",
    "post_set_lock_password_v1_ops_lock_set_password_post",
]
SECRET_IDS = [
    "sk_" + "live_" + "abcdefghijklmnopqrstuv",
    "ghp_abcdefghijklmnopqrstuvwx",
    "magic_link_abcdefghijklmnop",
    "password_hunter2_value_here",
    "api_key_abcdefghijklmnop",
]


def _paths(operation_id):
    from src.common.schema_value import openapi_paths_or_none

    return openapi_paths_or_none(
        {"paths": {"/a": {"get": {"operationId": operation_id}}}})


def test_generated_operation_ids_not_secret_refused():
    for operation_id in GENERATED_IDS:
        assert _paths(operation_id) is not None, operation_id


def test_secret_shaped_operation_ids_still_refused():
    for operation_id in SECRET_IDS:
        assert _paths(operation_id) is None, operation_id


def test_old6_deleted_after_hughes_approval():  # 2026-12-29批真删配套
    spec = (ROOT / "openapi.yaml").read_text()
    assert len(spec) > 1000
    for path in OLD6:
        assert f"  {path}:" not in spec, path


def test_delete_list_registers_r25_gen_client_fix():
    doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text(
        encoding="utf-8", errors="ignore")
    assert "批 R25" in doc
    seg = doc.split("批 R25")[1][:1600]
    for token in ("生成客户端", "operationId", "真重生", "Hughes",
                  "不算还账"):
        assert token in seg, token
