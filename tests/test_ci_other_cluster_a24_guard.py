"""ci-other-cluster-a24: int-band/clamp copies to policy authority.

28 faces each copied the same exact-int judgement beside
policy_value (band-or-None/default, band-or-raise, clamp-to-cap)
with only bounds/default/message differing; any copy drifting
(bool-as-int, clamp instead of refuse, widened band) splits
judgement per slice.  All now delegate to policy_value
int_in_range_or_none / int_in_range_or_default /
int_in_range_or_raise / clamped_int / clamped_int_or_none.
"""
import ast
import os
import sys

COMMON = os.path.join(os.path.dirname(__file__), "..", "src", "common")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# (file, face, delegate)
FACES = [
    ('agent_value.py', 'token_count_or_none', 'int_in_range_or_none'),
    ('broker_value.py', 'exit_code_or_none', 'int_in_range_or_none'),
    ('cache_value.py', 'cache_count_or_none', 'int_in_range_or_none'),
    ('chat_value.py', 'chat_limit_or_none', 'clamped_int_or_none'),
    ('checkpoint_value.py', 'clean_tick_counter', 'clamped_int'),
    ('clickup_value.py', 'clickup_page_or_raise', 'int_in_range_or_raise'),
    ('crm_value.py', 'crm_offset_or_raise', 'int_in_range_or_raise'),
    ('event_value.py', 'counter_or_zero', 'clamped_int'),
    ('event_value.py', 'dead_letter_attempt', 'int_in_range_or_default'),
    ('goal_value.py', 'goal_count', 'clamped_int'),
    ('mascot_value.py', 'seq_or_none', 'int_in_range_or_none'),
    ('mascot_value.py', 'next_seq_or_none', 'int_in_range_or_none'),
    ('page_value.py', 'page_number_or_raise', 'int_in_range_or_raise'),
    ('pagerduty_value.py', 'pagerduty_num_loops_or_raise', 'int_in_range_or_raise'),
    ('resilience_value.py', 'cache_entries', 'int_in_range_or_raise'),
    ('resilience_value.py', 'count', 'clamped_int'),
    ('salesforce_value.py', 'sf_max_pages_or_raise', 'int_in_range_or_raise'),
    ('scan_value.py', 'payload_stars', 'clamped_int_or_none'),
    ('scheduler_value.py', 'tick_counter', 'clamped_int'),
    ('search_value.py', 'search_count', 'clamped_int'),
    ('simulation_value.py', 'dimension_or_none', 'int_in_range_or_none'),
    ('storage_value.py', 'storage_count', 'int_in_range_or_default'),
    ('task_value.py', 'task_count', 'int_in_range_or_default'),
    ('threshold_value.py', 'threshold_count_or_none', 'int_in_range_or_none'),
    ('token_value.py', 'mint_bytes_or_raise', 'int_in_range_or_raise'),
    ('totp_value.py', 'backup_count_or_none', 'int_in_range_or_none'),
    ('vector_value.py', 'rrf_k_or_raise', 'int_in_range_or_raise'),
    ('vector_value.py', 'token_limit_or_raise', 'int_in_range_or_raise'),
]


def test_faces_delegate_to_policy_authority():
    assert len(FACES) == 28
    for fname, face, delegate in FACES:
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
        assert call.func.id == delegate, (fname, face)
        assert not call.keywords, (fname, face)


def test_authority_behaviour_kept():
    import pytest

    from src.common.policy_value import (
        clamped_int,
        clamped_int_or_none,
        int_in_range_or_default,
        int_in_range_or_none,
        int_in_range_or_raise,
    )

    assert int_in_range_or_none(0, 0, 10) == 0
    assert int_in_range_or_none(10, 0, 10) == 10
    assert int_in_range_or_none(11, 0, 10) is None
    assert int_in_range_or_none(-1, 0, 10) is None
    assert int_in_range_or_none(True, 0, 10) is None
    assert int_in_range_or_none("5", 0, 10) is None
    assert int_in_range_or_none(10 ** 400, 0, 10 ** 15) is None
    assert int_in_range_or_default(11, 0, 10, 7) == 7
    assert int_in_range_or_raise(5, 0, 10, "bad") == 5
    with pytest.raises(ValueError, match="bad page"):
        int_in_range_or_raise(0, 1, 10, "bad page")
    with pytest.raises(ValueError):
        int_in_range_or_raise(True, 0, 10, "bad")
    with pytest.raises(ValueError):
        int_in_range_or_raise(10 ** 400, 0, 10, "bad")
    assert clamped_int(5, 0, 0, 10) == 5
    assert clamped_int(99, 0, 0, 10) == 10
    assert clamped_int(-1, 0, 0, 10) == 0
    assert clamped_int(True, 0, 0, 10) == 0
    assert clamped_int_or_none(5, 0, 10) == 5
    assert clamped_int_or_none(99, 0, 10) == 10
    assert clamped_int_or_none(10 ** 400, 0, 10) == 10
    assert clamped_int_or_none(-1, 0, 10) is None
    assert clamped_int_or_none(True, 0, 10) is None
    assert clamped_int_or_none(None, 0, 10) is None

    class EvilInt(int):
        def __le__(self, other):
            raise RuntimeError("evil")

        def __lt__(self, other):
            raise RuntimeError("evil")

    assert int_in_range_or_none(EvilInt(5), 0, 10) is None
    assert clamped_int_or_none(EvilInt(5), 0, 10) is None
    with pytest.raises(ValueError):
        int_in_range_or_raise(EvilInt(5), 0, 10, "bad")
