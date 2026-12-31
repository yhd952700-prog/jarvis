"""identity-check-d 2026-12-27: startup backfill orchestration +
identity20 posture/session/hardware residual faces.

Probes (temp dirs only) proved: garbage step counts crashed
run_identity_backfills (startup), bare-string bots character-split,
step exception text (secret) echoed in the result, retention env
inf/huge accepted, bare-string retention sources character-split
with garbage dry_run deleting for real; NaN token age and container
space passed zero-trust, hardware-key register crashed on unhashable
ids / str()-ified label+fingerprint / silently resurrected a revoked
key, restore str()-ified container rows, SSO issuer with userinfo /
newline enabled, session registry accepted inf timeouts + NaN clock
(never expires), restore kept inf/bool timestamps and container
subjects, anomaly alerts counted bool timestamps, evil dict
subclasses crashed posture faces leaking the secret.
"""
import pytest

from src.security import identity20 as id20
from src.workbench.identity_startup import (
    backfill_backup_retention_days,
    backfill_backup_retention_max_count,
    run_backfill_backup_retention,
    run_identity_backfills,
)

SECRET = "SECRETXYZ"


class _Emp:
    path = "/nonexistent/employees.json"

    def list_summaries(self):
        return []


class _Skill:
    path = "/nonexistent/skills.json"


def test_backfill_garbage_counts_and_rows_do_not_crash_startup():
    seen = {}

    class Ledger:
        def backfill_assignee_ids(self, bots, employees):
            seen["bots"] = bots
            seen["employees"] = employees
            return {"updated": "x", "filled": "abc"}

    result = run_identity_backfills(
        employee_store=_Emp(), skill_store=_Skill(), ledger=Ledger(),
        bots="alice", employees={"bob": 1})
    assert seen == {"bots": [], "employees": []}
    assert result["changed"] == 0

    class Ledger2:
        def backfill_assignee_ids(self, bots, employees):
            return {"updated": True}

    result = run_identity_backfills(
        employee_store=_Emp(), skill_store=_Skill(), ledger=Ledger2(),
        bots=[], employees=[])
    assert result["changed"] == 0


def test_backfill_step_error_never_echoes_exception_text():
    class Boom:
        def backfill_assignee_ids(self, bots, employees):
            raise RuntimeError(f"api_key={SECRET}")

    result = run_identity_backfills(
        employee_store=_Emp(), skill_store=_Skill(), ledger=Boom(),
        bots=[], employees=[])
    assert SECRET not in repr(result)
    assert result["steps"]["task_ledger"]["error"] == "RuntimeError"


def test_retention_env_and_sources_judged(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_BACKFILL_BACKUP_RETENTION_DAYS", "inf")
    assert backfill_backup_retention_days() == 90.0
    monkeypatch.setenv("JARVIS_BACKFILL_BACKUP_RETENTION_DAYS", "nan")
    assert backfill_backup_retention_days() == 90.0
    monkeypatch.setenv(
        "JARVIS_BACKFILL_BACKUP_RETENTION_MAX_COUNT", "999999999")
    assert backfill_backup_retention_max_count() <= 1000
    monkeypatch.delenv("JARVIS_BACKFILL_BACKUP_RETENTION_DAYS")
    monkeypatch.delenv("JARVIS_BACKFILL_BACKUP_RETENTION_MAX_COUNT")
    # Bare string is one source, garbage dry_run never deletes.
    result = run_backfill_backup_retention(
        str(tmp_path / "missing.json"), dry_run="false")
    assert result["scanned"] == 0 and result["dry_run"] is True


def test_zero_trust_nan_and_container_space_denied():
    good = {"authenticated": True, "space_id": "sp-a",
            "request_space_id": "sp-a", "token_age_seconds": 60,
            "permission_checked": True}
    assert id20.zero_trust_check(good)["allowed"] is True
    for bad in ({**good, "token_age_seconds": float("nan")},
                {**good, "token_age_seconds": float("inf")},
                {**good, "space_id": {"api_key": SECRET},
                 "request_space_id": {"api_key": SECRET}},
                {**good, "space_id": "sp-a\nsp-b",
                 "request_space_id": "sp-a\nsp-b"}):
        assert id20.zero_trust_check(bad)["allowed"] is False
    assert id20.zero_trust_check(
        good, max_token_age_seconds=float("nan"))["allowed"] is False


def test_hardware_key_judged_and_revoked_never_resurrects():
    reg = id20.HardwareKeyRegistry()
    with pytest.raises(ValueError):
        reg.register({"api_key": SECRET}, "c1", "ab" * 32, "x")
    with pytest.raises(ValueError):
        reg.register("sp-a", ["c1"], "ab" * 32, "x")
    with pytest.raises(ValueError):
        reg.register("sp-a", "c1", 12345678901234567890123456789012, "x")
    with pytest.raises(ValueError):
        reg.register("sp-a", "c1", "ab" * 32, {"x": SECRET})
    reg.register("sp-a", "c1", "ab" * 32, "yubikey")
    assert reg.revoke("sp-a", "c1") is True
    with pytest.raises(ValueError):
        reg.register("sp-a", "c1", "cd" * 32, "again")
    assert reg.list("sp-a") == []
    restored = id20.HardwareKeyRegistry.restore([
        {"space_id": {"api_key": SECRET}, "credential_id": 123,
         "public_key_fingerprint": "ab" * 32, "label": [SECRET]},
        {"space_id": "sp-a", "credential_id": "c2",
         "public_key_fingerprint": "cd" * 32, "label": "ok",
         "revoked": "false"},
    ])
    snap = restored.snapshot()
    assert SECRET not in repr(snap)
    assert [r["credential_id"] for r in snap] == ["c2"]
    assert snap[0]["revoked"] is False


def test_sso_issuer_judged():
    base = {"mode": "oidc_client", "hughes_approved": True,
            "client_id": "jarvis"}
    assert id20.sso_gate(
        {**base, "issuer": "https://idp.example.com"})["enabled"] is True
    for issuer in ("https://user:pass@idp.example.com",
                   "https://idp.example.com\nhttps://evil.example",
                   "https://", ["https://idp.example.com"],
                   "https://idp.example.com/" + "x" * 500):
        assert id20.sso_gate(
            {**base, "issuer": issuer})["enabled"] is False, issuer
    assert id20.sso_gate(
        {**base, "issuer": "https://idp.example.com",
         "client_id": {"x": SECRET}})["enabled"] is False


def test_session_registry_timeouts_and_clock_judged():
    reg = id20.SessionRegistry(idle_timeout_seconds=float("inf"),
                               absolute_timeout_seconds=float("nan"))
    sid = reg.create("sp-a", "owner", now=1000.0)
    assert reg.validate("sp-a", sid, now=1000.0 + 10**9) is False
    with pytest.raises(ValueError):
        reg.create({"api_key": SECRET}, "owner", now=1000.0)
    with pytest.raises(ValueError):
        reg.create("sp-a", ["owner"], now=1000.0)
    with pytest.raises(ValueError):
        reg.create("sp-a", "owner", now=float("nan"))
    reg2 = id20.SessionRegistry()
    sid2 = reg2.create("sp-a", "owner", now=1000.0)
    assert reg2.validate("sp-a", sid2, now=0.0) is False
    assert reg2.summary("sp-a")[0]["last_seen_at"] == 1000.0
    restored = id20.SessionRegistry.restore({
        "idle_timeout_seconds": True,
        "sessions": {
            "garbagehash": {"space_id": {"a": SECRET}, "subject": 123,
                            "created_at": float("inf"),
                            "last_seen_at": True},
            "ab" * 32: {"space_id": "sp-a", "subject": "owner",
                        "created_at": 1000.0, "last_seen_at": 1000.0,
                        "revoked": "false"},
        }})
    snap = restored.snapshot()
    assert SECRET not in repr(snap)
    assert list(snap["sessions"]) == ["ab" * 32]
    assert snap["sessions"]["ab" * 32]["revoked"] is False


def test_anomaly_and_evil_dict_faces_fail_closed():
    events = [{"kind": "login", "space_id": "sp-a", "ts": True,
               "success": False}] * 6
    assert id20.anomaly_login_alerts(events, space_id="sp-a") == []
    events = [
        {"kind": "login", "space_id": "sp-a", "ts": 1.0,
         "success": True, "device_id": {"x": SECRET}},
        {"kind": "login", "space_id": "sp-a", "ts": 2.0,
         "success": True, "device_id": "d2"},
    ]
    alerts = id20.anomaly_login_alerts(events, space_id="sp-a")
    assert SECRET not in repr(alerts)

    class Evil(dict):
        def __contains__(self, key):
            raise RuntimeError(SECRET)

        def get(self, key, default=None):
            raise RuntimeError(SECRET)

    for fn, key in ((id20.biometric_unlock_policy, "allowed"),
                    (id20.zero_trust_check, "allowed"),
                    (id20.sso_gate, "enabled"),
                    (id20.assess_mfa_posture, "ready"),
                    (id20.assess_session_policy, "ready")):
        assert fn(Evil())[key] is False
