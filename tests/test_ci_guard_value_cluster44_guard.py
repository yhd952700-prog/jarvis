"""Guard: truthy/off env words live once, whole src tree (cluster44).

Cluster33 aliased the judgement faces inside src/common to
policy_value.TRUTHY_WORDS / OFF_WORDS, but thirty-two literal
copies in thirty faces outside src/common kept spelling the same
tables inline (gateway, kernels, dual_engine, upgrade, tasks,
terminal config; tuple/set/frozenset forms, several reversed).
One copy drifting would read the same env value enabled in one
slice and disabled in the next. Faces reference the authority
directly; membership semantics unchanged. Sole registered
exception: the hermes arg_coercion port, stdlib-only by design
(its _FALSE_WORDS also lacks "disabled", a different judgement).
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TARGETS = {("1", "on", "true", "yes"): "TRUTHY_WORDS",
           ("0", "disabled", "false", "no", "off"): "OFF_WORDS"}
EXCEPTIONS = {"src/integrations/hermes/arg_coercion.py"}
FACES = {
    "src/ai/email_rules.py": "TRUTHY_WORDS",
    "src/ai/host_command/confirm.py": "OFF_WORDS",
    "src/automation/hotkey_windows.py": "TRUTHY_WORDS",
    "src/computer/terminal/config.py": "TRUTHY_WORDS",
    "src/dual_engine/computer.py": "TRUTHY_WORDS",
    "src/dual_engine/host_model_stream.py": "TRUTHY_WORDS",
    "src/dual_engine/host_tool_execute.py": "TRUTHY_WORDS",
    "src/gateway/__main__.py": "OFF_WORDS",
    "src/gateway/main.py": "TRUTHY_WORDS",
    "src/gateway/recovery_handoff.py": "TRUTHY_WORDS",
    "src/gateway/skill_draft_auto.py": "TRUTHY_WORDS",
    "src/gateway/skill_import.py": "TRUTHY_WORDS",
    "src/gateway/startup.py": "OFF_WORDS",
    "src/gateway/startup_profile.py": "TRUTHY_WORDS",
    "src/integrations/openmausbot/admin_scope.py": "TRUTHY_WORDS",
    "src/kernels/_crosscutting.py": "TRUTHY_WORDS",
    "src/kernels/audit/chain_key.py": "OFF_WORDS",
    "src/kernels/execution/__init__.py": "TRUTHY_WORDS",
    "src/kernels/execution/fence.py": "TRUTHY_WORDS",
    "src/kernels/plugin/__init__.py": "TRUTHY_WORDS",
    "src/knowledge/embedding.py": "TRUTHY_WORDS",
    "src/observability/tracing.py": "TRUTHY_WORDS",
    "src/plugins/sandbox/assurance.py": "TRUTHY_WORDS",
    "src/providers/llm_base.py": "TRUTHY_WORDS",
    "src/tasks/local_scheduler.py": "OFF_WORDS",
    "src/tasks/scheduler_host.py": "OFF_WORDS",
    "src/upgrade/backups.py": "TRUTHY_WORDS",
    "src/upgrade/startup_guard.py": "TRUTHY_WORDS",
    "src/upgrade/update_check.py": "TRUTHY_WORDS",
    "src/workflow/durable.py": "TRUTHY_WORDS",
}


def _literal_copies(tree):
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if (len(vals) == len(node.elts)
                    and len(set(vals)) == len(vals)
                    and tuple(sorted(vals)) in TARGETS):
                hits.append(node.lineno)
    return hits


def test_no_literal_truthy_off_copies_in_src():
    offenders = []
    for path in sorted(SRC.rglob("*.py")):
        rel = str(path.relative_to(ROOT))
        if rel == "src/common/policy_value.py" or rel in EXCEPTIONS:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(f"{rel}:{lineno}")
    assert offenders == []


def test_faces_reference_authority():
    assert len(FACES) >= 30
    assert len(EXCEPTIONS) == 1
    for name, authority in sorted(FACES.items()):
        src = (ROOT / name).read_text(encoding="utf-8")
        assert authority in src, name
        assert "policy_value import" in src, name


def test_authority_values():
    tree = ast.parse(
        (SRC / "common" / "policy_value.py").read_text(
            encoding="utf-8"))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in (
                    "TRUTHY_WORDS", "OFF_WORDS"):
            found[node.targets[0].id] = ast.literal_eval(
                node.value.args[0] if isinstance(node.value, ast.Call)
                else node.value)
    assert set(found["TRUTHY_WORDS"]) == {"1", "true", "yes", "on"}
    assert tuple(found["OFF_WORDS"]) == (
        "0", "false", "no", "off", "disabled")
