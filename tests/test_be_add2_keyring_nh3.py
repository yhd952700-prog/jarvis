"""be-add2 分片A：keyring OS 钥匙串 + nh3 HTML 清洗真装入。

keyring：生成型 KEK 生产默认进 OS 钥匙串（单出口 os_keyring），
不再与密文同目录落 master.key；后端不可用诚实回落文件并标注，
旧 master.key 库仍可解锁；状态只报后端名/可用性，绝不回显明文。
nh3：单出口 html_sanitize 替换 XssGuard 手写正则清洗三档，
知识 HTML 入库（web_extract）与邮件 HTML 正文默认先经 nh3 清洗，
fail-closed（nh3 缺失抛错不回落手写）。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- keyring
class _FakeBackend:
    """内存假钥匙串后端（模拟可用 OS 后端，priority>0）。"""

    priority = 10
    name = "fake-os-keyring"

    def __init__(self):
        self.store = {}

    def get_password(self, service, username):
        return self.store.get((service, username))

    def set_password(self, service, username, password):
        self.store[(service, username)] = password

    def delete_password(self, service, username):
        self.store.pop((service, username), None)


@pytest.fixture
def fake_keyring(monkeypatch):
    from src.common import os_keyring

    backend = _FakeBackend()
    monkeypatch.setattr(os_keyring, "_backend", lambda: backend)
    monkeypatch.delenv("JARVIS_OS_KEYRING", raising=False)
    return backend


def test_os_keyring_status_counts_only(fake_keyring):
    from src.common.os_keyring import os_keyring_status

    status = os_keyring_status()
    assert status["engine"] == "keyring"
    assert status["available"] is True
    assert status["backend"] == "fake-os-keyring"
    assert "password" not in json.dumps(status).lower()


def test_os_keyring_unavailable_honest(monkeypatch):
    from src.common import os_keyring

    monkeypatch.setattr(os_keyring, "_backend", lambda: None)
    status = os_keyring.os_keyring_status()
    assert status["available"] is False
    assert status["backend"] is None
    assert os_keyring.load_kek("/tmp/whatever") is None
    assert os_keyring.store_kek("/tmp/whatever", b"x" * 32) is False


def test_os_keyring_opt_out_env(monkeypatch, fake_keyring):
    from src.common import os_keyring

    monkeypatch.setenv("JARVIS_OS_KEYRING", "off")
    assert os_keyring.os_keyring_status()["available"] is False
    assert os_keyring.store_kek("/tmp/whatever", b"x" * 32) is False
    assert fake_keyring.store == {}


def test_generated_kek_goes_to_os_keyring_not_disk(tmp_path, fake_keyring):
    from src.security.secret_store import LocalEncryptedSecretStore

    store = LocalEncryptedSecretStore(str(tmp_path))
    store.set("api/key", "s3cr3t-value")
    # KEK 不落盘：无 master.key，master.kek 标注 os-keyring
    assert not (tmp_path / "master.key").exists()
    payload = json.loads((tmp_path / "master.kek").read_text())
    assert payload["kek_kind"] == "os-keyring"
    assert len(fake_keyring.store) == 1
    # 明文 KEK 不出现在任何落盘文件
    kek_b64 = next(iter(fake_keyring.store.values()))
    for path in tmp_path.iterdir():
        if path.is_file():
            assert kek_b64 not in path.read_text(errors="ignore")
    # 重开（新实例）经钥匙串解锁
    reopened = LocalEncryptedSecretStore(str(tmp_path))
    assert reopened.get("api/key") == "s3cr3t-value"


def test_generated_kek_falls_back_to_file_when_unavailable(tmp_path, monkeypatch):
    from src.common import os_keyring
    from src.security.secret_store import LocalEncryptedSecretStore

    monkeypatch.setattr(os_keyring, "_backend", lambda: None)
    store = LocalEncryptedSecretStore(str(tmp_path))
    store.set("k", "v")
    assert (tmp_path / "master.key").exists()
    payload = json.loads((tmp_path / "master.kek").read_text())
    assert payload["kek_kind"] == "generated"
    assert LocalEncryptedSecretStore(str(tmp_path)).get("k") == "v"


def test_legacy_master_key_store_still_unlocks(tmp_path, monkeypatch, fake_keyring):
    """旧库（master.key 文件）即使钥匙串可用也照旧解锁，不被劫持。"""
    from src.common import os_keyring
    from src.security.secret_store import LocalEncryptedSecretStore

    monkeypatch.setattr(os_keyring, "_backend", lambda: None)
    LocalEncryptedSecretStore(str(tmp_path)).set("k", "legacy-v")
    assert (tmp_path / "master.key").exists()
    # 钥匙串恢复可用后旧库仍读文件 KEK
    monkeypatch.setattr(os_keyring, "_backend", lambda: fake_keyring)
    assert LocalEncryptedSecretStore(str(tmp_path)).get("k") == "legacy-v"


def test_os_keyring_kek_missing_fails_closed(tmp_path, fake_keyring):
    from src.security.secret_store import (
        LocalEncryptedSecretStore,
        SecretBackendUnavailable,
    )

    LocalEncryptedSecretStore(str(tmp_path)).set("k", "v")
    fake_keyring.store.clear()  # 钥匙串条目丢失
    with pytest.raises(SecretBackendUnavailable):
        LocalEncryptedSecretStore(str(tmp_path))


def test_vault_status_reports_os_keyring_no_secret(monkeypatch, fake_keyring):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from src.gateway import vault as vault_mod
    from src.gateway.ai_management import GoalViewer
    from src.security.secret_store import InMemorySecretStore

    store = InMemorySecretStore()
    monkeypatch.setattr(vault_mod, "_get_store", lambda: store)
    viewer = GoalViewer(principal="root1", subtree=("root1",), is_root=True)
    app = FastAPI()
    app.include_router(
        vault_mod.build_router(viewer_dependency=lambda: viewer)
    )
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.get("/v1/vault/status")
    assert resp.status_code == 200, resp.text
    block = resp.json()["os_keyring"]
    assert block["engine"] == "keyring"
    assert block["available"] is True
    assert block["backend"] == "fake-os-keyring"
    assert "master-kek" not in resp.text


def test_frontend_vault_row_consumes_os_keyring():
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    bench = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert page == bench
    assert page.count('request("/v1/vault/status")') == 1
    for label in ("系统钥匙串", "os_keyring", "不回显"):
        assert label in page, label


# -------------------------------------------------------------------- nh3
XSS_CASES = [
    '<script>alert(1)</script><p>ok</p>',
    '<p onclick="alert(1)">ok</p>',
    '<img src=x onerror="alert(1)">',
    '<a href="javascript:alert(1)">click</a>',
    '<a href="JaVaScRiPt:alert(1)">click</a>',
    '<svg><animate onbegin="alert(1)"></animate></svg>ok',
    '<iframe src="https://evil.example"></iframe>ok',
    '<math><mtext><script>alert(1)</script></mtext></math>ok',
    '<body background="javascript:alert(1)">ok</body>',
    '<form action="javascript:alert(1)"><input type=submit></form>ok',
    '<style>*{background:url(javascript:alert(1))}</style>ok',
    '<a href="data:text/html,<script>alert(1)</script>">x</a>',
    '<details open ontoggle="alert(1)">ok</details>',
    '<select><style><img src=x onerror=alert(1)></style></select>ok',
]


@pytest.mark.parametrize("payload", XSS_CASES)
def test_nh3_moderate_strips_xss(payload):
    from src.common.html_sanitize import clean_html_fragment

    out = clean_html_fragment(payload).lower()
    for bad in ("<script", "onerror", "onclick", "onbegin", "ontoggle",
                "javascript:", "<iframe", "<svg", "<math", "<form",
                "<style", "data:text/html"):
        assert bad not in out, (payload, out)


def test_nh3_moderate_keeps_safe_markup():
    from src.common.html_sanitize import clean_html_fragment

    out = clean_html_fragment(
        '<p>Hello <b>World</b> <a href="https://example.com">link</a></p>'
    )
    assert "<b>World</b>" in out
    assert 'href="https://example.com"' in out
    assert 'rel="noopener noreferrer"' in out


def test_nh3_strict_strips_all_tags_and_script_content():
    from src.common.html_sanitize import strip_html_to_text

    assert strip_html_to_text("<p>Hello <b>World</b></p>") == "Hello World"
    assert strip_html_to_text(
        "<script>alert(1)</script>safe<style>x{}</style>"
    ) == "safe"


def test_nh3_fail_closed_when_missing(monkeypatch):
    import builtins

    from src.common import html_sanitize

    real_import = builtins.__import__

    def blocked(name, *args, **kwargs):
        if name == "nh3":
            raise ImportError("no nh3")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked)
    with pytest.raises(html_sanitize.HtmlSanitizeError):
        html_sanitize.clean_html_fragment("<p>ok</p>")


def test_xss_guard_delegates_to_nh3_no_hand_sanitizer():
    from src.security.input_sanitizer import SanitizationLevel, XssGuard

    guard = XssGuard()
    assert guard.sanitize_html(
        "<p>Hello <b>World</b></p>", SanitizationLevel.STRICT
    ) == "Hello World"
    moderate = guard.sanitize_html(
        '<p onclick="x()">hi<script>alert(1)</script></p>',
        SanitizationLevel.MODERATE,
    )
    assert "onclick" not in moderate and "<script" not in moderate
    assert "<p>hi</p>" in moderate
    lenient = guard.sanitize_html("<b>x</b>", SanitizationLevel.LENIENT)
    assert lenient == "&lt;b&gt;x&lt;/b&gt;"
    # 手写正则清洗面已删（单出口 html_sanitize）
    assert not hasattr(guard, "_strip_all_tags")
    assert not hasattr(guard, "_remove_dangerous_tags")
    assert not hasattr(guard, "_clean_attributes")


def test_web_extract_sanitizes_before_extraction():
    from src.common.web_extract import extract_web_article

    body = "".join(
        f"<p>Paragraph {i} with enough real article text to pass the "
        f"minimum length gate for extraction testing purposes here.</p>"
        for i in range(6)
    )
    html = (
        "<html><head><title>Clean Title</title>"
        '<meta name="author" content="Ann Author">'
        "<script>alert('xss')</script></head><body><article>"
        f"<h1>Clean Title</h1>{body}"
        '<p onclick="alert(1)">tail</p>'
        '<a href="javascript:alert(1)">evil link</a>'
        "</article></body></html>"
    )
    article = extract_web_article(html)
    assert "alert" not in article.text
    assert "javascript:" not in article.text
    assert "Paragraph 0" in article.text


def test_email_html_body_sanitized_default_path():
    from src.knowledge.extractors import _html_to_text

    out = _html_to_text(
        "<html><body><p>Hello mail</p>"
        "<script>alert(1)</script>"
        '<img src=x onerror="alert(2)">'
        "</body></html>"
    )
    assert "Hello mail" in out
    assert "alert" not in out


def test_html_sanitize_status():
    from src.common.html_sanitize import html_sanitize_status

    status = html_sanitize_status()
    assert status["engine"] == "nh3"
    assert status["enabled"] is True
