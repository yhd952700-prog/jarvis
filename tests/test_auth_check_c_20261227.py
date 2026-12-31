"""Auth check c guards: auth_value exact/secret residual shapes."""
from src.common.auth_value import (
    api_key_scopes_or_none, auth_algorithm_or_none, auth_claims_or_none,
    auth_count_or_none, auth_event_type_or_none, auth_password_or_none,
    auth_scopes_or_none, auth_secret_or_none, auth_token_or_none,
    auth_ttl_or_none, auth_window_or_none, judged_payload_or_none)

SECRET = "sk-" + "A" * 40


class EvilStr(str):
    def strip(self, *a):
        return SECRET


class EvilEq(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("HS256")


class EvilFloat(float):
    def __float__(self):
        return 99999999.0


class EvilInt(int):
    def __le__(self, other):
        return True

    def __ge__(self, other):
        return True


class EvilList(list):
    def __iter__(self):
        return iter(["admin"])

    def __len__(self):
        return 1


class EvilDict(dict):
    def get(self, key, default=None):
        return {"sub": "admin", "type": "access"}.get(key, default)


def test_algorithm_secret_token_password_exact():
    assert auth_algorithm_or_none("HS256") == "HS256"
    assert auth_algorithm_or_none(EvilEq("none")) is None
    assert auth_algorithm_or_none(EvilStr("HS256")) is None
    assert auth_secret_or_none("s" * 32) == "s" * 32
    assert auth_secret_or_none(EvilStr("x")) is None
    long_evil = type("S", (str,), {"__len__": lambda s: 1})("x" * 9000)
    assert auth_secret_or_none(long_evil) is None
    assert auth_token_or_none("abc.def") == "abc.def"
    assert auth_token_or_none(EvilStr("abc")) is None
    assert auth_password_or_none("pw") == "pw"
    assert auth_password_or_none(EvilStr("pw")) is None
    long_pw = type("S", (str,), {"__len__": lambda s: 1})("x" * 5000)
    assert auth_password_or_none(long_pw) is None


def test_numeric_exact_and_caps_judged():
    assert auth_ttl_or_none(3600, 86400) == 3600.0
    assert auth_ttl_or_none(EvilFloat(1), 3600) is None
    assert auth_ttl_or_none(10, EvilInt(5)) is None
    assert auth_ttl_or_none(10 ** 400, 3600) is None
    assert auth_window_or_none(60) == 60.0
    assert auth_window_or_none(EvilFloat(1)) is None
    assert auth_count_or_none(5, 10) == 5
    assert auth_count_or_none(EvilInt(10 ** 9), 10) is None
    assert auth_count_or_none(10, EvilInt(5)) is None
    assert auth_count_or_none(10, 5, minimum=EvilInt(0)) is None


def test_scopes_and_event_exact():
    assert auth_scopes_or_none(["read"]) == ["read"]
    assert auth_scopes_or_none(EvilList()) is None
    assert auth_scopes_or_none((EvilStr("read"),)) is None
    assert auth_event_type_or_none("login") == "login"
    assert auth_event_type_or_none(EvilStr("login")) is None
    assert auth_event_type_or_none(SECRET) is None


def test_payload_exact_no_secret_riding():
    ok = judged_payload_or_none(
        {"sub": "alice", "type": "access", "team": "blue",
         "scopes": ["read"], "exp": 2000000000})
    assert ok["sub"] == "alice" and ok["team"] == "blue"
    assert judged_payload_or_none(EvilDict()) is None
    assert judged_payload_or_none(
        {"sub": "alice", "type": EvilEq("refresh")}) is None
    cleaned = judged_payload_or_none(
        {"sub": "alice", "type": "access", "note": SECRET,
         "api_key": SECRET, "nested": {"token": SECRET, "ok": 1}})
    # secret-shaped extra value: whole payload refused, never rides
    assert cleaned is None
    dropped = judged_payload_or_none(
        {"sub": "alice", "type": "access", "api_key": "x",
         "nested": {"token": "y", "ok": 1}})
    assert dropped == {"sub": "alice", "type": "access",
                       "nested": {"ok": 1}}
    assert judged_payload_or_none(
        {"sub": "alice", "type": "access", "aud": ["api"]})["aud"] == ["api"]
    assert judged_payload_or_none(
        {"sub": "alice", "type": "access", "aud": {"x": 1}}) is None
    assert judged_payload_or_none(
        {"sub": "alice", "type": "access", "iss": ["x"]}) is None


def test_claims_reserved_case_and_allowed_exact():
    claims = auth_claims_or_none({"Sub": "admin", "EXP": 9999999999,
                                  "team": "blue"})
    assert claims == {"team": "blue"}
    assert api_key_scopes_or_none(["read"], {"read", "admin"}) == ["read"]
    evil_allowed = type("A", (), {"__contains__": lambda s, x: True})()
    assert api_key_scopes_or_none(["superuser"], evil_allowed) is None
    assert api_key_scopes_or_none(["read"], [EvilEq("read")]) is None
