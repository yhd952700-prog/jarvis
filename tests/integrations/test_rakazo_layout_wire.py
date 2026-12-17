"""Rakazo layout_ratios backend wiring tests (flag default OFF).

Proves GET /v1/workbench/layout-config is a real callable backend
path (full app via TestClient): flag off (the default) returns
enabled=false with null config/layout so the current layout is
untouched; flag on returns the contract constants and, given a
viewport width, the resolve_layout three-zone resolution.
"""
import pytest
from fastapi.testclient import TestClient

from src.company_space import _reset_company_space_store
from src.workbench.store import _reset_workbench_store

PASSWORD = "rakazo-layout-wire-test-password"
ENV = "JARVIS_RAKAZO_LAYOUT_ENABLED"
PATH = "/v1/workbench/layout-config"


@pytest.fixture
def client(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "rakazo-layout-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_COMPANY_SPACE_DB": str(tmp_path / "company_space.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
    }
    for k, v in vals.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv(ENV, raising=False)
    import src.kernels.identity as m
    monkeypatch.setattr(m, "_global_manager", None)
    _reset_workbench_store()
    _reset_company_space_store()
    from src.gateway.main import get_app
    with TestClient(get_app()) as c:
        yield c
    _reset_workbench_store()
    _reset_company_space_store()


def _auth(client):
    r = client.post("/v1/accounts/register",
                    json={"principal": "boss", "password": PASSWORD})
    assert r.status_code == 200, r.text
    r = client.post("/v1/auth/login",
                    json={"principal": "boss", "secret": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_layout_config_requires_auth(client):
    r = client.get(PATH)
    assert r.status_code in (401, 403), r.text


def test_layout_config_flag_default_off_unchanged(client):
    h = _auth(client)
    r = client.get(PATH, params={"viewport_width": 1440}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["enabled"] is False
    assert body["feature_flag"] == ENV
    assert body["config"] is None
    assert body["layout"] is None


def test_layout_config_flag_on_config_and_resolution(client, monkeypatch):
    h = _auth(client)
    monkeypatch.setenv(ENV, "1")
    r = client.get(PATH, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["enabled"] is True
    assert body["layout"] is None
    assert body["config"] == {
        "roster_default_width": 316,
        "roster_min_width": 256,
        "roster_max_width": 480,
        "roster_collapsed_width": 72,
        "panel_default_width": 384,
        "chat_min_width": 320,
        "mobile_breakpoint": 768,
    }

    r = client.get(PATH, params={"viewport_width": 1440}, headers=h)
    assert r.status_code == 200, r.text
    layout = r.json()["layout"]
    assert layout["mode"] == "desktop"
    assert layout["roster_width"] == 316
    assert layout["panel_inline"] is True
    assert layout["chat_width"] == 1440 - 316 - 384
    assert layout["chat_meets_min"] is True

    # Panel overlays before chat is squeezed below the 320 floor.
    r = client.get(PATH, params={"viewport_width": 1000}, headers=h)
    layout = r.json()["layout"]
    assert layout["panel_inline"] is False
    assert layout["panel_overlay"] is True
    assert layout["chat_width"] == 1000 - 316

    # Dragged roster width is clamped to the contract range.
    r = client.get(
        PATH, params={"viewport_width": 1600, "roster_width": 900},
        headers=h)
    assert r.json()["layout"]["roster_width"] == 480

    # Mobile: roster/panel are overlays, chat takes the full width.
    r = client.get(PATH, params={"viewport_width": 390}, headers=h)
    layout = r.json()["layout"]
    assert layout["mode"] == "mobile"
    assert layout["roster_overlay"] is True
    assert layout["chat_width"] == 390


def test_layout_config_invalid_viewport_422(client, monkeypatch):
    h = _auth(client)
    monkeypatch.setenv(ENV, "1")
    r = client.get(PATH, params={"viewport_width": 0}, headers=h)
    assert r.status_code == 422, r.text
