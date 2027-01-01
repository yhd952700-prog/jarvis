"""连接应用测试场 + Google Drive 只读闭环（假上游，不碰真网/真凭证）。"""
import json

import httpx

from src.integrations.connect_apps import ConnectAppsService
from src.integrations.connection_center import (
    ConnectionCenter, InMemoryCredentialVault)
from src.integrations.google_drive import DriveClient, drive_status
from src.integrations.test_field import list_runs, run_account_test_field
from src.team.store import SquadTaskStore


def _center(tmp_path):
    return ConnectionCenter(str(tmp_path / "cc.db"),
                            vault=InMemoryCredentialVault())


def _svc(center):
    return ConnectAppsService(
        center, upstream_verifier=lambda service_id, key: True)


def _connect_drive(center, bots=None):
    """账号面连接 google-drive（旧单条目 test-field 已删）。"""
    svc = _svc(center)
    account = svc.create_account(
        "google-drive", label="drive", owner_principal="hughes")
    out = svc.connect_api_key(account["account_id"],
                              api_key="fake-token", actor="hughes")
    if bots:
        svc.set_visible_bots(account["account_id"], bots, actor="hughes")
    return svc, out


def _fake_drive(token):
    def handler(request):
        assert request.headers["Authorization"] == "Bearer fake-token"
        assert request.method == "GET"  # 只读：测试场永不发写请求
        if request.url.path.endswith("/files/f1"):
            return httpx.Response(200, json={"id": "f1", "name": "测试文档",
                "mimeType": "application/vnd.google-apps.document"})
        if request.url.path.endswith("/export"):
            return httpx.Response(200, text="第一行\n第二行\n")
        return httpx.Response(200, json={"files": [
            {"id": "f1", "name": "测试文档", "mimeType":
             "application/vnd.google-apps.document", "size": "123",
             "modifiedTime": "2026-12-17T00:00:00Z"},
            {"id": "f2", "name": "notes.txt", "mimeType": "text/plain",
             "size": "10", "modifiedTime": "2026-12-16T00:00:00Z"}]})
    return DriveClient(token, transport=httpx.MockTransport(handler))


def test_drive_client_readonly_list_and_read():
    client = _fake_drive("fake-token")
    files = client.list_files()
    assert [f["name"] for f in files] == ["测试文档", "notes.txt"]
    assert not hasattr(client, "create_file")
    assert not hasattr(client, "delete_file")
    assert not hasattr(client, "share_file")


def test_generated_connctr_ref_bank_card_shaped_suffix_keeps():
    """生成 ref 的 uuid 后缀数字子序列偶呈银行卡形（约 1/1000，
    CI 53200894096 shard31 allocation 红）：两面 vault 名判定
    （内存保险库 + 生产 SecretStore）都须认精确生成形状，
    非生成形状的 labelled secret 仍拒。"""
    from src.common.credential_value import vault_name_or_empty
    from src.common.secret_value import secret_name

    ref = "connctr/google-drive/ab15679c50c743d6a476ab550feb04e8"
    assert vault_name_or_empty(ref) == ref
    assert secret_name(ref) == ref
    pkce = "connctr/oauth-pkce/ab15679c50c743d6"
    assert vault_name_or_empty(pkce) == pkce
    assert secret_name(pkce) == pkce
    assert vault_name_or_empty("magic_link-123456789012") == ""
    assert secret_name("magic_link-123456789012") is None


def test_testfield_blocked_when_not_connected(tmp_path):
    center = _center(tmp_path)
    svc = _svc(center)
    account = svc.create_account(
        "google-drive", label="drive", owner_principal="hughes")
    run = run_account_test_field(
        svc, account_id=account["account_id"], operation="list_files",
        principal="hughes", is_root=True)
    assert run["status"] == "blocked"
    assert run["external_send"] is False
    assert drive_status(center)["connected"] is False
    assert drive_status(center)["missing"]  # 外部凭证阻塞如实列
    assert list_runs(center)[0]["run_id"] == run["run_id"]


def test_testfield_refuses_write_and_send(tmp_path):
    center = _center(tmp_path)
    svc, account = _connect_drive(center)
    for op in ("send_message", "delete_file", "share_file", "create_file"):
        run = run_account_test_field(
            svc, account_id=account["account_id"], operation=op,
            drive_client_factory=_fake_drive,
            principal="hughes", is_root=True)
        assert run["status"] == "refused", op
    actions = [a["action"] for a in center.audit_log("google-drive")]
    assert actions.count("test_field_refused") == 4


def test_testfield_allocation_fail_closed_then_completed(tmp_path):
    center = _center(tmp_path)
    svc, account = _connect_drive(center, bots=[])
    run = run_account_test_field(
        svc, account_id=account["account_id"], operation="list_files",
        bot_id="bot-eng", drive_client_factory=_fake_drive,
        principal="hughes", is_root=True)
    assert run["status"] == "blocked"  # 未分配员工不可用
    svc.set_visible_bots(account["account_id"], ["bot-eng"],
                         actor="hughes")
    team = SquadTaskStore(str(tmp_path / "team.db"))
    run = run_account_test_field(
        svc, account_id=account["account_id"], operation="list_files",
        bot_id="bot-eng", drive_client_factory=_fake_drive,
        team_store=team, principal="hughes", is_root=True)
    assert run["status"] == "completed"
    assert run["summary"]["file_count"] == 2
    assert run["task_id"] and team.get_task(run["task_id"])["status"] == "done"
    assert "fake-token" not in json.dumps(run)  # 员工/前端永不见 token


def test_testfield_read_file_analysis(tmp_path):
    center = _center(tmp_path)
    svc, account = _connect_drive(center, bots=["bot-eng"])
    run = run_account_test_field(
        svc, account_id=account["account_id"], operation="read_file",
        bot_id="bot-eng", file_id="f1",
        drive_client_factory=_fake_drive,
        principal="hughes", is_root=True)
    assert run["status"] == "completed"
    assert run["summary"]["lines"] == 3


def test_revoke_then_old_credential_unusable_and_restart_keeps_runs(tmp_path):
    center = _center(tmp_path)
    svc, account = _connect_drive(center, bots=["bot-eng"])
    run = run_account_test_field(
        svc, account_id=account["account_id"], operation="list_files",
        bot_id="bot-eng", drive_client_factory=_fake_drive,
        principal="hughes", is_root=True)
    assert run["status"] == "completed"
    svc.revoke_account(account["account_id"], actor="hughes")
    run2 = run_account_test_field(
        svc, account_id=account["account_id"], operation="list_files",
        bot_id="bot-eng", drive_client_factory=_fake_drive,
        principal="hughes", is_root=True)
    assert run2["status"] == "blocked"  # 撤销后旧凭证不可调用
    # 重启：新实例同库，运行记录与撤销状态保留
    center2 = ConnectionCenter(str(tmp_path / "cc.db"),
                               vault=InMemoryCredentialVault())
    svc2 = _svc(center2)
    assert svc2.get_account(account["account_id"],
                            is_root=True)["status"] == "revoked"
    assert len(list_runs(center2)) == 2
