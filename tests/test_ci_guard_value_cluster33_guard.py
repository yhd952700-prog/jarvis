"""Guard: six shared literal vocabularies have one authority
(ci-guard-value-cluster33).

Risk levels, space-failure reasons, truthy words, off words,
loopback hosts and trend words were each copied as a named
literal in 3-5 judgement modules (plus three inline spellings)
beside policy_value, the leaf every slice already imports.  One
copy drifting (a word added to one slice only) judges the same
stored word differently per slice.  All now alias or derive from
policy_value.RISK_LEVEL_NAMES / SPACE_FAILURE_REASONS /
TRUTHY_WORDS / OFF_WORDS / LOOPBACK_HOSTS / TREND_WORDS.

Out of scope, different judgements: lowercase severity/priority
tuples whose order differs per slice (compliance/threat read
critical-first), truthy sets carrying "enabled", and copies
outside src/common (scripts, gateway, sdk) not yet收归.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"

VOCABULARIES = [
    {"LOW", "MEDIUM", "HIGH", "CRITICAL"},
    {"space_missing", "space_mismatch", "unknown_method"},
    {"1", "true", "yes", "on"},
    {"0", "false", "no", "off", "disabled"},
    {"127.0.0.1", "localhost", "::1"},
    {"increasing", "decreasing", "stable"},
]

# module -> (attribute, authority name, identical object?)
ALIAS_FACES = {
    "agent_value": ("RISK_NAMES", "RISK_LEVEL_NAMES", True),
    "approval_value": ("RISK_LEVELS", "RISK_LEVEL_NAMES", False),
    "kernel_value": ("RISK_TIER_VALUES", "RISK_LEVEL_NAMES", True),
    "sandbox_value": ("_RISK_TIERS", "RISK_LEVEL_NAMES", True),
    "tool_value": ("RISKS", "RISK_LEVEL_NAMES", True),
    "evidence_value": ("REFUSAL_REASONS", "SPACE_FAILURE_REASONS", True),
    "rss_value": ("_STATUS_REASONS", "SPACE_FAILURE_REASONS", False),
    "scenario_value": ("_DEFAULTS_REASONS", "SPACE_FAILURE_REASONS",
                       False),
    "simulation_value": ("_CHAOS_REASONS", "SPACE_FAILURE_REASONS",
                         False),
    "gate_value": ("_TRUTHY", "TRUTHY_WORDS", True),
    "hotkey_value": ("_TRUE_VALUES", "TRUTHY_WORDS", True),
    "secret_value": ("_TRUE_FLAGS", "TRUTHY_WORDS", True),
    "shell_value": ("_ENABLE_TRUE", "TRUTHY_WORDS", True),
    "env_parse": ("OFF_VALUES", "OFF_WORDS", True),
    "os_keyring": ("_OPT_OUT_VALUES", "OFF_WORDS", False),
    "reminder_value": ("_FALSY_WORDS", "OFF_WORDS", True),
    "remote_value": ("_LOOPBACK_BACKEND_HOSTS", "LOOPBACK_HOSTS", True),
    "server_value": ("_LOOPBACK_HOSTS", "LOOPBACK_HOSTS", True),
    "vault_value": ("_LOOPBACK", "LOOPBACK_HOSTS", True),
    "cost_value": ("COST_TRENDS", "TREND_WORDS", True),
    "forecast_value": ("_TRENDS", "TREND_WORDS", True),
    "usage_value": ("_REPORT_TRENDS", "TREND_WORDS", True),
}


def test_no_literal_copies_outside_authority():
    for path in sorted(COMMON.glob("*.py")):
        if path.name == "policy_value.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.Set, ast.Tuple, ast.List)) \
                    and node.elts and all(
                        isinstance(e, ast.Constant)
                        and type(e.value) is str for e in node.elts):
                assert {e.value for e in node.elts} not in VOCABULARIES, \
                    path.name


def test_authorities_and_alias_faces():
    import importlib

    policy = importlib.import_module("src.common.policy_value")
    assert policy.RISK_LEVEL_NAMES == (
        "LOW", "MEDIUM", "HIGH", "CRITICAL")
    assert policy.SPACE_FAILURE_REASONS == (
        "space_missing", "space_mismatch", "unknown_method")
    assert policy.TRUTHY_WORDS == {"1", "true", "yes", "on"}
    assert policy.OFF_WORDS == (
        "0", "false", "no", "off", "disabled")
    assert policy.LOOPBACK_HOSTS == {"127.0.0.1", "localhost", "::1"}
    assert policy.TREND_WORDS == {
        "increasing", "decreasing", "stable"}
    for module, (attr, authority, identical) in ALIAS_FACES.items():
        face = getattr(importlib.import_module(
            f"src.common.{module}"), attr)
        assert set(face) == set(getattr(policy, authority)), module
        if identical:
            assert face is getattr(policy, authority), module
