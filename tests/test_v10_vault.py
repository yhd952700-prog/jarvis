"""凭据库端点（``/v1/vault``，控制台 v1.0 A7）回归。

覆盖：CRUD、列表掩码（密码全掩码、卡号只留末四位）、静态加密
（读 store 文件——无明文凭据）、Owner 专属（成员 403、无 viewer
403）、404、类型过滤、422 校验。
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import vault
from src.gateway.ai_management import GoalViewer
from src.security.secret_store import LocalEncryptedSecretStore


@pytest.fixture()
def store(tmp_path, monkeypatch):
    """隔离的本地加密 store；vault 模块的 _get_store 指向它。"""
    instance = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    monkeypatch.setattr(vault, "_get_store", lambda: instance)
    return instance


@pytest.fixture()
def store_dir(tmp_path):
    return tmp_path / "secrets"


def _client(viewer):
    app = FastAPI()
    app.include_router(vault.build_router(viewer_dependency=lambda: viewer))
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture()
def root_client(store):
    viewer = GoalViewer(principal="root1", subtree=("root1",), is_root=True)
    return _client(viewer)


@pytest.fixture()
def member_client(store):
    viewer = GoalViewer(principal="child_a", subtree=("child_a",), is_root=False)
    return _client(viewer)


@pytest.fixture()
def no_viewer_client(store):
    app = FastAPI()
    app.include_router(vault.build_router())
    return TestClient(app, raise_server_exceptions=False)


LOGIN = {
    "type": "login",
    "label": "Liuhao 1688",
    "fields": {
        "username": "kingye",
        "password": "S3cret-P@ssw0rd!",
        "url": "https://www.1688.com",
        "notes": "采购号",
    },
}

CARD = {
    "type": "card",
    "label": "公司卡",
    "fields": {
        "cardholder": "KING YE",
        "number": "4111111111111234",
        "expiry": "12/29",
        "notes": "",
    },
}

CONTACT = {
    "type": "contact",
    "label": "供应商张",
    "fields": {
        "name": "张三",
        "phone": "+86 13800000000",
        "email": "zhang@example.com",
        "address": "广州",
        "notes": "",
    },
}


def test_create_login_and_get_full_secret(root_client):
    created = root_client.post("/v1/vault/entries", json=LOGIN)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["type"] == "login"
    assert body["label"] == "Liuhao 1688"
    # 创建响应是掩码视图：完整密码只在单条 GET 出现。
    assert body["fields"]["password"] == vault._MASKED_PASSWORD
    assert body["fields"]["username"] == "kingye"
    entry_id = body["id"]

    got = root_client.get(f"/v1/vault/entries/{entry_id}")
    assert got.status_code == 200
    assert got.json()["fields"]["password"] == "S3cret-P@ssw0rd!"
    assert got.json()["fields"]["url"] == "https://www.1688.com"


def test_list_masks_secrets_and_filters_by_type(root_client):
    root_client.post("/v1/vault/entries", json=LOGIN)
    root_client.post("/v1/vault/entries", json=CARD)
    root_client.post("/v1/vault/entries", json=CONTACT)

    listed = root_client.get("/v1/vault/entries")
    assert listed.status_code == 200
    body = listed.json()
    assert body["total"] == 3
    by_type = {e["type"]: e for e in body["entries"]}
    assert by_type["login"]["fields"]["password"] == vault._MASKED_PASSWORD
    assert "S3cret-P@ssw0rd!" not in listed.text
    assert by_type["card"]["fields"]["number"] == "•••• •••• •••• 1234"
    assert "4111111111111234" not in listed.text
    assert by_type["contact"]["fields"]["phone"] == "+86 13800000000"

    logins = root_client.get("/v1/vault/entries", params={"type": "login"})
    assert logins.json()["total"] == 1
    assert logins.json()["entries"][0]["type"] == "login"
    cards = root_client.get("/v1/vault/entries", params={"type": "card"})
    assert cards.json()["total"] == 1


def test_patch_and_delete(root_client):
    entry_id = root_client.post("/v1/vault/entries", json=LOGIN).json()["id"]

    patched = root_client.patch(
        f"/v1/vault/entries/{entry_id}",
        json={"label": "Liuhao 1688（新）", "fields": {"notes": "已改备注"}},
    )
    assert patched.status_code == 200
    assert patched.json()["label"] == "Liuhao 1688（新）"
    assert patched.json()["fields"]["notes"] == "已改备注"
    # 未改的密码仍在（单条 GET 验证），掩码视图不泄露。
    assert root_client.get(f"/v1/vault/entries/{entry_id}").json()["fields"]["password"] == (
        "S3cret-P@ssw0rd!"
    )

    deleted = root_client.delete(f"/v1/vault/entries/{entry_id}")
    assert deleted.status_code == 200
    assert deleted.json() == {"deleted": True, "id": entry_id}
    assert root_client.get(f"/v1/vault/entries/{entry_id}").status_code == 404


def test_encryption_at_rest_no_plaintext_secret(store, store_dir, root_client):
    root_client.post("/v1/vault/entries", json=LOGIN)
    root_client.post("/v1/vault/entries", json=CARD)
    # store 里确有落盘文件（含主密钥与条目密文）。
    files = [p for p in store_dir.rglob("*") if p.is_file()]
    assert files, "expected on-disk store files"
    assert any(p.name == "master.kek" for p in files)
    assert any(p.suffix == ".bin" for p in files)
    blob = b"".join(p.read_bytes() for p in files)
    assert b"S3cret-P@ssw0rd!" not in blob
    assert b"4111111111111234" not in blob
    assert b"kingye" not in blob  # 用户名同样加密存放
    # 但 store 本身能解密读回（加密有效、非丢数据）。
    assert root_client.get("/v1/vault/entries").json()["total"] == 2


def test_owner_only(member_client, no_viewer_client, root_client):
    entry_id = root_client.post("/v1/vault/entries", json=LOGIN).json()["id"]
    for client in (member_client, no_viewer_client):
        assert client.get("/v1/vault/entries").status_code == 403
        assert client.post("/v1/vault/entries", json=LOGIN).status_code == 403
        assert client.get(f"/v1/vault/entries/{entry_id}").status_code == 403
        assert client.patch(
            f"/v1/vault/entries/{entry_id}", json={"label": "x"}
        ).status_code == 403
        assert client.delete(f"/v1/vault/entries/{entry_id}").status_code == 403
    # 成员的 403 不应删掉 Owner 的条目。
    assert root_client.get(f"/v1/vault/entries/{entry_id}").status_code == 200


def test_not_found(root_client):
    assert root_client.get("/v1/vault/entries/does-not-exist").status_code == 404
    assert root_client.patch(
        "/v1/vault/entries/does-not-exist", json={"label": "x"}
    ).status_code == 404
    assert root_client.delete("/v1/vault/entries/does-not-exist").status_code == 404


def test_validation_errors(root_client):
    bad_type = dict(LOGIN, type="passport")
    assert root_client.post("/v1/vault/entries", json=bad_type).status_code == 422
    missing_password = {
        "type": "login",
        "label": "缺密码",
        "fields": {"username": "u"},
    }
    assert root_client.post("/v1/vault/entries", json=missing_password).status_code == 422
    missing_number = {"type": "card", "label": "缺卡号", "fields": {"cardholder": "X"}}
    assert root_client.post("/v1/vault/entries", json=missing_number).status_code == 422
    unknown_field = {
        "type": "login",
        "label": "多余字段",
        "fields": {"username": "u", "password": "p", "totp": "123456"},
    }
    assert root_client.post("/v1/vault/entries", json=unknown_field).status_code == 422
    empty_label = dict(LOGIN, label="   ")
    assert root_client.post("/v1/vault/entries", json=empty_label).status_code == 422
    assert root_client.get("/v1/vault/entries", params={"type": "nope"}).status_code == 422
    # 校验失败不落盘。
    assert root_client.get("/v1/vault/entries").json()["total"] == 0


def test_card_short_number_masked(root_client):
    short = {"type": "card", "label": "短卡号", "fields": {"number": "123"}}
    created = root_client.post("/v1/vault/entries", json=short)
    assert created.status_code == 201
    assert created.json()["fields"]["number"] == "••••"
    entry_id = created.json()["id"]
    assert root_client.get(f"/v1/vault/entries/{entry_id}").json()["fields"]["number"] == "123"
