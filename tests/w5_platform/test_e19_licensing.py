"""E19 商业化脚手架：签发→校验→过期/吊销被拒 + 端点 + 中间件。"""

from __future__ import annotations

import base64
import json
from datetime import date, timedelta

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.licensing import license as lic
from src.licensing.middleware import LicenseGateMiddleware


@pytest.fixture()
def keys():
    private = Ed25519PrivateKey.generate()
    priv_b64 = base64.b64encode(
        private.private_bytes(
            serialization.Encoding.Raw,
            serialization.PrivateFormat.Raw,
            serialization.NoEncryption(),
        )
    ).decode()
    pub_b64 = base64.b64encode(
        private.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw
        )
    ).decode()
    return priv_b64, pub_b64


def test_issue_verify_expire_revoke_tamper(keys):
    priv, pub = keys
    payload = lic.issue_license(priv, licensee="测试公司", expires_at="2099-01-01")
    assert lic.verify_license_payload(payload, public_key_b64=pub, revoked=set())["status"] == "valid"
    # 过期
    old = lic.issue_license(
        priv, licensee="测试公司",
        expires_at=(date.today() - timedelta(days=1)).isoformat(),
    )
    assert lic.verify_license_payload(old, public_key_b64=pub, revoked=set())["status"] == "expired"
    # 吊销（nonce 与整户两种）
    assert lic.verify_license_payload(
        payload, public_key_b64=pub, revoked={payload["nonce"]}
    )["status"] == "revoked"
    assert lic.verify_license_payload(
        payload, public_key_b64=pub, revoked={"测试公司"}
    )["status"] == "revoked"
    # 篡改
    forged = dict(payload, edition="enterprise")
    assert lic.verify_license_payload(forged, public_key_b64=pub, revoked=set())["status"] == "invalid"
    assert lic.verify_license_payload({}, public_key_b64=pub)["status"] == "invalid"


def test_endpoints_and_reserved(keys, monkeypatch, tmp_path):
    priv, pub = keys
    monkeypatch.setenv(lic.PUBLIC_KEY_ENV, pub)
    monkeypatch.setenv(lic.REVOCATIONS_ENV, str(tmp_path / "revocations.json"))
    from src.gateway.licensing_api import router

    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    payload = lic.issue_license(priv, licensee="端点公司", expires_at="2099-01-01")
    assert client.post("/v1/license/verify", json=payload).json()["status"] == "valid"
    (tmp_path / "revocations.json").write_text(
        json.dumps({"revoked": [payload["nonce"]]}), encoding="utf-8"
    )
    assert client.post("/v1/license/verify", json=payload).json()["status"] == "revoked"
    status = client.get("/v1/license/status").json()
    assert status["enabled"] is False and status["status"] == "disabled"
    reserved = client.get("/v1/commerce/reserved").json()
    assert reserved["payment"]["enabled"] is False
    assert reserved["pricing"]["plans"] is None  # 未定价，不编价格


def test_middleware_default_off_and_gate(keys, monkeypatch, tmp_path):
    priv, pub = keys
    app = FastAPI()

    @app.get("/v1/ping")
    def ping():
        return {"ok": True}

    @app.get("/v1/license/status")
    def status():
        return lic.license_status()

    app.add_middleware(LicenseGateMiddleware)
    client = TestClient(app)
    monkeypatch.delenv("JARVIS_LICENSE_REQUIRED", raising=False)
    assert client.get("/v1/ping").status_code == 200  # 默认关零影响
    # 开启 + 无证 → 403，状态端点豁免
    monkeypatch.setenv("JARVIS_LICENSE_REQUIRED", "1")
    monkeypatch.setenv(lic.LICENSE_FILE_ENV, str(tmp_path / "missing.json"))
    monkeypatch.setenv(lic.PUBLIC_KEY_ENV, pub)
    monkeypatch.setenv(lic.REVOCATIONS_ENV, str(tmp_path / "revocations.json"))
    blocked = client.get("/v1/ping")
    assert blocked.status_code == 403
    assert blocked.json()["detail"]["status"] == "missing"
    assert client.get("/v1/license/status").status_code == 200
    # 放有效证 → 放行；吊销后 → 403 revoked
    payload = lic.issue_license(priv, licensee="中间件公司", expires_at="2099-01-01")
    (tmp_path / "missing.json").write_text(json.dumps(payload), encoding="utf-8")
    assert client.get("/v1/ping").status_code == 200
    (tmp_path / "revocations.json").write_text(
        json.dumps([payload["nonce"]]), encoding="utf-8"
    )
    blocked = client.get("/v1/ping")
    assert blocked.status_code == 403
    assert blocked.json()["detail"]["status"] == "revoked"
