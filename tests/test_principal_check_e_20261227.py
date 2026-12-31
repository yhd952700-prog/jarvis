"""principal-check-e guards (2026-12-27): principal authority
evil-subclass shapes + skill-binding actor + deletion-proof
actor/principal/space judgement.

Probe-proven defects: evil str subclass strip/casefold hooks
crash principal_or_none/normalize/reserved/or_empty/list and
throw secret-bearing errors; evil list __iter__ likewise;
deletion proof container actor secret repr lands in the signed
receipt and audit actor, role:admin principal accepted,
container space repr rides, human: spelling unnormalised,
newline principal accepted.
"""
from src.common.principal_names import (
    is_reserved_role_principal,
    normalize_principal,
    principal_or_none,
    principals_list_or_none,
    principals_or_empty,
)


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("SECRET-strip")

    def casefold(self):
        raise RuntimeError("SECRET-casefold")

    def startswith(self, *a):
        raise RuntimeError("SECRET-startswith")


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("SECRET-iter")


def test_authority_evil_subclass_hooks_never_run():
    assert principal_or_none(EvilStr(" human:alice ")) == "alice"
    assert normalize_principal(EvilStr(" human:alice ")) == "alice"
    assert is_reserved_role_principal(EvilStr(" Role:Admin ")) is True
    assert is_reserved_role_principal(EvilStr("alice")) is False
    assert principals_or_empty([EvilStr("alice")]) == frozenset({"alice"})
    assert principals_or_empty(EvilList(["alice", "bob"])) == frozenset(
        {"alice", "bob"})
    assert principals_list_or_none([EvilStr("alice")]) == ["alice"]
    assert principals_list_or_none(EvilList(["alice"])) == ["alice"]
    # Garbage iterable hooks fail closed, never throw secret.
    def bad_gen():
        raise RuntimeError("SECRET-gen")
        yield "alice"  # pragma: no cover

    assert principals_or_empty(bad_gen()) == frozenset()


def test_skill_binding_actor_judged(tmp_path, monkeypatch):
    import src.gateway.skill_bindings as sb

    def fake_judge(params):
        if params["phase"] == "bind_gate":
            return {
                "employee_id_keep": min(params["employee_id_length"], 128),
                "actor_keep": min(params["actor_length"], 120),
                "actor_unknown": params["actor_length"] == 0,
            }
        return {"index": -1}

    monkeypatch.setattr(sb, "_judge", fake_judge)
    monkeypatch.setattr(
        sb, "_clean_name",
        lambda value, label, limit: str(value).strip()[:limit])
    store = sb.SkillBindingStore(str(tmp_path / "b.json"))
    row = store.bind(skill_id="s1", employee="emp",
                     actor={"api_key": "SECRET"})
    assert row["created_by"] == "unknown"
    row = store.bind(skill_id="s2", employee="emp", actor="role:admin")
    assert row["created_by"] == "unknown"
    row = store.bind(skill_id="s3", employee="emp",
                     actor=" human:alice ")
    assert row["created_by"] == "alice"
    row = store.bind(skill_id="s4", employee="emp", actor="alice\nbob")
    assert row["created_by"] == "unknown"
    row = store.bind(skill_id="s5", employee="emp", actor=EvilStr("carol"))
    assert row["created_by"] == "carol"


def test_deletion_proof_principal_shapes(monkeypatch):
    import src.reliability.deletion_proof as dp

    monkeypatch.setattr(
        dp, "_tier_verdict",
        lambda residual: {"tier": "residual_unknown",
                          "irrecoverable_claim": False})
    calls = []

    def fake_log(*a, **k):
        calls.append((a, k))
        return {"ok": True}

    r = dp.issue_deletion_proof(
        source="test", actor={"api_key": "SECRET"},
        counts={"memories": 1}, principal="role:admin",
        space_id={"x": "SECRET"}, audit_log=fake_log)
    assert r["actor"] == ""
    assert r["principal"] == ""
    assert r["space_id"] == ""
    assert "SECRET" not in str(r)
    assert calls[0][0][1] == "owner"
    r = dp.issue_deletion_proof(
        source="test", actor=" human:alice ", counts={"memories": 1},
        principal="alice\nbob", space_id=" space-1 ",
        audit_log=fake_log)
    assert r["actor"] == "alice"
    assert r["principal"] == ""
    assert r["space_id"] == " space-1 "
