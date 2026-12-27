"""bool-sweep: boolean judgement authority.

Defects: bool("false") is True on stored/config/safety surfaces
outside filter params -- host allowlist allow_shell, pump gate
allow, owner_approved/passed, plugin approved, audit verified,
CORS allow_credentials, budget enabled, channel/skill enabled,
env switches spelled != "0" (so "false" turned them ON).
"""
import ast
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_bool_authority():
    from src.common.bool_value import parse_bool

    assert parse_bool(True) is True
    assert parse_bool(False, True) is False
    for word in ("false", " FALSE ", "0", "no", "off", "disabled"):
        assert parse_bool(word, True) is False, word
    for word in ("true", "1", "yes", "on", "enabled"):
        assert parse_bool(word) is True, word
    assert parse_bool(1) is True
    assert parse_bool(0, True) is False
    assert parse_bool(1.0) is True
    assert parse_bool(0.0, True) is False
    # invalid / missing -> caller default (fail-closed at call sites)
    assert parse_bool(None) is False
    assert parse_bool(None, True) is True
    assert parse_bool("", True) is True
    assert parse_bool("maybe", False) is False
    assert parse_bool(2, False) is False
    assert parse_bool([], False) is False
    assert parse_bool(float("nan"), False) is False


def test_allowlist_shell_string_false_stays_off():
    from src.ai.host_command.allowlist import entries_to_capabilities

    # shell-check 起字符串旗标是损坏条目：整表 fail-closed 为空，
    # "false" 绝不读成开、"true" 也绝不铸造 shell 授权（比旧
    # parse_bool 规范化更严）。真 bool 条目原样保留。
    assert entries_to_capabilities([{
        "capability_id": "x", "program": "git",
        "allow_shell": "false", "requires_approval": "false",
    }]) == []
    assert entries_to_capabilities([{
        "capability_id": "y", "program": "git",
        "allow_shell": "true", "requires_approval": "maybe",
    }]) == []
    caps = entries_to_capabilities([{
        "capability_id": "x", "program": "git",
        "allow_shell": False, "requires_approval": False,
    }, {
        "capability_id": "y", "program": "git",
        "allow_shell": True, "requires_approval": True,
    }])
    assert caps[0].allow_shell is False
    assert caps[0].requires_approval is False
    assert caps[1].allow_shell is True
    assert caps[1].requires_approval is True


def test_env_switch_false_spelling_turns_off(monkeypatch):
    monkeypatch.setenv("JARVIS_AVATAR_STATE_PERSIST", "false")
    from src.avatar_state_adapters import _persistence_enabled

    assert _persistence_enabled() is False
    monkeypatch.setenv("JARVIS_AVATAR_STATE_PERSIST", "off")
    assert _persistence_enabled() is False
    monkeypatch.delenv("JARVIS_AVATAR_STATE_PERSIST")
    assert _persistence_enabled() is True


# Safety/config surfaces must not bool()-coerce a .get() flag:
# a stored "false" string would turn the switch ON.
_GUARDED = {
    "src/ai/host_command/allowlist.py": ("allow_shell", "requires_approval"),
    "src/ai/host_command/broker.py": ("dangerous", "use_shell"),
    "src/ai/resident_pump.py": ("allow",),
    "src/ai/pump_binding.py": ("allowed",),
    "src/ai/governance_control.py": ("confirmed",),
    "src/ai/evolution.py": ("owner_approved", "passed"),
    "src/gateway/external_plugins.py": ("approved",),
    "src/kernels/policy/__init__.py": ("verified",),
    "src/ai/evidence_chain.py": ("valid",),
    "src/gateway/main.py": ("allow_credentials",),
    "src/ai/budget.py": ("enabled", "cost_complete", "reset_usage"),
    "src/ai/channels.py": ("enabled",),
    "src/ai/network_gateway.py": ("enabled",),
    "src/sync/service.py": ("enabled",),
    "src/gateway/skills.py": ("enabled", "allowed"),
    "src/evaluation/golden_gate.py": ("allowed",),
}


def test_no_bool_coerce_on_guarded_flags():
    offenders = []
    for rel, keys in _GUARDED.items():
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "bool" and node.args):
                continue
            src = ast.dump(node.args[0])
            for key in keys:
                if f"value='{key}'" in src and "attr='get'" in src:
                    offenders.append(f"{rel}:{node.lineno}:{key}")
    assert offenders == [], offenders


def test_scheduler_env_false_spelling():
    # Source-level: the autostart gate must use the env_flag
    # authority, not != "0" (which reads "false" as ON).
    text = (ROOT / "src/workflow/scheduler.py").read_text(
        encoding="utf-8")
    assert '!= "0"' not in text
    assert "env_flag" in text
    assert os.environ.get("JARVIS_WORKFLOW_SCHEDULER") is None or True
