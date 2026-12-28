"""integration-check-c: connect_apps residual exact/secret guards."""
import json

from src.common import integration_value as iv
from src.integrations import connect_apps as ca

SECRET = "sk-proj-" + "A" * 40


class EvilStr(str):
    def strip(self):
        return SECRET


class EvilEq(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


class EvilList(list):
    def __iter__(self):
        return iter([SECRET])


def test_value_exact_and_secret():
    assert iv.adapter_name_or_none(EvilStr("x")) is None
    assert iv.adapter_name_or_none(SECRET) is None
    assert iv.connection_status(EvilEq("banana")) == "invalid"
    assert iv.string_list_or_none(EvilList(["a"])) is None
    assert iv.string_list_or_none([EvilStr("a")]) is None
    assert iv.string_list_or_none([SECRET]) is None
    assert iv.stored_string_list('["a","a"]') == ["a"]
    assert iv.stored_string_list('["' + SECRET + '"]') == []
    assert iv.status_count(True) == 0
    assert iv.credential_or_none(EvilStr("k")) is None
    assert iv.display_text_or(SECRET, "fb") == "fb"


def test_material_strict():
    assert SECRET not in ca._material_from_stored(
        json.dumps({"access_token": {"x": SECRET}}))
    dup = '{"access_token":"good","access_token":"' + SECRET + '"}'
    assert ca._material_from_stored(dup) == dup  # dup rejected, raw kept
    assert ca._material_from_stored(
        json.dumps({"access_token": "tok"})) == "tok"
    assert ca._material_from_stored({"x": 1}) == ""


def test_upstream_ok_exact(monkeypatch):
    class Resp:
        status = 200
        body = b'{"ok":"false"}'

        def read(self, n):
            return self.body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

    monkeypatch.setattr(ca, "credential_safe_urlopen",
                        lambda req, timeout=8: Resp())
    assert ca.verify_api_key_upstream("slack", "k") is not True
    Resp.body = b'{"ok":false,"ok":true}'
    assert ca.verify_api_key_upstream("slack", "k") is not True
    Resp.body = b'{"ok":true}'
    assert ca.verify_api_key_upstream("slack", "k") is True
    assert ca.verify_api_key_upstream(EvilStr("slack"), "k") is None
    assert ca.verify_api_key_upstream("slack", {"k": 1}) is None


def test_out_judged():
    row = {
        "account_id": "a1", "service_id": "notion", "label": SECRET,
        "owner_principal": SECRET, "status": "banana",
        "auth_method": SECRET, "credential_ref": SECRET,
        "scopes": '["read","' + SECRET + '"]', "space_id": SECRET,
        "company_id": None, "generation": "x", "created_at": "x",
        "updated_at": None, "connected_at": None, "last_used_at": None,
        "last_health_at": None, "health_detail": SECRET,
        "revoked_at": None,
    }
    out = ca.ConnectAppsService._out(row)
    assert out["status"] == "invalid" and out["verified"] is False
    assert SECRET not in json.dumps(out)
    assert out["scopes"] == ["read"]
    row["scopes"] = "not-json"
    assert ca.ConnectAppsService._out(row)["scopes"] == []
    row["scopes"] = '"read"'
    assert ca.ConnectAppsService._out(row)["scopes"] == []


def test_create_and_connect_judged(tmp_path):
    from src.integrations.connection_center import ConnectionCenter
    center = ConnectionCenter(str(tmp_path / "c.db"))
    svc = ca.ConnectAppsService(
        center, upstream_verifier=lambda s, k: "false")
    for bad in ({"x": 1}, SECRET, EvilStr("notion")):
        try:
            svc.create_account(bad)
            raise AssertionError(bad)
        except (ValueError, TypeError):
            pass
    acct = svc.create_account("notion", label="n1",
                              owner_principal="owner1")
    # verifier returning "false" string must not read connected
    out = svc.connect_api_key(acct["account_id"], api_key="key123")
    assert out["status"] == "saved_unverified"
    # validator returning "false" must not read connected either
    acct2 = svc.create_account("notion", label="n2",
                               owner_principal="owner1")
    out2 = svc.connect_api_key(acct2["account_id"], api_key="key456",
                               validator=lambda k: "false")
    assert out2["status"] != "connected"
    # container key rejected, secret scopes rejected
    for kw in ({"api_key": {"x": SECRET}},
               {"api_key": "k", "scopes": [SECRET]},
               {"api_key": "k", "scopes": "read"}):
        try:
            svc.connect_api_key(acct2["account_id"], **kw)
            raise AssertionError(kw)
        except (ValueError, TypeError):
            pass
    # is_root false-string does not widen visibility
    assert svc.get_account(acct["account_id"],
                           owner_principal="other",
                           is_root="false") is None
