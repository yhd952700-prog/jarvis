"""Grant check d 20261227 guards: exact shapes, whitelist stored
tamper, duplicate-key state flip, export grant time/scope shapes."""
import json
import os

os.environ.setdefault("AUDIT_DB_PATH", "/tmp/grant-check-d-audit.db")


class EvilEq:
    def __eq__(self, other):
        return True
    __hash__ = object.__hash__


class EvilStr(str):
    def strip(self):
        return "sk-secret-1234567890"

    def isdigit(self):
        return True


class EvilList(list):
    def __len__(self):
        return 1

    def __iter__(self):
        return iter([f"id{i}" for i in range(5000)])


def test_grant_value_exact_shapes():
    from src.common import grant_value as gv

    assert gv.actor_or_none(EvilEq()) is None
    assert gv.grant_reason_or_none(EvilEq()) is None
    assert gv.actor_or_none("") == ""
    assert gv.grant_ids_or_none(EvilList()) is None
    assert gv.stored_grant_ids(EvilList()) == []
    assert gv.expires_seconds_or_none(type("F", (float,), {})(10)) is None
    assert gv.lease_grant_id_or_none(EvilStr("999")) is None
    assert gv.lease_grant_id_or_none("999") == 999
    evil_map = type("D", (dict,), {"get": lambda s, k, d=None: "x"})()
    assert gv.consent_map_or_empty(evil_map) == {}
    assert gv.consent_flag_or_none(True) is True


def test_governance_whitelist_stored_tamper(tmp_path):
    from src.ai.governance_control import GovernanceControl

    path = tmp_path / "gov.json"
    path.write_text(json.dumps({"tool_whitelists": {
        "bot1": ["shell", "sk-secret-1234567890", "x" * 5000, "a\nb"]
        + [f"t{i}" for i in range(5000)],
        "k" * 5000: ["shell"],
        "sk-secret-1234567890": ["shell"],
    }}), encoding="utf-8")
    gc = GovernanceControl(path, audit_fn=lambda *a, **k: None)
    tools = gc.list_whitelist("bot1")["tools"]
    assert "shell" in tools
    assert "sk-secret-1234567890" not in tools
    assert all(len(t) <= 256 and "\n" not in t for t in tools)
    assert len(tools) <= 1000
    assert gc.is_tool_allowed("bot1", "sk-secret-1234567890") is False
    assert gc.is_tool_allowed("k" * 5000, "shell") is False


def test_governance_duplicate_keys_fail_closed(tmp_path):
    from src.ai.governance_control import GovernanceControl

    path = tmp_path / "gov.json"
    path.write_text(
        '{"estop":{"active":true},"estop":{"active":false},'
        '"paused_all":true,"paused_all":false,'
        '"tool_whitelists":{"bot1":["shell"]}}', encoding="utf-8")
    gc = GovernanceControl(path, audit_fn=lambda *a, **k: None)
    assert gc.status()["estop"]["active"] is True
    assert gc.is_tool_allowed("bot1", "shell") is False


def test_governance_gov_key_exact():
    from src.common.governance_value import gov_key_or_empty, scope_level_or_none

    assert gov_key_or_empty(EvilStr("bot1")) == ""
    assert gov_key_or_empty("bot1") == "bot1"
    assert scope_level_or_none(EvilStr("l7")) is None
    assert scope_level_or_none("l7") == 7


def test_export_grant_shapes():
    from src.gateway import export_authorization as ea

    base = {"grant_id": "g1", "owner": "o1", "grantee": "u1",
            "scope_type": "knowledge_all", "document_id": "",
            "created_at": "2026-01-01T00:00:00+00:00",
            "expires_at": "", "revoked_at": "", "note": ""}
    assert ea._clean_grant(base) is not None
    assert ea._clean_grant({**base, "scope_type": EvilEq()}) is None
    assert ea._clean_grant({**base,
                            "created_at": "2999-01-01T00:00:00+00:00"}) is None
    assert ea._clean_grant({**base,
                            "expires_at": "2025-01-01T00:00:00+00:00"}) is None
    assert ea._is_active({"scope_type": EvilEq(), "expires_at": ""}) is False
    assert ea._is_active({"scope_type": "knowledge_all",
                          "created_at": "2999-01-01T00:00:00+00:00",
                          "expires_at": "2999-06-01T00:00:00+00:00"}) is False
    assert ea._is_active({"scope_type": "knowledge_all",
                          "expires_at": ["2999-01-01"]}) is False
    assert ea._is_active({"scope_type": "knowledge_all",
                          "expires_at": "2999-01-01T00:00:00+00:00"},
                         now=EvilEq()) is False
    # partial expiry-only face keeps its documented semantics
    assert ea._is_active({"expires_at": "2999-01-01T00:00:00+00:00"}) is True
