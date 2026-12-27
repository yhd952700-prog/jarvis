"""Patch2 shard B guards: B23 catalog surface in Model Hub, B28 single
connector contract authority.

B23: the account-domain catalog (CRUD/test/discover/onboard/limits/
revoke/key-status/local/providers) lives under
/api/v2/model-hub/catalog/* with the same account-visibility and
key_limits semantics; the legacy /v1/models* routes are deleted and
in-repo callers migrated. The ai_model_config store itself and old
credential columns remain (deletion gate), not claimed cleared.

B28: src.integrations.connection_center.PROVIDERS is the single
connector contract authority. e11 CHANNEL_SERVICES /
PROVIDER_REVOKE_URLS are derived views, the connection-center payload
exposes oauth_available derived from PROVIDERS, the console page
carries no hard-coded OAuth service set, and skill-package manifests
must agree with PROVIDERS.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CATALOG_ROUTES = {
    ("GET", "/api/v2/model-hub/catalog"),
    ("GET", "/api/v2/model-hub/catalog/providers"),
    ("GET", "/api/v2/model-hub/catalog/local"),
    ("GET", "/api/v2/model-hub/catalog/{model_id}"),
    ("POST", "/api/v2/model-hub/catalog"),
    ("PUT", "/api/v2/model-hub/catalog/{model_id}"),
    ("DELETE", "/api/v2/model-hub/catalog/{model_id}"),
    ("POST", "/api/v2/model-hub/catalog/{model_id}/default"),
    ("POST", "/api/v2/model-hub/catalog/test"),
    ("POST", "/api/v2/model-hub/catalog/{model_id}/test"),
    ("POST", "/api/v2/model-hub/catalog/discover"),
    ("POST", "/api/v2/model-hub/catalog/onboard"),
    ("GET", "/api/v2/model-hub/catalog/{model_id}/key-status"),
    ("PUT", "/api/v2/model-hub/catalog/{model_id}/limits"),
    ("POST", "/api/v2/model-hub/catalog/{model_id}/revoke"),
}


def _routes(router):
    out = set()
    for route in router.routes:
        for method in (getattr(route, "methods", None) or set()):
            if method in {"GET", "POST", "PUT", "DELETE", "PATCH"}:
                out.add((method, route.path))
    return out


def test_b23_catalog_routes_in_hub_old_routes_deleted():
    from src.gateway.models import router

    routes = _routes(router)
    assert CATALOG_ROUTES <= routes
    assert not [p for _, p in routes if p.startswith("/v1/models")]


def test_b23_no_legacy_caller_literals():
    """Production/test/script callers use the Hub catalog path.

    Upstream provider endpoints (``{base}/v1/models`` in discovery,
    sidecar, fake-upstream fixtures) are a different surface and are
    excluded by path; historical docs/console dist are B19 scope.
    """
    offenders = []
    for base in ("src", "tests", "scripts"):
        for path in (ROOT / base).rglob("*"):
            if path.suffix not in {".py", ".ps1", ".ts", ".tsx", ".js"}:
                continue
            if path.name == Path(__file__).name:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for i, line in enumerate(text.splitlines(), 1):
                if '"/v1/models' in line or "'/v1/models" in line or "`/v1/models" in line:
                    # upstream fake / discovery construction
                    if path.name in {"connect_live_verify.py",
                                     "test_model_discovery_preview.py",
                                     "test_model_hub_oauth_e2e.py",
                                     "test_b13s2_patch_cleanup.py","test_api_usage_observation.py"}:
                        continue  # fake upstream / gone-route guard
                    if "anthropic" in line.lower() or "upstream" in line.lower():
                        continue
                    offenders.append(f"{path.relative_to(ROOT)}:{i}:{line.strip()[:100]}")
    assert offenders == []


def test_b23_openapi_and_api_client_synced():
    spec = (ROOT / "openapi.yaml").read_text(encoding="utf-8")
    assert "\n  /v1/models" not in spec
    assert "\n  /api/v2/model-hub/catalog:" in spec
    assert "\n  /api/v2/model-hub/catalog/{model_id}/limits:" in spec
    client = (ROOT / "frontend/src/generated/api-client.ts").read_text(encoding="utf-8")
    assert '"/v1/models' not in client
    assert "/api/v2/model-hub/catalog" in client


def test_b28_providers_single_contract_authority():
    from src.gateway.e11_capabilities import CHANNEL_SERVICES, PROVIDER_REVOKE_URLS
    from src.integrations.connection_center import PROVIDERS

    assert set(CHANNEL_SERVICES) == {"whatsapp", "telegram", "x"}
    for service_id, meta in CHANNEL_SERVICES.items():
        contract = PROVIDERS[service_id]
        assert meta["display_name"] == contract["display_name"]
        assert meta["auth_method"] == contract["auth_method"]
        assert meta["revoke_path"] == contract["revoke_path"]
        assert meta["provider_revoke_supported"] == contract["provider_revoke_supported"]
    assert PROVIDER_REVOKE_URLS == {
        sid: meta["revoke_url"]
        for sid, meta in PROVIDERS.items()
        if meta.get("revoke_url")
    }
    # e11 must derive, not re-declare literals
    e11 = (ROOT / "src/gateway/e11_capabilities.py").read_text(encoding="utf-8")
    assert "Twilio 侧请在" not in e11
    assert "oauth2.googleapis.com/revoke" not in e11


def test_b28_oauth_available_derived_from_contract():
    from src.integrations.connection_center import PROVIDERS, oauth_available

    expected = {
        sid for sid, meta in PROVIDERS.items()
        if meta.get("auth_method") == "oauth_authorization_code"
        and meta.get("authorize_url") and meta.get("client_id_env")
    }
    assert expected == {"github", "google-drive", "gmail",
                        "docusign", "fitbit"}  # ci19 +2 OAuth providers
    for sid in PROVIDERS:
        assert oauth_available(sid) == (sid in expected)
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    assert "OAUTH_SERVICES" not in page
    assert "oauth_available" in page


def test_b28_skill_manifests_agree_with_contract():
    from src.integrations.connection_center import PROVIDERS

    for pkg in sorted((ROOT / "skill_packages").glob("connctr-*")):
        manifest = json.loads((pkg / "manifest.json").read_text(encoding="utf-8"))
        conn = manifest["metadata"]["connection"]
        contract = PROVIDERS[conn["service_id"]]
        assert conn["method"] == contract["auth_method"], pkg.name
        if "authorize_url" in conn:
            assert conn["authorize_url"] == contract["authorize_url"], pkg.name
            assert conn["token_url"] == contract["token_url"], pkg.name
        assert set(conn["scopes"]) <= set(contract["default_scopes"]), pkg.name
