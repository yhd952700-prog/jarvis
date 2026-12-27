"""R1 端点流式响应修复轮（2026-11-27）回归测试。

3c897be8 把收集段流式化（26.40MB→2.54MB），但导出端点仍返回整包
base64 字符串，`_seal_streaming` 须把回串（约 17MB @13MB 载荷）拼成
一个 str——这是剩余峰值的下限（单次导出峰值 33.55MB）。本轮把端点
改为流式回传：`seal_bundle_to_file` 封包写文件 +
`_write_streamed_response` 把整包响应 JSON 流式写进临时文件，
端点以 FileResponse 分块返回。

本文件钉住四点：
1. `seal_bundle_to_file` 封出的包能用旧 `decrypt_bundle` 打开、与
   `_seal_streaming` 解密后一致（多尺寸）；
2. 流式响应（`export_bundle(stream_response_to=...)`）写出的 JSON 文档
   与 dict 返回逐项一致（bundle 解密后一致、manifest/notice/scope/
   members 一致），且是合法 JSON、`bundle.format` 与现版相同；
3. 端点 `backup_export` 经 HTTP 返回 200、响应体即现版形状的 JSON
   （`r.json()["bundle"]["format"]` 与现版相同，b_backup 客户端无需
   改动），临时响应文件在响应后删除；
4. 20k 轮夹具上，流式导出的单次峰值远低于 dict 返回的整包峰值。

seed 帮手复用上一轮测试文件（`test_account_backup_exportfix_r1`）的
`_seed_full` / `PASSPHRASE`；`_env` fixture 在此重定义（与上一轮同款，
另补 `get_app()` 所需的 data/audit 路径）。
"""

from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import tracemalloc
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_account_backup_exportfix_r1 import PASSPHRASE, _seed_full
from tests.auth_fixture import login_response

PASSWORD = "initpass123"


@pytest.fixture
def _env(monkeypatch, tmp_path):
    """每个"实例"一套独立路径；切换目录即切换实例（沿用 workbench_kb 的搭法）。"""
    import src.ai.conversation_store as conversation_module
    import src.kernels.identity as identity_module

    def apply(prefix: str) -> dict:
        base = tmp_path / prefix
        base.mkdir(parents=True, exist_ok=True)
        values = {
            "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
            "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
            "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": f"{prefix}-integrity-key",
            "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
            "JARVIS_ACCOUNT_SETTINGS_FILE": str(base / "account_settings.json"),
            "JARVIS_ACCOUNT_BACKUP_DB": str(base / "account_backup.sqlite3"),
            "JARVIS_ACCOUNT_MEMORY_DB": str(base / "account_memory.sqlite3"),
            "JARVIS_ACCOUNT_USAGE_DB": str(base / "account_usage.sqlite3"),
            "CONVERSATION_DB_PATH": str(base / "conversation_store.db"),
            "JARVIS_WORKSPACE_ROOT": str(base / "workspace"),
            "JARVIS_MODEL_CONFIG_DB": str(base / "model_config.sqlite3"),
            "JARVIS_MODEL_CONFIG_KEY_FILE": str(base / "model_config_key.bin"),
            "MEMORY_DB_PATH": str(base / "kernel_memory.db"),
            "PERSONAL_CONTEXT_DB_PATH": str(base / "personal_context.db"),
            "JARVIS_KNOWLEDGE_DB": str(base / "knowledge_vectors.sqlite3"),
            "JARVIS_WORKBENCH_DB": str(base / "workbench.sqlite3"),
            "JARVIS_KNOWLEDGE_ENTERPRISE_DB": str(
                base / "knowledge_enterprise.sqlite3"
            ),
            "JARVIS_KNOWLEDGE_MEMORY_DB": str(base / "knowledge_memory.sqlite3"),
            "JARVIS_KNOWLEDGE_FILES_DIR": str(base / "knowledge_files"),
            "JARVIS_DATA_DIR": str(base / "data"),
            "AUDIT_DB_PATH": str(base / "audit_store.db"),
            "AUDIT_DB_BACKUP_PATH": str(base / "audit_store.db.backup"),
            "JARVIS_ALERTS_STORE_PATH": str(base / "alerts.json"),
            "JARVIS_JWT_REVOCATION_DB": str(base / "jwt_revocation.db"),
            "JARVIS_ALLOW_REMOTE_BACKUP_EXPORT": "0",
        }
        for key, value in values.items():
            monkeypatch.setenv(key, value)
        monkeypatch.setattr(identity_module, "_global_manager", None)
        monkeypatch.setattr(
            conversation_module,
            "_conversation_store",
            conversation_module.ConversationStore(values["CONVERSATION_DB_PATH"]),
        )
        return values

    return apply


def test_seal_bundle_to_file_roundtrip(tmp_path):
    """`seal_bundle_to_file` 封出的包能用旧 `decrypt_bundle` 打开（多尺寸）。

    注：`decrypt_bundle` 解密后会 `json.loads`，故载荷须为合法 JSON。
    """
    from src.kernels.identity import _backup

    for size in (0, 1, 3, 100, 100_003):
        doc = {"pad": "x" * max(size - 20, 0), "n": size}
        payload = json.dumps(doc, ensure_ascii=False).encode("utf-8")
        payload_path = tmp_path / f"payload-{size}.json"
        payload_path.write_bytes(payload)
        sealed_path = tmp_path / f"sealed-{size}.json"
        info = _backup.seal_bundle_to_file(
            str(payload_path), "seal-file-pass", str(sealed_path)
        )
        assert info["bundle_id"]
        assert info["issued_at"]
        sealed = json.loads(sealed_path.read_text(encoding="utf-8"))
        assert sealed["format"] == "jarvis.account.bundle.v1"
        opened = _backup.decrypt_bundle(sealed, "seal-file-pass")
        assert opened == doc, f"size={size} 往返不一致"


def test_seal_bundle_to_file_matches_seal_streaming(tmp_path):
    """`seal_bundle_to_file` 与 `_seal_streaming` 解密后一致（多尺寸）。

    两者同一 KDF/Cipher-GCM/base64 写法；bundle_id/issued_at 为每次随机，
    故只比解密后的载荷与 kdf/cipher/nonce 的结构。
    """
    from src.kernels.identity import _backup

    for size in (0, 1, 3, 100, 100_003):
        doc = {"pad": "x" * max(size - 20, 0), "n": size}
        payload = json.dumps(doc, ensure_ascii=False).encode("utf-8")
        payload_path = tmp_path / f"payload-{size}.json"
        payload_path.write_bytes(payload)
        sealed_path = tmp_path / f"sealed-{size}.json"
        _backup.seal_bundle_to_file(str(payload_path), "match-pass", str(sealed_path))
        sealed_file = json.loads(sealed_path.read_text(encoding="utf-8"))
        sealed_mem = _backup._seal_streaming(str(payload_path), "match-pass")
        assert sealed_file["format"] == sealed_mem["format"]
        assert sealed_file["kdf"]["algo"] == sealed_mem["kdf"]["algo"]
        assert sealed_file["cipher"] == sealed_mem["cipher"]
        assert _backup.decrypt_bundle(sealed_file, "match-pass") == doc
        assert _backup.decrypt_bundle(sealed_mem, "match-pass") == doc


def test_streamed_response_matches_dict_response(_env, tmp_path):
    """流式响应写出的 JSON 文档与 dict 返回逐项一致（self 与 all）。"""
    from src.gateway import account_backup as ab
    from src.kernels.identity import _backup

    manager = _seed_full(_env)

    for actor, scope, is_root in (("member1", "self", False), ("root1", "all", True)):
        subtree = (
            ("member1",) if scope == "self" else manager.subtree_principals("root1")
        )
        exported = ab.export_bundle(
            actor=actor,
            scope=scope,
            passphrase=PASSPHRASE,
            subtree=subtree,
            is_root=is_root,
            mode="full",
        )
        stream_path = tmp_path / f"streamed-{scope}.json"
        returned = ab.export_bundle(
            actor=actor,
            scope=scope,
            passphrase=PASSPHRASE,
            subtree=subtree,
            is_root=is_root,
            mode="full",
            stream_response_to=str(stream_path),
        )
        assert returned == str(stream_path)
        streamed = json.loads(stream_path.read_text(encoding="utf-8"))
        # 顶层键一致。
        assert set(streamed) == set(exported)
        # bundle 段：格式一致、解密后一致（issued_at 为每次导出时刻，排除）。
        assert streamed["bundle"]["format"] == exported["bundle"]["format"]
        dec_streamed = _backup.decrypt_bundle(streamed["bundle"], PASSPHRASE)
        dec_exported = _backup.decrypt_bundle(exported["bundle"], PASSPHRASE)
        dec_streamed.pop("issued_at", None)
        dec_exported.pop("issued_at", None)
        assert dec_streamed == dec_exported, f"scope={scope} 解密后不一致"
        # 其余小字段一致（exported_at 为两次调用的时刻，可能差一秒，不比）。
        assert streamed["kind"] == exported["kind"] == "full"
        assert streamed["base_bundle_id"] == exported["base_bundle_id"] is None
        assert streamed["scope"] == exported["scope"] == scope
        assert streamed["members"] == exported["members"]
        assert streamed["manifest"] == exported["manifest"]
        assert streamed["token_policy"] == exported["token_policy"]
        assert streamed["member_keys_included"] == exported["member_keys_included"]
        assert streamed["key_material_included"] == exported["key_material_included"]
        assert streamed["notice"] == exported["notice"]


def test_backup_export_endpoint_returns_same_shape(_env):
    """端点经 HTTP 返回 200、响应体即现版形状的 JSON（b_backup 无需改动）。

    b_backup 的客户端契约是 `r.json().get("bundle", {}).get("format")`；
    此处验端点返回的 JSON 形状与 dict 返回一致，且临时响应文件在
    响应后由后台任务删除。
    """
    from src.gateway.auth import rotate_credential
    from src.gateway.main import get_app

    _seed_full(_env)
    assert rotate_credential("root1", PASSWORD) is True

    before = len(
        list(Path(tempfile.gettempdir()).glob("backup-export-response-*.json"))
    )
    with TestClient(get_app(), client=("127.0.0.1", 50000)) as client:
        login = login_response(principal="root1", secret=PASSWORD)
        assert login.status_code == 200, login.text
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        resp = client.post(
            "/v1/accounts/backup/export",
            json={"scope": "all", "passphrase": PASSPHRASE},
            headers=headers,
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["bundle"]["format"] == "jarvis.account.bundle.v1"
        assert set(body) == {
            "bundle",
            "scope",
            "kind",
            "base_bundle_id",
            "exported_at",
            "members",
            "manifest",
            "token_policy",
            "member_keys_included",
            "key_material_included",
            "notice",
        }
        assert body["kind"] == "full"  # 新实例首次导出
        assert body["base_bundle_id"] is None
        assert body["scope"] == "all"
        assert body["members"] == 3  # root1 + member1 + member2
        assert "模型主密钥不随包离机" in body["notice"]
    after = len(
        list(Path(tempfile.gettempdir()).glob("backup-export-response-*.json"))
    )
    assert after == before, "临时响应文件未清理"


def test_streamed_export_peak_far_below_dict(_env, tmp_path):
    """20k 轮夹具上，流式导出的单次峰值远低于 dict 返回的整包峰值。

    同口径比（都含加密）：dict 返回把整包 base64 回串（约 17MB @13MB
    载荷）拼成一个 str，峰值约 33MB；流式响应封包写文件、响应 JSON
    流式写文件，不物化回串。
    """
    from src.gateway import account_backup as ab

    _seed_full(_env)
    from src.ai.conversation_store import get_conversation_store

    store = get_conversation_store()
    with sqlite3.connect(store.db_path) as connection:
        connection.executemany(
            "INSERT INTO conversation_turns "
            "(seq, principal_id, turn, role, content, created_at) "
            "VALUES (?,?,?,?,?,?)",
            [
                (
                    100000 + i,
                    "jarvis-member1-bulk",
                    1,
                    "user" if i % 2 == 0 else "assistant",
                    "批量轮次内容 " + "填充文本" * 40 + f" #{i} 🧭",
                    "2026-11-07T10:00:00+00:00",
                )
                for i in range(20000)
            ],
        )
        connection.commit()

    # dict 返回（旧版端点行为）：整包 base64 回串物化。
    tracemalloc.start()
    try:
        exported = ab.export_bundle(
            actor="member1",
            scope="self",
            passphrase=PASSPHRASE,
            subtree=("member1",),
            is_root=False,
            mode="full",
        )
        _, dict_peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert exported["manifest"]["stores"]["conversation"]["turns"] == 20000

    # 流式响应：封包写文件 + 响应 JSON 流式写文件。
    stream_path = tmp_path / "streamed.json"
    tracemalloc.start()
    try:
        returned = ab.export_bundle(
            actor="member1",
            scope="self",
            passphrase=PASSPHRASE,
            subtree=("member1",),
            is_root=False,
            mode="full",
            stream_response_to=str(stream_path),
        )
        _, stream_peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert returned == str(stream_path)
    assert stream_path.stat().st_size > 10 * 1024 * 1024  # 响应文件确实是大包
    # 流式峰值须不到 dict 峰值的三分之一，且绝对值有界（< 10MB）。
    assert stream_peak * 3 < dict_peak, f"stream_peak={stream_peak} dict_peak={dict_peak}"
    assert stream_peak < 10 * 1024 * 1024, f"stream_peak={stream_peak}"
