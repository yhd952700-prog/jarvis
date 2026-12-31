"""ci-other-cluster-a23: exact-int band copies to policy authority.

68 faces each copied the same judgement beside policy_value
(``type(v) is not int`` -> default; ``lo <= v <= hi`` else default)
with only bounds/default differing; any copy drifting (bool-as-int,
clamp instead of default, widened band) splits judgement per slice.
All now delegate to policy_value.int_in_range_or_default.
"""
import ast
import os
import sys

COMMON = os.path.join(os.path.dirname(__file__), "..", "src", "common")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# (file, face)
FACES = [
    ('alert_value.py', 'alert_count'),
    ('api_usage_value.py', 'count_or_none'),
    ('approval_value.py', 'count_or_zero'),
    ('backup_value.py', 'judged_size'),
    ('backup_value.py', 'judged_kdf_iterations'),
    ('browser_value.py', 'index_or_none'),
    ('browser_value.py', 'locator_count_or_none'),
    ('callback_value.py', 'delivery_id_or_none'),
    ('cancel_value.py', 'job_id_or_none'),
    ('chat_value.py', 'chat_turn_or_none'),
    ('chat_value.py', 'stored_seq'),
    ('chunk_value.py', 'page_or_none'),
    ('credential_value.py', 'iterations_or_none'),
    ('crypto_value.py', 'judged_derive_iterations'),
    ('deadline_value.py', 'epoch_us_or_none'),
    ('deliverable_value.py', 'attempt_count_or_zero'),
    ('dispatch_value.py', 'judged_dispatch_status_code'),
    ('dual_engine_value.py', 'clean_timestamp_ms'),
    ('election_value.py', 'generation_or_zero'),
    ('errorcode_value.py', 'attempts_count'),
    ('expiry_value.py', 'days_window_or_none'),
    ('gateway_value.py', 'status_or_zero'),
    ('hotkey_value.py', 'hotkey_id_or_none'),
    ('hub_value.py', 'size_or_zero'),
    ('journal_value.py', 'checkpoint_interval_or_none'),
    ('journal_value.py', 'total_expected_or_none'),
    ('journal_value.py', 'retention_days_or_none'),
    ('journal_value.py', 'retention_bytes_or_none'),
    ('knowledge_value.py', 'judged_version_or_none'),
    ('ledger_value.py', 'expense_amount_or_none'),
    ('ledger_value.py', 'ledger_count_or_none'),
    ('limit_value.py', 'judged_rate_limit'),
    ('limit_value.py', 'judged_rate_window'),
    ('meta_value.py', 'meta_status_code'),
    ('metadata_value.py', 'metadata_keep_or_none'),
    ('metrics_value.py', 'counter_or_zero'),
    ('metrics_value.py', 'audit_count_or_none'),
    ('metrics_value.py', '_presentation_count'),
    ('monitor_value.py', 'surge_count_or_none'),
    ('observability_value.py', 'timestamp_ns_or_none'),
    ('privacy_value.py', 'judged_count'),
    ('privacy_value.py', 'judged_min_cell'),
    ('probe_value.py', 'probe_count_or_none'),
    ('probe_value.py', 'pid_or_none'),
    ('queue_value.py', 'judged_queue_job_id'),
    ('quit_value.py', 'menu_id_or_none'),
    ('rbac_value.py', 'precedence_or_none'),
    ('relay_value.py', 'judged_upstream_status'),
    ('reliability_value.py', 'pid_or_none'),
    ('renewal_value.py', 'renewal_days_or_none'),
    ('renewal_value.py', 'seq_floor_or_none'),
    ('research_value.py', 'count_or_none'),
    ('restart_value.py', 'judged_port'),
    ('rollback_value.py', 'judged_minutes'),
    ('routine_value.py', 'tokens_or_none'),
    ('settings_value.py', '_judged_ms'),
    ('spawn_value.py', 'judged_spawn_seq'),
    ('spend_value.py', '_count'),
    ('stop_value.py', 'pid_or_none'),
    ('supervisor_value.py', 'clean_exit_code'),
    ('terminal_value.py', 'pid_or_none'),
    ('tool_value.py', 'tool_top_k_or_none'),
    ('upgrade_value.py', 'judged_busy_timeout_ms'),
    ('upgrade_value.py', 'judged_byte_cap'),
    ('vector_value.py', 'page_count_or_none'),
    ('watch_value.py', 'judged_parent_pid'),
    ('worker_value.py', 'clean_rc'),
    ('worker_value.py', 'clean_found'),
]


def test_faces_delegate_to_policy_authority():
    assert len(FACES) == 68
    for fname, face in FACES:
        src = open(os.path.join(COMMON, fname)).read()
        tree = ast.parse(src)
        node = [n for n in tree.body
                if isinstance(n, ast.FunctionDef) and n.name == face]
        assert len(node) == 1, (fname, face)
        body = node[0].body
        if (body and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)):
            body = body[1:]
        assert len(body) == 1, (fname, face, "copy body regrown")
        ret = body[0]
        assert isinstance(ret, ast.Return), (fname, face)
        call = ret.value
        assert isinstance(call, ast.Call), (fname, face)
        assert isinstance(call.func, ast.Name), (fname, face)
        assert call.func.id == "int_in_range_or_default", (fname, face)
        assert len(call.args) == 4 and not call.keywords, (fname, face)


def test_authority_behaviour_kept():
    from src.common.policy_value import int_in_range_or_default as f

    assert f(0, 0, 10, 0) == 0
    assert f(10, 0, 10, 0) == 10
    assert f(11, 0, 10, 0) == 0
    assert f(-1, 0, 10, None) is None
    assert f(500, 100, 599, 500) == 500
    assert f(99, 100, 599, 500) == 500
    assert f(True, 0, 10, 7) == 7
    assert f("5", 0, 10, 7) == 7
    assert f(5.0, 0, 10, 7) == 7
    assert f(None, 0, 10, 7) == 7
    assert f(10 ** 400, 0, 10 ** 15, 7) == 7
    assert f(-(10 ** 400), -100, 100, 7) == 7

    class EvilInt(int):
        def __le__(self, other):
            raise RuntimeError("evil")

    assert f(EvilInt(5), 0, 10, 7) == 7
