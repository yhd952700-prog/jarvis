"""Identity/secrets face guard: pins + choose-one honesty."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_keycloak_winner_pin_and_honesty():
    from src.common.keycloak_status import (
        IMAGE, PINNED_VERSION, keycloak_status)
    assert PINNED_VERSION == "26.8.4"
    assert IMAGE == "quay.io/keycloak/keycloak:26.8.4@sha256:d6fa62cdbf02f731d58ecc23d26dc90d3696a7bd839d6452189ad19b454bb165"
    st = keycloak_status()
    assert st["pinned_version"] == "26.8.4"
    assert st["licence"] == "Apache-2.0"
    assert st["runs_keycloak"] is False
    assert st["approval_required"] is True
    assert "NOT_VERIFIED" in st["note"]
    assert "authentik loser not installed" in st["note"]


def test_infisical_pin_and_honesty():
    from src.common.infisical_status import (
        IMAGE, PINNED_VERSION, infisical_status)
    assert PINNED_VERSION == "v0.167.32"
    assert IMAGE == "infisical/infisical:v0.167.32@sha256:d557edb65d346e072f7ce5e75692a60482438dd9d11b9398c3d6be6c5c470336"
    st = infisical_status()
    assert st["pinned_version"] == "v0.167.32"
    assert st["licence"] == "MIT"
    assert st["runs_infisical"] is False
    assert st["approval_required"] is True
    assert "NOT_VERIFIED" in st["note"]
    assert "ee/" in st["note"]


def test_pocs_and_workflow_pinned():
    kc = (ROOT / "scripts/keycloak_poc.py").read_text()
    inf = (ROOT / "scripts/infisical_poc.py").read_text()
    wf = (ROOT / ".github/workflows/"
          "identity-secrets-verify.yml").read_text()
    assert "quay.io/keycloak/keycloak:26.8.4@sha256:" in kc
    assert "openid-configuration" in kc and "timeout" in kc
    assert "infisical/infisical:v0.167.32@sha256:" in inf
    assert "LICENSE_KEY" not in inf.split('"""', 2)[-1]
    assert "@sha256:" in inf  # postgres/redis digest pins
    assert "latest" not in kc and "latest" not in inf
    assert "main" in wf and "recovery/ci-root-cause" in wf
