"""ci-guard-value-cluster26: exact-int clamp copy faces delegate
to the policy_value clamped_int sole authority, never re-copy the
type-check/max/min bodies (28 faces)."""
import ast
import pathlib

COMMON = pathlib.Path(__file__).resolve().parents[1] / "src" / "common"
FACES = [
    ('agent_value.py', 'agent_count_judged', 'value', '3', '1', 'MAX_AGENT_COUNT'),
    ('agent_value.py', 'priority_judged', 'value', '0', '-1000', '1000'),
    ('api_usage_value.py', 'queue_maxsize_or_default', 'value', 'DEFAULT_QUEUE_MAXSIZE', '1', 'MAX_QUEUE_MAXSIZE'),
    ('calendar_value.py', 'due_minutes', 'value', 'DUE_MINUTES_DEFAULT', '1', 'DUE_MINUTES_MAX'),
    ('chat_value.py', 'chat_snippet_width', 'value', '60', '0', '500'),
    ('compliance_value.py', 'compliance_exact_count', 'value', '0', '0', '10000000'),
    ('dashboard_value.py', 'activity_limit', 'value', '8', '1', 'MAX_ACTIVITY_LIMIT'),
    ('dispatch_value.py', 'judged_dispatch_count', 'value', '0', '0', '1000000000'),
    ('enterprise_value.py', 'ent_count', 'value', '0', '0', '10 ** 12'),
    ('event_value.py', 'history_limit', 'raw', '0', '0', 'MAX_HISTORY'),
    ('event_value.py', 'max_history_or_default', 'raw', 'DEFAULT_HISTORY', '1', 'MAX_HISTORY'),
    ('event_value.py', 'max_dead_letters_or_default', 'raw', 'DEFAULT_DEAD_LETTERS', '1', 'MAX_DEAD_LETTERS'),
    ('export_value.py', 'judged_heldout_every', 'value', '5', '2', '100000'),
    ('goal_value.py', 'task_priority', 'value', '0', '0', '10'),
    ('heartbeat_value.py', 'heartbeat_count', 'value', '0', '0', 'MAX_HEARTBEAT_COUNT'),
    ('heartbeat_value.py', 'stall_max_dumps', 'value', '3', '0', 'MAX_STALL_DUMPS'),
    ('integration_value.py', 'status_count', 'value', '0', '0', '10 ** 12'),
    ('mail_value.py', 'mail_max_results', 'value', '10', '1', '50'),
    ('monitor_value.py', 'count', 'value', '0', '0', '10 ** 12'),
    ('observability_value.py', 'dropped_count', 'value', '0', '0', 'MAX_DROPPED'),
    ('org_value.py', 'org_sort_order', 'value', '0', '-1000000', '1000000'),
    ('poll_value.py', 'poll_count', 'value', '0', '0', 'MAX_POLL_COUNT'),
    ('redteam_value.py', '_count', 'value', '0', '0', '_MAX_FINDINGS'),
    ('resilience_value.py', 'fallback_index', 'value', '-1', '-1', '10000'),
    ('restart_value.py', 'judged_restart_count', 'value', '0', '0', '1000000'),
    ('roster_value.py', 'judged_count', 'value', '0', '0', 'MAX_COUNT'),
    ('team_value.py', 'team_sample_limit', 'value', '20', '0', '1000'),
    ('watch_value.py', 'judged_count', 'value', '0', '0', '1000000'),
]


def _face(file, func):
    tree = ast.parse((COMMON / file).read_text())
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == func:
            return node
    raise AssertionError(f"{file}:{func} missing")


def test_clamp_faces_delegate_to_sole_authority():
    assert len(FACES) == 28
    for file, func, var, default, lo, hi in FACES:
        node = _face(file, func)
        body = [n for n in node.body if not (
            isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
            and isinstance(n.value.value, str))]
        assert len(body) == 2, (file, func)
        imp, ret = body
        assert isinstance(imp, ast.ImportFrom), (file, func)
        assert imp.module == "src.common.policy_value", (file, func)
        assert [a.name for a in imp.names] == ["clamped_int"], (file, func)
        assert isinstance(ret, ast.Return), (file, func)
        call = ret.value
        assert isinstance(call, ast.Call), (file, func)
        assert isinstance(call.func, ast.Name), (file, func)
        assert call.func.id == "clamped_int", (file, func)
        args = [ast.unparse(a) for a in call.args]
        assert args == [var, default, lo, hi], (file, func, args)
        assert not call.keywords, (file, func)


def test_clamped_int_authority_behavior():
    from src.common.policy_value import clamped_int

    assert clamped_int(5, 3, 1, 10) == 5
    assert clamped_int(-5, 3, 1, 10) == 1
    assert clamped_int(50, 3, 1, 10) == 10
    assert clamped_int(True, 3, 1, 10) == 3
    assert clamped_int("5", 3, 1, 10) == 3
    assert clamped_int(None, 3, 1, 10) == 3
    assert clamped_int(10 ** 400, 3, 1, 10) == 10
    assert clamped_int(-(10 ** 400), 3, 1, 10) == 1

    from src.common.agent_value import agent_count_judged, priority_judged
    from src.common.event_value import history_limit
    from src.common.watch_value import judged_count

    assert agent_count_judged("x") == 3
    assert agent_count_judged(0) == 1
    assert priority_judged(-5000) == -1000
    assert priority_judged(5000) == 1000
    assert history_limit(None) == 0
    assert history_limit(-1) == 0
    assert judged_count(True) == 0
    assert judged_count(10 ** 400) == 1000000
