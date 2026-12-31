"""admin-check 2026-12-27: Owner allowlist admin face judged fail-closed."""
import json

from src.ai import net_guard as ng

ENT = {"host": "api.example.com", "label": "l", "reason": "r"}


def test_trusted_bare_string_extra_not_char_split():
    assert ng.is_trusted_host("a", extra_hosts="api.example.com") is False
    assert ng.is_trusted_host(
        "api.example.com", extra_hosts="api.example.com") is True
    assert ng.is_trusted_host(
        "api.example.com", extra_hosts=[{"s": "secret"}, None, 7]) is False
    assert ng.is_trusted_host({"s": "secret"}) is False
    assert ng.normalize_host(["a"]) == ""
    assert ng.literal_ip_address({"s": 1}) is None


def test_validate_bounds_and_single_line():
    assert ng.validate_allowlist_entry(
        {**ENT, "label": "x" * 100000})[0] is None
    assert ng.validate_allowlist_entry(
        {**ENT, "reason": "x" * 100000})[0] is None
    assert ng.validate_allowlist_entry(
        {**ENT, "label": "a\nFAKE"})[0] is None
    assert ng.validate_allowlist_entry(
        {**ENT, "reason": "a\rb"})[0] is None
    ok, err = ng.validate_allowlist_entry(ENT)
    assert err is None and ok["host"] == "api.example.com"


def test_validate_host_shape():
    assert ng.validate_allowlist_entry(
        {**ENT, "host": "a" * 64 + ".example.com"})[0] is None
    assert ng.validate_allowlist_entry(
        {**ENT, "host": ".".join(["a" * 60] * 5) + ".com"})[0] is None
    assert ng.validate_allowlist_entry(
        {**ENT, "host": "example.999"})[0] is None


def test_expiry_fail_closed_no_crash():
    assert ng._entry_expired("x") is True
    assert ng._entry_expired({"expires_at": {"s": "secret"}}) is True
    assert ng._entry_expired({"expires_at": "2020-01-01"}) is True
    # Past expiry must not validate into a fake-success add.
    assert ng.validate_allowlist_entry(
        {**ENT, "expires_at": "2020-01-01"})[0] is None
    assert ng.validate_allowlist_entry(
        {**ENT, "expires_at": "not-a-date"})[0] is None


def test_load_dedupe_version_and_corrupt(tmp_path):
    p = tmp_path / "a.json"
    p.write_text(json.dumps(
        {"version": "false", "entries": [ENT]}), encoding="utf-8")
    assert ng._load_owner_allowlist_uncached(str(p)) == (set(), [])
    p.write_text(json.dumps(
        {"version": 1, "entries": [ENT, ENT, {**ENT, "label": "dup"}]}),
        encoding="utf-8")
    hosts, entries = ng._load_owner_allowlist_uncached(str(p))
    assert hosts == {"api.example.com"} and len(entries) == 1
    p.write_bytes(b"\xff\xfe{}")
    assert ng._load_owner_allowlist_uncached(str(p)) == (set(), [])
    assert ng._load_owner_allowlist_uncached({"s": "secret"}) == (set(), [])
    p.write_text(json.dumps(
        {"version": True, "entries": [ENT]}), encoding="utf-8")
    assert ng._load_owner_allowlist_uncached(str(p)) == (set(), [])


def test_admin_save_principal_judged(tmp_path, monkeypatch):
    from src.gateway import net_guard_admin as adm

    target = tmp_path / "allow.json"
    monkeypatch.setenv("JARVIS_NET_GUARD_ALLOWLIST_FILE", str(target))
    adm._save([dict(ENT, expires_at=None)], {"s": "secret-value"})
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert "secret-value" not in json.dumps(payload)
    assert payload["updated_by"] == ""
