"""通用企业邮箱 IMAP/SMTP 测试（企业应用真操作线）。

本地/测试账号口径：假协议面验逻辑 + 本地真 SMTP 服务器验线缆；
不连 Hughes 未授权账号、不外发。发信恒审批 fail-closed。
"""
from __future__ import annotations

import socket
import threading

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.integrations import mail_imap as mail
from src.integrations.approval_gate import ApprovalRequiredError, WriteApprovalGate

CFG = mail.MailConfig(host="127.0.0.1", username="u@example.com",
                      imap_port=1143, smtp_port=1025, use_ssl=False)

RAW = (b"From: Alice <alice@example.com>\r\nSubject: Hello\r\n"
       b"Date: Sun, 20 Dec 2026 10:00:00 +0800\r\n"
       b"Content-Type: text/plain; charset=utf-8\r\n\r\nBody text here.\r\n")


class FakeIMAP:
    def __init__(self, config):
        self.config = config

    def login(self, user, password):
        assert password == "pw"
        return "OK", [b"logged in"]

    def select(self, mailbox, readonly=False):
        return "OK", [b"2"]

    def uid(self, command, *args):
        if command == "SEARCH":
            return "OK", [b"1 2"]
        spec = args[1] if len(args) > 1 else ""
        if "RFC822.SIZE" in spec:
            return "OK", [(b"1 (UID 1 RFC822.SIZE %d)" % len(RAW)), b")"]
        return "OK", [(b"1 (UID 1 BODY[] {123}", RAW), b")"]

    def logout(self):
        return "BYE", [b"bye"]


class FakeSMTP:
    sent = []

    def __init__(self, config):
        self.config = config

    def login(self, user, password):
        assert password == "pw"

    def send_message(self, msg):
        FakeSMTP.sent.append(msg)
        return {}

    def quit(self):
        pass


def test_connection_and_list_and_fetch():
    out = mail.test_connection(CFG, "pw", allow_private=True,
                               imap_factory=FakeIMAP)
    assert out["status"] == "connected" and out["messages"] == 2
    rows = mail.list_recent(CFG, "pw", limit=10, allow_private=True,
                            imap_factory=FakeIMAP)
    assert [r["id"] for r in rows] == ["2", "1"]
    assert rows[0]["subject"] == "Hello"
    one = mail.fetch_text(CFG, "pw", "1", allow_private=True,
                          imap_factory=FakeIMAP)
    assert "Body text here" in one["body"] and one["attachments"] == []


def test_auth_error_honest():
    class BadIMAP(FakeIMAP):
        def login(self, user, password):
            import imaplib
            raise imaplib.IMAP4.error("bad credentials")

    with pytest.raises(mail.MailError) as ei:
        mail.test_connection(CFG, "wrong", allow_private=True,
                             imap_factory=BadIMAP)
    assert ei.value.kind == "auth_error"


def test_ssrf_guard_blocks_loopback_by_default():
    with pytest.raises(mail.MailError) as ei:
        mail.test_connection(CFG, "pw", imap_factory=FakeIMAP)
    assert ei.value.kind == "ssrf_blocked"


def test_send_requires_approval_fail_closed():
    FakeSMTP.sent = []
    gate = WriteApprovalGate(checker=lambda aid: "pending")
    with pytest.raises(ApprovalRequiredError):
        mail.send_mail(CFG, "pw", to="bob@example.com", subject="Hi",
                       body="x", approval_id="a1", gate=gate,
                       allow_private=True, smtp_factory=FakeSMTP)
    assert FakeSMTP.sent == []
    gate_ok = WriteApprovalGate(checker=lambda aid: "approved")
    out = mail.send_mail(CFG, "pw", to="bob@example.com", subject="Hi",
                         body="x", approval_id="a1", gate=gate_ok,
                         allow_private=True, smtp_factory=FakeSMTP)
    assert out["status"] == "sent" and len(FakeSMTP.sent) == 1


def test_send_real_local_smtp_server():
    """本地真 SMTP 服务器（socket）收一封，验线缆真接通。"""
    received = []

    def serve(sock):
        conn, _ = sock.accept()
        f = conn.makefile("rb")

        def send(line):
            conn.sendall((line + "\r\n").encode())

        send("220 localhost ESMTP test")
        data_mode = False
        while True:
            line = f.readline()
            if not line:
                break
            text = line.decode("utf-8", "ignore").rstrip("\r\n")
            if data_mode:
                if text == ".":
                    data_mode = False
                    send("250 OK queued")
                else:
                    received.append(text)
                continue
            cmd = text.split(" ")[0].upper()
            if cmd in ("EHLO", "HELO"):
                send("250-localhost")
                send("250 AUTH LOGIN")
            elif cmd == "AUTH":
                send("334 VXNlcm5hbWU6")
                f.readline()
                send("334 UGFzc3dvcmQ6")
                f.readline()
                send("235 Authentication successful")
            elif cmd == "MAIL":
                send("250 OK")
            elif cmd == "RCPT":
                send("250 OK")
            elif cmd == "DATA":
                data_mode = True
                send("354 End data with <CR><LF>.<CR><LF>")
            elif cmd == "QUIT":
                send("221 Bye")
                break
            else:
                send("250 OK")
        conn.close()

    sock = socket.socket()
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", 0))
    sock.listen(1)
    port = sock.getsockname()[1]
    thread = threading.Thread(target=serve, args=(sock,), daemon=True)
    thread.start()
    cfg = mail.MailConfig(host="127.0.0.1", username="u@example.com",
                          smtp_port=port, use_ssl=False, timeout=5)
    gate = WriteApprovalGate(checker=lambda aid: "approved")
    out = mail.send_mail(cfg, "pw", to="bob@example.com",
                         subject="LocalTest", body="hello local",
                         approval_id="a1", gate=gate, allow_private=True)
    thread.join(timeout=5)
    sock.close()
    assert out["status"] == "sent"
    assert any("LocalTest" in line for line in received)
    assert any("hello local" in line for line in received)


def _client(monkeypatch, *, member=True, write_ok=True):
    import src.gateway.enterprise_mail_api as api
    from src.gateway.account_context import (
        AccountContext, require_account_principal,
        require_write_account_principal)
    from src.kernels.identity import _accounts

    def fake_space_context(context, space_id, required_roles=None):
        if not member:
            raise HTTPException(404, detail="not found")
        if required_roles and not write_ok:
            raise HTTPException(403, detail="role required")
        return object()

    monkeypatch.setattr(api, "require_space_context", fake_space_context)
    app = FastAPI()
    app.include_router(api.router)
    node = _accounts.AccountNode(principal="jarvis", parent_id=None,
                                 depth=0, root_id="jarvis")
    ctx = AccountContext(principal="jarvis", node=node, subtree=("jarvis",))
    app.dependency_overrides[require_account_principal] = lambda: ctx
    app.dependency_overrides[require_write_account_principal] = lambda: ctx
    return TestClient(app, raise_server_exceptions=False)


def test_api_status_and_space_gate(monkeypatch):
    client = _client(monkeypatch)
    resp = client.get("/v1/enterprise/mail/status",
                      params={"space_id": "sp-a"})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["capability"] == "imap_smtp"
    assert body["send_requires_approval"] is True
    assert body["credential_storage"] == "none_password_per_connection"
    client2 = _client(monkeypatch, member=False)
    resp = client2.get("/v1/enterprise/mail/status",
                       params={"space_id": "sp-a"})
    assert resp.status_code == 404


def test_api_send_without_approval_rejected(monkeypatch):
    client = _client(monkeypatch)
    resp = client.post("/v1/enterprise/mail/send", json={
        "space_id": "sp-a", "host": "imap.example.com",
        "username": "u@example.com", "password": "pw",
        "to": "bob@example.com", "subject": "Hi", "body": "x"})
    # 无审批单号：审批门 fail-closed（403）或主机守卫先拒（422/502），
    # 绝不 200 发出。
    assert resp.status_code in (403, 422, 502), resp.text
    assert "pw" not in resp.text
