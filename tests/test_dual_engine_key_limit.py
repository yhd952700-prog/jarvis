"""Dual-engine key limit core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import random
import shutil

import pytest


def _oneshot():
    from src.dual_engine.key_limit import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.key_limit as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


class _Store:
    def __init__(self, limits):
        self._limits = limits
        self.status_writes = []

    def get(self, config_id):
        return self._limits

    def set_status(self, config_id, status, *, reason="", actor=""):
        self.status_writes.append((config_id, status, reason, actor))
        if self._limits is not None:
            self._limits = {**self._limits, "status": status}


def _limits(**over):
    base = {
        "config_id": "cfg-1",
        "allowed_models": ["stub-model"],
        "period_days": 30,
        "spend_cap": None,
        "status": "active",
        "status_reason": "",
        "updated_at": "",
        "updated_by": "",
    }
    base.update(over)
    return base


def test_active_in_scope_allows(ts_core):
    from src.ai.key_limits import evaluate_key

    assert evaluate_key("cfg-1", "stub-model", store=_Store(_limits())) is None


def test_revoked_blocks_without_ledger_read(ts_core, monkeypatch):
    import src.ai.key_limits as kl

    def boom(*a, **k):
        raise AssertionError("ledger must not be read for a revoked key")

    monkeypatch.setattr(kl, "key_spend", boom)
    block = kl.evaluate_key(
        "cfg-1", "other",
        store=_Store(_limits(status="revoked", spend_cap=1.0)))
    assert block["code"] == "KEY_REVOKED"


def test_out_of_scope_blocks(ts_core):
    from src.ai.key_limits import evaluate_key

    block = evaluate_key("cfg-1", "other", store=_Store(_limits()))
    assert block["code"] == "KEY_MODEL_OUT_OF_SCOPE"
    assert "other" in block["detail"]


def test_spend_at_cap_blocks_and_persists_transition(ts_core, monkeypatch):
    import src.ai.key_limits as kl

    monkeypatch.setattr(
        kl, "key_spend", lambda cid, days=None: {"cost": 1.0})
    store = _Store(_limits(spend_cap=0.5))
    block = kl.evaluate_key("cfg-1", "stub-model", store=store)
    assert block["code"] == "KEY_SPEND_LIMIT_EXCEEDED"
    assert "0.5000" in block["detail"]
    assert len(store.status_writes) == 1
    assert store.status_writes[0][1] == "limit_exceeded"
    # Second evaluation: already limit_exceeded, no new transition.
    block = kl.evaluate_key("cfg-1", "stub-model", store=store)
    assert block["code"] == "KEY_SPEND_LIMIT_EXCEEDED"
    assert len(store.status_writes) == 1


def test_unknown_cost_never_blocks(ts_core, monkeypatch):
    import src.ai.key_limits as kl

    monkeypatch.setattr(
        kl, "key_spend", lambda cid, days=None: {"cost": None})
    assert kl.evaluate_key(
        "cfg-1", "stub-model",
        store=_Store(_limits(spend_cap=0.5))) is None


def test_no_limit_row_never_calls_core(monkeypatch):
    import src.dual_engine.key_limit as contract
    from src.ai.key_limits import evaluate_key

    def boom():
        raise AssertionError("core must not be called without a limit row")

    monkeypatch.setattr(contract, "default_client", boom)
    assert evaluate_key("cfg-1", "stub-model", store=_Store(None)) is None
    assert evaluate_key("", "stub-model", store=_Store(_limits())) is None


def test_core_unavailable_blocks_key_with_limit_row(monkeypatch):
    import src.dual_engine.key_limit as contract
    from src.ai.key_limits import evaluate_key

    class _Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    block = evaluate_key("cfg-1", "stub-model", store=_Store(_limits()))
    assert block["code"] == "KEY_LIMIT_EVALUATION_UNAVAILABLE"


def _old_python_verdict(status, allowed, model, cap, cost):
    """Deleted Python judgement, transcribed for differential parity."""
    if status == "revoked":
        return "KEY_REVOKED"
    if allowed and model and model not in allowed:
        return "KEY_MODEL_OUT_OF_SCOPE"
    if cap is not None and cost is not None and float(cost) >= float(cap):
        return "KEY_SPEND_LIMIT_EXCEEDED"
    return None


def test_differential_2000_cases():
    """2000-case differential vs the deleted Python judgement, one
    node process importing the TS core dispatch directly."""
    import json
    import subprocess
    from pathlib import Path

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    rng = random.Random(20261220)
    models = ["stub-model", "other", "", "gpt-x", "claude-y"]
    cases = []
    for _ in range(2000):
        cases.append({
            "status": rng.choice(
                ["active", "revoked", "limit_exceeded", "active", "active"]),
            "allowed_models": rng.choice(
                [None, [], ["stub-model"], ["gpt-x", "claude-y"],
                 ["stub-model", "other"]]),
            "model": rng.choice(models),
            "spend_cap": rng.choice([None, 0.0, 0.5, 1.0, 10.0]),
            "cost": rng.choice(
                [None, 0.0, 0.49, 0.5, 1.0, 9.99, 10.0, 25.0]),
            "period_days": rng.choice([1, 7, 30, 366]),
        })
    core = (Path(__file__).resolve().parent.parent
            / "sidecar" / "src" / "key-limit.ts")
    script = (
        "import { dispatchKeyLimit } from "
        + json.dumps(core.as_uri()) + ";\n"
        "let data = ''; process.stdin.on('data', (c) => data += c);\n"
        "process.stdin.on('end', () => {\n"
        "  const cases = JSON.parse(data);\n"
        "  const out = cases.map((params) => {\n"
        "    let verdict = dispatchKeyLimit({space_id: 'global_legacy',"
        " method: 'evaluate', params});\n"
        "    if (verdict.status === 'need_spend') {\n"
        "      verdict = dispatchKeyLimit({space_id: 'global_legacy',"
        " method: 'evaluate', params});\n"
        "    }\n"
        "    return verdict.status === 'block' ? verdict.code : null;\n"
        "  });\n"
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
    want = [
        _old_python_verdict(
            c["status"], c["allowed_models"], c["model"],
            c["spend_cap"], c["cost"])
        for c in cases
    ]
    assert got == want
