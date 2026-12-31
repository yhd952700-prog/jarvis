"""Beauty6 b21: connect-apps page item-by-item vs backend.

Backend truth: wordpress (site+user+app password), slack (bot token
+ signing secret) and whatsapp (Twilio SID + auth token) are
multi-field connects with dedicated routes; a single-Key form cannot
connect them (whatsapp had no frontend route at all). OAuth is only
available where backend oauth_available says so (github/gmail);
key-only services must not offer a dead OAuth button. Account rows
must surface backend meta (auth method / scopes / last health).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISLAND = (ROOT / "frontend/src/workbench/apps-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
BACKEND = (ROOT / "src/integrations/connect_apps.py").read_text(encoding="utf-8")


def test_b21_backend_out_carries_connect_truth():
    assert '"oauth_available"' in BACKEND
    assert '"connect_kind"' in BACKEND
    for kind in ('"wordpress"', '"slack"', '"whatsapp"'):
        assert kind in BACKEND


def test_b21_multi_field_forms_and_routes():
    # Adapter routes for the three dedicated backend connects.
    for route in ("/connect-wordpress", "/connect-slack",
                  "/connect-whatsapp"):
        assert INDEX.count(route) >= 1, route
    assert "connectAppWhatsapp" in INDEX
    # Modal collects the paired fields, not one generic Key.
    for label in ("站点地址", "应用密码", "Signing Secret",
                  "Twilio Account SID", "Auth Token"):
        assert label in ISLAND, label
    assert "serviceId" in ISLAND


def test_b21_oauth_only_where_backend_supports():
    assert "canOAuth" in ISLAND
    assert "oauth_available" in INDEX
    # Account snapshot carries service + meta line from backend.
    assert "metaLine" in ISLAND
    assert "last_health_at" in INDEX
    assert "scopes" in INDEX
