"""device-check-d guards: reserved/alias device identity,
namespace/shadow identity faces, split secret, weak relay
secret, audit sensitive synonyms/shadow keys, -0.0."""
import math

from src.common import device_value as dv
from src.common.pairing_value import clean_public_device, device_id_or_none

SPLIT = "s.k-" + "A" * 24


def test_device_id_reserved_alias_punct_refused():
    for bad in ("null", "NULL", "none", "undefined",
                "global_legacy", "__unassigned__", "COM1",
                "LPT9", "----", "____"):
        assert device_id_or_none(bad) is None, bad
    for good in ("dev-1234", "relay1", "cafe-dev", "console",
                 "auxiliary", "mary-ann"):
        assert device_id_or_none(good) == good, good


def test_identity_faces_refuse_namespace_shadow():
    for bad in ("agent:alice", "human/alice", "null", "CON",
                "con.txt", "alice.", "a/b", "../alice",
                "\ue000alice", "alice\u0378", "a\u20dd", SPLIT):
        assert dv.clean_id_list([bad]) == [], bad
        assert dv.principal_or_empty(bad) == "", bad
    assert dv.clean_id_list(["alice", "ALICE", "ａｌｉｃｅ"]) == ["alice"]
    assert dv.clean_id_list(["café", "中文设备"]) == ["café", "中文设备"]
    assert dv.principal_or_empty("alice smith") == "alice smith"
    rows = dv.judged_bindings([
        {"agent_id": "agent:alice", "space_id": "s1",
         "bound_by": "owner"},
        {"agent_id": "alice", "space_id": "null",
         "bound_by": "CON"},
        {"agent_id": "ALICE", "space_id": "s2",
         "bound_by": "bob"},
    ])
    assert rows == [{"agent_id": "alice", "space_id": "",
                     "bound_at": None, "bound_by": ""}]


def test_shadow_glyph_split_secret_text_faces():
    assert dv.entity_text("\ue000alice") == ""
    assert dv.entity_text(SPLIT) == ""
    assert dv.entity_text("café") == "café"
    assert dv.pair_code_or_none("\ue000123456") is None
    assert dv.pair_code_or_none("123456") == "123456"
    assert dv.snapshot_urls(
        ["javascript:alert(1)", SPLIT,
         "https://example.com", "http://192.168.1.2:8080"]
    ) == ["https://example.com", "http://192.168.1.2:8080"]
    assert dv.secret_hash_or_none("\ue000" * 64) is None
    assert dv.secret_hash_or_none("a" * 64) == "a" * 64
    row = clean_public_device({
        "device_id": "null", "relay_device_id": "COM1",
        "name": SPLIT, "principal": "alice",
        "source": "agent:pairing",
        "employee_bindings": [{"agent_id": "agent:alice"}],
    })
    assert row["device_id"] == "" and row["relay_device_id"] is None
    assert row["name"] == "" and row["employee_bindings"] == []
    good = clean_public_device({
        "device_id": "dev-1234", "name": "手机",
        "principal": "alice",
        "employee_bindings": [{"agent_id": "alice",
                               "space_id": "s1"}],
    })
    assert good["device_id"] == "dev-1234"
    assert good["employee_bindings"][0]["agent_id"] == "alice"


def test_audit_sensitive_shadow_negzero():
    out = dv.audit_details({
        "ok": 1, "ｏｋ": 2, "pwd": "x", "cvv": "123",
        "authorization": "Bearer abc", "signature": "abc",
        "csrf": "abc", "author": "alice", "count": -0.0,
        "ratio": 1e308, "note": SPLIT,
    })
    assert out == {"ok": 1, "author": "alice", "count": 0.0}
    assert math.copysign(1, out["count"]) == 1
    assert dv.expires_in_or_zero(-0.0) == 0
    assert math.copysign(1, dv.expires_in_or_zero(-0.0)) == 1
    assert math.copysign(1, dv.trust_score_or_none(-0.0)) == 1


def test_relay_secret_weak_refused():
    for bad in ("a" * 43, "abcd" * 11, "0123456789" * 5,
                "\ue000" * 43,
                "passwordpasswordpasswordpassword1234"):
        assert dv.relay_secret_or_none(bad) is None, bad[:8]
    strong = "kX9_mQ2vR8tYwZ4pL7nB3sD6fG1hJ5aC0eU" + "iO"
    assert dv.relay_secret_or_none(strong) == strong
