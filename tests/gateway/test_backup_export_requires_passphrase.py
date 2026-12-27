"""Exact 11 / A-14 / R5-11 导出 422 回归测试（R6 修复）。

根因：前端 Backup.tsx 只发 {"scope": "all"}，不带 passphrase；
服务端 BackupExportRequest.passphrase 为必填，FastAPI 校验返回 422。
修复（R6）：前端在导出对话框采集备份口令（至少 8 位）并随请求发送。

本测试钉住服务端契约（前端修复的前提）：
1. 不带 passphrase 的导出请求必须返回 422（缺必填字段）——
   若将来有人把 passphrase 改为可空，本测试失败，提醒其会破坏
   加密设计与导入往返（导入侧同样必填口令解密）。
2. 带 passphrase 的同一请求必须返回 200 且为合法备份
   （bundle.format 为 jarvis.account.bundle.v1），即修复后前端
   发送的请求形是可用的。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_account_backup_endpoint_stream_r1 import _env  # noqa: F401  (fixture)
from test_account_backup_endpoint_stream_r1 import PASSWORD
from test_account_backup_exportfix_r1 import PASSPHRASE, _seed_full
from tests.auth_fixture import login_response


def test_export_without_passphrase_is_422(_env):
    from fastapi.testclient import TestClient

    from src.gateway.auth import rotate_credential
    from src.gateway.main import get_app

    _seed_full(_env)
    assert rotate_credential("root1", PASSWORD) is True
    with TestClient(get_app(), client=("127.0.0.1", 50000)) as client:
        login = login_response(principal="root1", secret=PASSWORD)
        assert login.status_code == 200, login.text
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        resp = client.post(
            "/v1/accounts/backup/export", json={"scope": "all"}, headers=headers
        )
        assert resp.status_code == 422, resp.text
        assert resp.json()["detail"][0]["loc"] == ["body", "passphrase"]
        resp2 = client.post(
            "/v1/accounts/backup/export",
            json={"scope": "all", "passphrase": PASSPHRASE},
            headers=headers,
        )
        assert resp2.status_code == 200, resp2.text
        body = resp2.json()
        assert body["bundle"]["format"] == "jarvis.account.bundle.v1"
        assert body["scope"] == "all"
