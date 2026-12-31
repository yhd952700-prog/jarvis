"""Dual-engine retention policy core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import random
import shutil
import time

import pytest


def _oneshot():
    from src.dual_engine.retention_policy import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.retention_policy as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _meta(record_class="DERIVATIVE", state="ACTIVE", age_days=10, held=False):
    from src.kernels.retention import (
        LifecycleMetadata,
        LifecycleState,
        RecordClass,
    )

    meta = LifecycleMetadata(
        record_id="r1",
        record_class=RecordClass(record_class),
        state=LifecycleState(state),
        created_at=time.time() - age_days * 86400.0,
    )
    if held:
        meta.legal_hold_ids.append("hold-1")
    return meta


def test_policies_judge_through_ts_core(ts_core):
    from src.kernels.retention import (
        ArchiveOnlyPolicy,
        ConfigurableRetentionPolicy,
        LifecycleState,
        NoDeletePolicy,
        RetentionConfig,
        RetentionMode,
    )

    now = time.time()
    cfg = RetentionConfig(mode=RetentionMode.NO_DELETE)
    assert NoDeletePolicy().decide(_meta(), cfg, now).action == "keep"
    held = NoDeletePolicy().decide(_meta(held=True), cfg, now)
    assert held.action == "blocked_by_hold"
    assert held.next_state is LifecycleState.HELD

    cfg = RetentionConfig(mode=RetentionMode.ARCHIVE_ONLY)
    archived = ArchiveOnlyPolicy().decide(_meta(), cfg, now)
    assert archived.action == "archive"
    # Configurable hold wording wins over archive-only dispatch.
    held = ConfigurableRetentionPolicy().decide(_meta(held=True), cfg, now)
    assert held.rationale == "active legal hold suspends all action"

    cfg = RetentionConfig(
        mode=RetentionMode.DELETE_AFTER_DAYS, delete_after_days=1)
    original = ConfigurableRetentionPolicy().decide(
        _meta("IMMUTABLE_ORIGINAL", age_days=999), cfg, now)
    assert original.action == "keep"
    assert original.next_state is LifecycleState.ACTIVE
    purged = ConfigurableRetentionPolicy().decide(_meta(), cfg, now)
    assert purged.action == "delete_derivative"
    assert purged.deletable_target is True


def test_core_unavailable_fails_closed_keep(monkeypatch):
    import src.dual_engine.retention_policy as contract
    from src.kernels.retention import (
        ConfigurableRetentionPolicy,
        LifecycleState,
        RetentionConfig,
        RetentionMode,
    )

    class _Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    cfg = RetentionConfig(
        mode=RetentionMode.DELETE_AFTER_DAYS, delete_after_days=1)
    decision = ConfigurableRetentionPolicy().decide(
        _meta(age_days=999), cfg, time.time())
    assert decision.action == "keep"
    assert "core_unavailable" in decision.rationale
    assert decision.next_state is LifecycleState.ACTIVE
    assert decision.deletable_target is False


def test_space_claim_refused(ts_core):
    from src.dual_engine.retention_policy import (
        GLOBAL_SPACE,
        RetentionPolicyRefusalError,
    )

    with pytest.raises(RetentionPolicyRefusalError):
        ts_core.call("decide", GLOBAL_SPACE, {
            "policy_kind": "no_delete",
            "under_hold": False,
            "state": "ACTIVE",
            "mode": "NO_DELETE",
            "record_class": "DERIVATIVE",
            "age_days": 1,
            "delete_after_days": None,
            "retention_policy_space_id": "other-space",
        })


def test_no_python_judgement_left():
    from pathlib import Path

    source = (Path(__file__).resolve().parent.parent
              / "src" / "kernels" / "retention" / "policy.py").read_text(
                  encoding="utf-8")
    for needle in ("suspends all action", "suspends archival",
                   "never touches IMMUTABLE_ORIGINAL",
                   "derivative past", "unknown mode"):
        assert needle not in source, needle


# --- differential vs the deleted Python judgement (2000 cases) ---

def _old_decide(p):
    def v(action, rationale, next_state, deletable=False):
        return {"action": action, "rationale": rationale,
                "next_state": next_state, "deletable_target": deletable}

    def no_delete():
        if p["under_hold"]:
            return v("blocked_by_hold",
                     "active legal hold suspends all action", "HELD")
        return v("keep",
                 "NO_DELETE policy: originals and derivatives retained",
                 p["state"])

    def archive_only():
        if p["under_hold"]:
            return v("blocked_by_hold",
                     "active legal hold suspends archival", "HELD")
        if p["state"] == "ACTIVE":
            return v("archive",
                     "ARCHIVE_ONLY: copy to cold storage, retain original",
                     "ARCHIVED")
        return v("keep", "already archived / retained", p["state"])

    def configurable():
        if p["under_hold"]:
            return v("blocked_by_hold",
                     "active legal hold suspends all action", "HELD")
        if p["mode"] == "NO_DELETE":
            return no_delete()
        if p["mode"] == "ARCHIVE_ONLY":
            return archive_only()
        if p["mode"] == "DELETE_AFTER_DAYS":
            if p["record_class"] == "IMMUTABLE_ORIGINAL":
                return v("keep",
                         "DELETE_AFTER_DAYS never touches "
                         "IMMUTABLE_ORIGINAL", "ACTIVE")
            days = p["delete_after_days"]
            if days and p["age_days"] >= days:
                return v("delete_derivative",
                         f"derivative past {days}d horizon",
                         "PURGED", True)
            return v("keep", f"within {days}d retention horizon",
                     p["state"])
        return v("keep", "unknown mode -> keep", p["state"])

    return {"no_delete": no_delete, "archive_only": archive_only,
            "configurable": configurable}[p["policy_kind"]]()


def test_differential_2000_cases():
    """2000-case differential vs the deleted Python judgement, one
    node process importing the TS core dispatch directly."""
    import json
    import subprocess
    from pathlib import Path

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    rng = random.Random(20261220)
    cases = []
    for _ in range(2000):
        cases.append({"method": "decide", "params": {
            "policy_kind": rng.choice(
                ["no_delete", "archive_only", "configurable"]),
            "under_hold": rng.random() < 0.3,
            "state": rng.choice(
                ["ACTIVE", "ARCHIVED", "HELD", "EXPIRED", "PURGED",
                 "BOGUS"]),
            "mode": rng.choice(
                ["NO_DELETE", "ARCHIVE_ONLY", "DELETE_AFTER_DAYS",
                 "SHRED", ""]),
            "record_class": rng.choice(
                ["IMMUTABLE_ORIGINAL", "DERIVATIVE", "BOGUS"]),
            "age_days": rng.choice(
                [-5.0, 0.0, 0.5, 1.0, 29.9, 30.0, 365.0, 9999.0,
                 rng.uniform(-10, 1000)]),
            "delete_after_days": rng.choice(
                [None, 0, 1, 30, 365, -1]),
        }})
    core = (Path(__file__).resolve().parent.parent
            / "sidecar" / "src" / "retention-policy.ts")
    script = (
        "import { dispatchRetentionPolicy } from "
        + json.dumps(core.as_uri()) + ";\n"
        "let data = ''; process.stdin.on('data', (c) => data += c);\n"
        "process.stdin.on('end', () => {\n"
        "  const cases = JSON.parse(data);\n"
        "  const out = cases.map((c) => dispatchRetentionPolicy({"
        "space_id: 'global_legacy', method: c.method, params: c.params}));\n"
        "  process.stdout.write(JSON.stringify(out));\n"
        "});\n"
    )
    proc = subprocess.run(
        [os.environ.get("JARVIS_NODE_BIN") or "node",
         "--input-type=module", "-e", script],
        input=json.dumps(cases), capture_output=True, text=True,
        timeout=120)
    assert proc.returncode == 0, proc.stderr
    got = json.loads(proc.stdout)
    want = [_old_decide(c["params"]) for c in cases]
    assert got == want
