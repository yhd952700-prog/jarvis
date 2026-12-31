"""Guard: ZWNJ/ZWJ joiner pair lives once (cluster39).

Eighty judgement faces spelled ("\u200c", "\u200d") inline
beside policy_value -- tuple membership, frozenset keep-sets
and bare-string membership -- the exception that lets Persian
names and emoji sequences through the Cf refusal. One copy
drifting (dropping ZWNJ, adding another format char) would
split which identities read clean per slice. Faces reference
policy_value.JOINER_CHARS instead of re-spelling the pair.
Supersets that also keep newline/tab are different judgements
and stay inline.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
TARGET = ("\u200c", "\u200d")
FACES = {
    'actor_value.py',
    'admin_value.py',
    'agent_value.py',
    'analytics_value.py',
    'approval_value.py',
    'archive_value.py',
    'atomic_value.py',
    'audit_value.py',
    'auth_value.py',
    'callback_value.py',
    'catalog_value.py',
    'chat_value.py',
    'context_value.py',
    'contract_value.py',
    'credential_value.py',
    'crm_value.py',
    'data_value.py',
    'dictionary_value.py',
    'digest_value.py',
    'discovery_value.py',
    'dispatch_value.py',
    'distill_value.py',
    'draft_value.py',
    'evidence_value.py',
    'failover_value.py',
    'feature_value.py',
    'goal_value.py',
    'grant_value.py',
    'group_value.py',
    'health_value.py',
    'history_value.py',
    'human_value.py',
    'idna_host.py',
    'index_value.py',
    'job_value.py',
    'key_value.py',
    'knowledge_value.py',
    'ledger_value.py',
    'mascot_value.py',
    'mcp_value.py',
    'member_value.py',
    'memory_value.py',
    'metrics_value.py',
    'network_value.py',
    'notify_value.py',
    'org_value.py',
    'output_value.py',
    'owner_value.py',
    'path_value.py',
    'permission_value.py',
    'plugin_value.py',
    'preset_value.py',
    'preview_value.py',
    'principal_names.py',
    'probation_value.py',
    'profile_value.py',
    'provider_value.py',
    'record_value.py',
    'registry_value.py',
    'reminder_value.py',
    'restore_value.py',
    'retention_value.py',
    'rss_value.py',
    'rule_value.py',
    'scheduler_value.py',
    'secret_value.py',
    'session_value.py',
    'settings_value.py',
    'signal_value.py',
    'simulation_value.py',
    'skill_value.py',
    'space_value.py',
    'step_value.py',
    'task_value.py',
    'token_value.py',
    'tool_value.py',
    'usage_value.py',
    'wall_value.py',
    'welcome_value.py',
    'workflow_value.py',
}


def _literal_copies(tree):
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if (len(vals) == len(node.elts)
                    and sorted(vals) == sorted(TARGET)):
                hits.append(node.lineno)
        elif (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "frozenset"
                and len(node.args) == 1
                and isinstance(node.args[0], ast.Constant)
                and node.args[0].value in ("\u200c\u200d",
                                           "\u200d\u200c")):
            hits.append(node.lineno)
        elif isinstance(node, ast.Compare):
            for comp in node.comparators:
                if (isinstance(comp, ast.Constant)
                        and comp.value in ("\u200c\u200d",
                                           "\u200d\u200c")):
                    hits.append(comp.lineno)
    return hits


def test_no_literal_joiner_copies():
    offenders = []
    for path in sorted(COMMON.glob("*.py")):
        if path.name == "policy_value.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(f"{path.name}:{lineno}")
    assert offenders == []


def test_faces_reference_authority():
    assert len(FACES) >= 80
    for name in sorted(FACES):
        src = (COMMON / name).read_text(encoding="utf-8")
        assert "JOINER_CHARS" in src, name


def test_authority_value():
    tree = ast.parse(
        (COMMON / "policy_value.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if (isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name)
                        and t.id == "JOINER_CHARS"
                        for t in node.targets)):
            assert ast.literal_eval(node.value) == TARGET
            return
    raise AssertionError("JOINER_CHARS missing")
