"""渠道发送面关闭态扫查负测。

同类缺陷两形:
1. with 退出后对已关闭 client 调 post (Twilio 旧缺陷) —— AST 守卫扫
   渠道发送文件, 同函数内 with 绑定名在块外被调用即红。
2. 长寿命 client close() 不置 None, close 后再 send 拿到已关闭
   client 必失败 (kernel HTTPAdapter) —— FakeClient 忠实模拟关闭态。
"""
from __future__ import annotations

import ast
from pathlib import Path

import httpx

from src.kernels.network import (
    AdapterConfig, HTTPAdapter, Message, MessageStatus, ProtocolType,
)

_CHANNEL_FILES = [
    "src/ai/channels.py",
    "src/gateway/channels.py",
    "src/gateway/connections.py",
    "src/integrations/whatsapp_business.py",
    "src/integrations/slack_adapter.py",
    "src/integrations/discord_adapter.py",
    "src/integrations/brevo_adapter.py",
    "src/integrations/meta_social_adapter.py",
    "src/integrations/google_sheets_adapter.py",
    "src/integrations/google_workspace.py",
    "src/integrations/mail_imap.py",
    "src/x/client.py",
    "src/tasks/webpush.py",
    "src/kernels/network/__init__.py",
]
_SEND_METHODS = {"post", "get", "request", "send", "send_message",
                 "sendmail", "login", "select", "uid", "stream"}


def _own_nodes(fn):
    stack = list(fn.body)
    while stack:
        n = stack.pop()
        yield n
        for c in ast.iter_child_nodes(n):
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef,
                              ast.ClassDef, ast.Lambda)):
                continue
            stack.append(c)


def test_no_channel_send_call_on_closed_with_bound_client():
    root = Path(__file__).resolve().parents[1]
    offences = []
    for rel in _CHANNEL_FILES:
        tree = ast.parse((root / rel).read_text(encoding="utf-8"))
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            nodes = list(_own_nodes(fn))
            for node in nodes:
                if not isinstance(node, (ast.With, ast.AsyncWith)):
                    continue
                bound = set()
                for item in node.items:
                    ov = item.optional_vars
                    if isinstance(ov, ast.Name):
                        bound.add(ov.id)
                    elif isinstance(ov, ast.Tuple):
                        bound.update(e.id for e in ov.elts
                                     if isinstance(e, ast.Name))
                if not bound:
                    continue
                for n in nodes:
                    if (isinstance(n, ast.Call)
                            and isinstance(n.func, ast.Attribute)
                            and isinstance(n.func.value, ast.Name)
                            and n.func.value.id in bound
                            and n.func.attr in _SEND_METHODS
                            and n.lineno > node.end_lineno):
                        offences.append(
                            f"{rel}:{n.lineno} {n.func.value.id}."
                            f"{n.func.attr}() after with ends "
                            f"{node.end_lineno} in {fn.name}")
    assert offences == []


def _install_fake_client(monkeypatch):
    created = []

    class FakeResponse:
        status_code = 200

    class FakeClient:
        def __init__(self, *a, **k):
            self.closed = False
            created.append(self)

        def post(self, url, content=None, headers=None):
            if self.closed:
                raise RuntimeError(
                    "Cannot send a request, as the client has been closed.")
            return FakeResponse()

        def close(self):
            self.closed = True

    monkeypatch.setattr(httpx, "Client", FakeClient)
    return created


def _msg():
    return Message(type="t", content="x", source="s", destination="d",
                   protocol=ProtocolType.HTTP)


def test_http_adapter_send_after_close_rebuilds_client(monkeypatch):
    created = _install_fake_client(monkeypatch)
    adapter = HTTPAdapter(AdapterConfig(
        name="http", protocol=ProtocolType.HTTP,
        endpoint="http://127.0.0.1:9", config={"timeout": 1.0}))
    assert adapter.send(_msg()) is True
    adapter.close()
    adapter.close()  # 幂等
    msg = _msg()
    assert adapter.send(msg) is True, msg.metadata.get("error")
    assert msg.status == MessageStatus.DELIVERED
    assert len(created) == 2
    assert created[0].closed is True
    adapter.close()
