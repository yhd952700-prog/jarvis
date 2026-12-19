"""F-line Rakazo wiring tests: real backend call paths, default ON.

Proves email_typo + organization_domains are called from the company
member-email / allowed-domain endpoints (full app via TestClient,
same fixture shape as tests/company_space) and from the service
layer, advisory and fail-open: typo/mismatch/invalid entries return
200 with a report, a disabled or broken port never blocks.
"""
import pytest
from fastapi.testclient import TestClient

from src.company_space import _reset_company_space_store, email_policy
from src.company_space.email_policy import (
    check_member_email,
    validate_allowed_domains,
)
from src.workbench.store import _reset_workbench_store

PASSWORD = "rakazo-wire-test-pass-1"
TYPO_ENV = "JARVIS_RAKAZO_EMAIL_TYPO_ENABLED"
DOMAINS_ENV = "JARVIS_RAKAZO_ORGANIZATION_DOMAINS_ENABLED"


# --- service layer -------------------------------------------------------

def test_service_defaults_on_suggests_and_matches(monkeypatch):
    monkeypatch.delenv(TYPO_ENV, raising=False)
    monkeypatch.delenv(DOMAINS_ENV, raising=False)
    out = check_member_email("ada@gmial.com", ["@Example.COM"])
    assert out["suggestion"] == "ada@gmail.com"
    assert out["email_typo_checked"] is True
    assert out["allowed_domains"] == ["example.com"]
    assert out["matches_allowed_domains"] is False  # gmail != example.com
    ok = check_member_email("ada@example.com", ["example.com"])
    assert ok["suggestion"] is None
    assert ok["matches_allowed_domains"] is True
    # Whole-domain only: subdomain never matches.
    sub = check_member_email("ada@mail.example.com", ["example.com"])
    assert sub["matches_allowed_domains"] is False
    # Empty allowlist: anyone matches (upstream semantics).
    assert check_member_email("ada@anywhere.test")[
        "matches_allowed_domains"] is True


def test_service_validate_domains_dedup_invalid_cap(monkeypatch):
    monkeypatch.delenv(DOMAINS_ENV, raising=False)
    out = validate_allowed_domains(
        ["@Example.COM", "example.com", "*.example.com", "https://x.com"])
    assert out["checked"] is True
    assert out["allowed_domains"] == ["example.com"]
    assert out["invalid_domains"] == ["*.example.com", "https://x.com"]
    assert out["valid"] is False
    many = validate_allowed_domains(
        [f"d{i}.example.com" for i in range(21)])
    assert many["exceeds_max"] is True
    assert many["valid"] is False
    assert many["max_allowed_domains"] == 20


def test_service_invalid_allowlist_match_unknown_not_blocked(monkeypatch):
    monkeypatch.delenv(TYPO_ENV, raising=False)
    monkeypatch.delenv(DOMAINS_ENV, raising=False)
    out = check_member_email("ada@example.com", ["not a domain"])
    assert out["invalid_domains"] == ["not a domain"]
    assert out["matches_allowed_domains"] is None


def test_service_flags_off_fail_open(monkeypatch):
    monkeypatch.setenv(TYPO_ENV, "0")
    monkeypatch.setenv(DOMAINS_ENV, "off")
    out = check_member_email("ada@gmial.com", ["example.com"])
    assert out["suggestion"] is None
    assert out["email_typo_checked"] is False
    assert out["organization_domains_checked"] is False
    assert out["matches_allowed_domains"] is None
    assert validate_allowed_domains(["example.com"])["checked"] is False


def test_service_broken_port_fail_open(monkeypatch):
    # Sixth batch: judgement lives in the TS account-email core; a
    # broken/unavailable core reports honest unknown, never a
    # fabricated suggestion or match.
    def boom(*a, **k):
        raise RuntimeError("core exploded")

    monkeypatch.setattr(email_policy, "_core_client", boom)
    out = check_member_email("ada@gmial.com", ["example.com"])
    assert out["suggestion"] is None
    assert out["email_typo_checked"] is False
    assert out["organization_domains_checked"] is False
    assert out["matches_allowed_domains"] is None
    assert validate_allowed_domains(["example.com"])["checked"] is False


# --- real HTTP endpoints (full app) ---------------------------------------

@pytest.fixture
def client(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "rakazo-wire-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_COMPANY_SPACE_DB": str(tmp_path / "company_space.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
    }
    for k, v in vals.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv(TYPO_ENV, raising=False)
    monkeypatch.delenv(DOMAINS_ENV, raising=False)
    import src.kernels.identity as m
    monkeypatch.setattr(m, "_global_manager", None)
    _reset_workbench_store()
    _reset_company_space_store()
    from src.gateway.main import get_app
    with TestClient(get_app()) as c:
        yield c
    _reset_workbench_store()
    _reset_company_space_store()


def _auth_company(client):
    r = client.post("/v1/accounts/register",
                    json={"principal": "boss", "password": PASSWORD})
    assert r.status_code == 200, r.text
    r = client.post("/v1/auth/login",
                    json={"principal": "boss", "secret": PASSWORD})
    assert r.status_code == 200, r.text
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    r = client.post("/v1/companies", json={"name": "公司A"}, headers=h)
    assert r.status_code == 201, r.text
    return h, r.json()["company"]["company_id"]


def test_endpoints_real_path_typo_and_domains(client):
    h, cid = _auth_company(client)
    r = client.post(f"/v1/companies/{cid}/allowed-domains/validate",
                    json={"domains": ["@Example.COM", "*.bad.com"]},
                    headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["company_id"] == cid
    assert body["allowed_domains"] == ["example.com"]
    assert body["invalid_domains"] == ["*.bad.com"]
    assert body["valid"] is False

    r = client.post(f"/v1/companies/{cid}/member-email/check",
                    json={"email": "ada@gmial.com",
                          "allowed_domains": ["example.com"]},
                    headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["suggestion"] == "ada@gmail.com"
    assert body["matches_allowed_domains"] is False

    r = client.post(f"/v1/companies/{cid}/member-email/check",
                    json={"email": "ada@example.com",
                          "allowed_domains": ["example.com"]},
                    headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["suggestion"] is None
    assert r.json()["matches_allowed_domains"] is True


def test_endpoints_unknown_company_404(client):
    h, _cid = _auth_company(client)
    for path, payload in [
        ("/v1/companies/co-nope/allowed-domains/validate",
         {"domains": ["example.com"]}),
        ("/v1/companies/co-nope/member-email/check",
         {"email": "ada@example.com"}),
    ]:
        r = client.post(path, json=payload, headers=h)
        assert r.status_code == 404, (path, r.text)


def test_endpoints_flags_off_still_200(client, monkeypatch):
    h, cid = _auth_company(client)
    monkeypatch.setenv(TYPO_ENV, "0")
    monkeypatch.setenv(DOMAINS_ENV, "0")
    r = client.post(f"/v1/companies/{cid}/member-email/check",
                    json={"email": "ada@gmial.com",
                          "allowed_domains": ["example.com"]},
                    headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["suggestion"] is None
    assert r.json()["matches_allowed_domains"] is None
    r = client.post(f"/v1/companies/{cid}/allowed-domains/validate",
                    json={"domains": ["example.com"]}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["checked"] is False
