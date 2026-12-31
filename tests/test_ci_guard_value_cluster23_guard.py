"""ci-guard-value-cluster23: per-family *_error_parts faces that
only swapped the neutral message delegate to the sole authority
failure_value.fallback_error_parts, never re-copy its body."""
import ast
import pathlib

COMMON = pathlib.Path(__file__).resolve().parents[1] / "src" / "common"
FACES = [('anomaly_value.py', 'anomaly_error_parts', 'data anomaly core refused'), ('benchmark_value.py', 'l10k_error_parts', 'l10k benchmark core refused'), ('brief_value.py', 'brief_error_parts', 'briefing speech core refused'), ('circuit_value.py', 'circuit_error_parts', 'circuit value core refused'), ('cron_value.py', 'cron_error_parts', 'routines schedule core refused'), ('csv_value.py', 'csv_error_parts', 'csv guard core refused'), ('delegate_value.py', 'delegate_error_parts', 'delegation registry core refused'), ('dispatch_value.py', 'dispatch_error_parts', 'governance dispatch core refused'), ('eval_value.py', 'eval_error_parts', 'llm eval core refused'), ('frontmatter_value.py', 'frontmatter_error_parts', 'skill frontmatter core refused'), ('goal_value.py', 'goal_error_parts', 'goal notify core refused'), ('graph_value.py', 'graph_error_parts', 'code graph core refused'), ('graph_value.py', 'summary_error_parts', 'graph summary core refused'), ('lifecycle_value.py', 'kernels_error_parts', 'kernels lifecycle core refused'), ('monitor_value.py', 'patrol_error_parts', 'content patrol core refused'), ('notify_value.py', 'notify_error_parts', 'notify shorten core refused'), ('outcome_value.py', 'outcome_error_parts', 'aggregate result core refused'), ('policy_value.py', 'policy_error_parts', 'retention policy core refused'), ('registry_value.py', 'registry_error_parts', 'registry field core refused'), ('reminder_value.py', 'reminder_error_parts', 'reminder time core refused'), ('reminder_value.py', 'reminder_cli_error_parts', 'reminders cli core refused'), ('render_value.py', 'pdf_error_parts', 'pdf-render core refused'), ('routine_value.py', 'routine_error_parts', 'routine config core refused'), ('sandbox_value.py', 'sandbox_error_parts', 'security core refused'), ('settings_value.py', 'reminder_error_parts', 'reminder_settings core refused'), ('shell_cli_value.py', 'shell_cli_error_parts', 'shell-cli core refused'), ('sizing_value.py', 'sizing_error_parts', 'sizing estimate core refused'), ('social_value.py', 'soc_contract_error_parts', 'social queue core refused'), ('table_value.py', 'table_error_parts', 'text table core refused'), ('team_value.py', 'team_error_parts', 'team summary core refused'), ('threshold_value.py', 'threshold_error_parts', 'anomaly thresholds core refused'), ('ticket_value.py', 'ticket_error_parts', 'support ticket core refused')]


def test_no_copy_bodies_only_delegation():
    assert len(FACES) == 32
    for fname, func, _lit in FACES:
        tree = ast.parse((COMMON / fname).read_text())
        nodes = [n for n in tree.body
                 if isinstance(n, ast.FunctionDef) and n.name == func]
        assert len(nodes) == 1, (fname, func)
        body = [x for x in nodes[0].body
                if not (isinstance(x, ast.Expr)
                        and isinstance(x.value, ast.Constant))]
        kinds = [type(x).__name__ for x in body]
        assert kinds == ["ImportFrom", "Return"], (fname, func, kinds)
        ret = body[1].value
        assert isinstance(ret, ast.Call)
        assert isinstance(ret.func, ast.Name)
        assert ret.func.id == "fallback_error_parts", (fname, func)


def test_behavior_neutral_and_real():
    import importlib
    for fname, func, lit in FACES:
        mod = importlib.import_module("src.common." + fname[:-3])
        face = getattr(mod, func)
        garbage = face(object())
        assert garbage["message"] == lit, (fname, func, garbage)
        assert garbage["name"] == "Error"
        real = face({"name": "Boom", "message": "it broke",
                     "reason": "why", "params": {"a": 1}})
        assert real["message"] == "it broke", (fname, func, real)
        assert real["name"] == "Boom"
