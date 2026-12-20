"""Dual-engine governance dispatch core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import random
import re
import shutil

import pytest


def _oneshot():
    from src.dual_engine.governance_dispatch import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.governance_dispatch as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_dispatch_levels(ts_core):
    from src.ai.governance_control import classify_dispatch

    sensitive = classify_dispatch("sensitive")
    assert sensitive["channel"] == "trusted_local_only"
    assert sensitive["model_policy"] == "local_ollama_only"
    assert sensitive["cloud_fallback"] is False
    assert sensitive["credentials_in_context"] is False
    assert classify_dispatch("public")["cloud_fallback"] is True
    assert classify_dispatch("???")["level"] == "internal"
    assert classify_dispatch(None)["level"] == "internal"
    assert classify_dispatch("  SENSITIVE ")["level"] == "sensitive"


def test_tool_categories_and_whitelist_default(ts_core, tmp_path):
    from src.ai.governance_control import (
        GovernanceControl,
        is_high_risk_tool,
        tool_category,
    )

    assert tool_category("send_email") == "external_send"
    assert tool_category("delete_file") == "file_delete"
    assert tool_category("computer_click") == "computer_control"
    assert tool_category("read_file") == "general"
    assert is_high_risk_tool("publish_post") is True
    assert is_high_risk_tool("read_file") is False
    ctl = GovernanceControl(tmp_path / "gov.json", audit_fn=lambda *a, **k: None)
    assert ctl.is_tool_allowed("bot-a", "read_file") is True
    assert ctl.is_tool_allowed("bot-a", "send_email") is False
    out = ctl.grant_tool("bot-a", "send_email", actor="owner", owner=True)
    assert "send_email" in out["tools"]
    assert ctl.is_tool_allowed("bot-a", "send_email") is True


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    import src.dual_engine.governance_dispatch as contract
    from src.ai.governance_control import (
        GovernanceControl,
        GovernanceError,
        classify_dispatch,
        is_high_risk_tool,
        tool_category,
    )

    class _Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(GovernanceError):
        classify_dispatch("public")
    with pytest.raises(GovernanceError):
        tool_category("read_file")
    with pytest.raises(GovernanceError):
        is_high_risk_tool("read_file")
    ctl = GovernanceControl(tmp_path / "gov.json", audit_fn=lambda *a, **k: None)
    # Default whitelist surface denies; explicit grant is refused
    # before any mutation (no half-granted whitelist).
    assert ctl.is_tool_allowed("bot-a", "read_file") is False
    with pytest.raises(GovernanceError):
        ctl.grant_tool("bot-a", "read_file", actor="owner", owner=True)
    assert ctl.list_whitelist("bot-a")["explicit"] is False


def test_explicit_whitelist_never_calls_core(monkeypatch, tmp_path):
    import src.dual_engine.governance_dispatch as contract
    from src.ai.governance_control import GovernanceControl

    ctl = GovernanceControl(tmp_path / "gov.json", audit_fn=lambda *a, **k: None)
    state = ctl._load()
    state["tool_whitelists"] = {"bot-a": ["send_email"]}
    ctl._save(state)

    def boom():
        raise AssertionError("core must not be called for explicit list")

    monkeypatch.setattr(contract, "default_client", boom)
    assert ctl.is_tool_allowed("bot-a", "send_email") is True
    assert ctl.is_tool_allowed("bot-a", "read_file") is False


def test_mirrors_match_core(ts_core):
    from src.ai.governance_control import (
        DATA_LEVELS,
        HIGH_RISK_CATEGORIES,
        classify_dispatch,
        tool_category,
    )

    assert {classify_dispatch(lvl)["level"] for lvl in DATA_LEVELS} == set(
        DATA_LEVELS)
    judged = {
        tool_category(name)
        for name in ("send_x", "delete_x", "computer_x")
    }
    assert judged == set(HIGH_RISK_CATEGORIES)


# --- differential vs the deleted Python judgement (2000 cases) ---

_OLD_RULES = (
    ("external_send", re.compile(
        r"(send|publish|post|forward|email|message|notify|webhook)", re.I)),
    ("file_delete", re.compile(
        r"(delete|remove|unlink|rmdir|trash|purge)", re.I)),
    ("computer_control", re.compile(
        r"(computer|desktop|mouse|keyboard|click|type_text|screenshot"
        r"|host_command|shell|exec|gui)", re.I)),
)


def _old_classify(level):
    lvl = str(level or "internal").strip().lower()
    if lvl not in ("public", "internal", "sensitive"):
        lvl = "internal"
    if lvl == "sensitive":
        return {"level": lvl, "channel": "trusted_local_only",
                "model_policy": "local_ollama_only",
                "cloud_fallback": False, "credentials_in_context": False}
    if lvl == "public":
        return {"level": lvl, "channel": "any",
                "model_policy": "any_routed_model",
                "cloud_fallback": True, "credentials_in_context": False}
    return {"level": lvl, "channel": "trusted",
            "model_policy": "routed_model",
            "cloud_fallback": True, "credentials_in_context": False}


def _old_category(name):
    for category, pattern in _OLD_RULES:
        if pattern.search(str(name or "")):
            return category
    return "general"


def test_differential_2000_cases():
    """2000-case differential vs the deleted Python judgement, one
    node process importing the TS core dispatch directly."""
    import json
    import subprocess
    from pathlib import Path

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    rng = random.Random(20261220)
    levels = ["public", "internal", "sensitive", "PUBLIC", " Sensitive ",
              "", None, "???", "confidential", "interna"]
    words = ["send", "delete", "computer", "read", "email", "shell",
             "publish", "purge", "click", "query", "exec", "message",
             "trash", "gui", "list", "forward", "rmdir", "notify"]
    cases = []
    for i in range(2000):
        if i % 2 == 0:
            cases.append({"method": "classify_dispatch",
                          "params": {"level": rng.choice(levels)}})
        else:
            name = "_".join(rng.choice(words)
                            for _ in range(rng.randint(1, 3)))
            cases.append({"method": "tool_category",
                          "params": {"tool_name": name}})
    core = (Path(__file__).resolve().parent.parent
            / "sidecar" / "src" / "governance-dispatch.ts")
    script = (
        "import { dispatchGovernanceDispatch } from "
        + json.dumps(core.as_uri()) + ";\n"
        "let data = ''; process.stdin.on('data', (c) => data += c);\n"
        "process.stdin.on('end', () => {\n"
        "  const cases = JSON.parse(data);\n"
        "  const out = cases.map((c) => dispatchGovernanceDispatch({"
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
    want = [
        _old_classify(c["params"]["level"])
        if c["method"] == "classify_dispatch"
        else {"category": _old_category(c["params"]["tool_name"]),
              "high_risk": _old_category(c["params"]["tool_name"])
              in ("external_send", "file_delete", "computer_control")}
        for c in cases
    ]
    assert got == want
