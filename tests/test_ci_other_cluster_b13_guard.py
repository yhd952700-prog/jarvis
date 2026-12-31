"""ci-other-cluster-b13: scalar judgement copies收归单权威.

AST duplicate-body scan found six copy families still living beside
the policy/distill leaf authorities: stored-flag x4, count-or-zero
x3, bounded-positive x3, clamped-int x3, finite-number x3 and
read-text x3. The finite copies lacked the authority's
OverflowError guard, so float(10**400) crashed judgement on three
faces while policy finite_number_or_none read None; the clamped
copies compared caller low/high bare, so an evil int subclass
bound ran its comparison hook. Benign exact values keep judging
as before on every face.
"""
from __future__ import annotations

import ast
import os


class _EvilInt(int):
    def __lt__(self, other):
        raise RuntimeError("lt hook")

    def __gt__(self, other):
        raise RuntimeError("gt hook")


_FACES = {
    "cron_value.py": "flag_or_none",
    "planner_value.py": "flag_or_none",
    "rss_value.py": "rss_enabled_or_none",
    "workflow_value.py": "workflow_bool_or_none",
    "bulk_value.py": "bulkhead_count_or_zero",
    "org_value.py": "org_seq",
    "shell_cli_value.py": "count_or_zero",
    "chat_value.py": "chat_keep_or_none",
    "renewal_value.py": "stale_limit_or_none",
    "ticket_value.py": "ticket_cap_or_none",
    "evidence_value.py": "bounded_int",
    "golden_value.py": "golden_finite_or_none",
    "model_value.py": "_exact_money",
    "observability_value.py": "point_value_or_none",
    "gitlab_value.py": "gitlab_text_value",
    "pagerduty_value.py": "pagerduty_text_value",
}


def test_no_copy_defs_remain():
    root = os.path.join(os.path.dirname(__file__), "..", "src", "common")
    for fn, name in _FACES.items():
        tree = ast.parse(open(os.path.join(root, fn)).read())
        defs = [n.name for n in tree.body
                if isinstance(n, ast.FunctionDef)]
        assert name not in defs, (fn, name)


def test_faces_are_the_authorities():
    from src.common import policy_value as pv
    from src.common import distill_value as dv
    from src.common.cron_value import flag_or_none
    from src.common.rss_value import rss_enabled_or_none
    from src.common.bulk_value import bulkhead_count_or_zero
    from src.common.chat_value import chat_keep_or_none
    from src.common.evidence_value import bounded_int
    from src.common.golden_value import golden_finite_or_none
    from src.common.gitlab_value import gitlab_text_value

    assert flag_or_none is pv.stored_flag_or_none
    assert rss_enabled_or_none is pv.stored_flag_or_none
    assert bulkhead_count_or_zero is pv.nonnegative_count_or_zero
    assert chat_keep_or_none is pv.bounded_positive_int_or_none
    assert bounded_int is pv.clamped_int
    assert golden_finite_or_none is pv.finite_number_or_none
    assert gitlab_text_value is dv.read_text_value


def test_astronomical_int_and_evil_bounds_never_crash():
    from src.common.golden_value import golden_finite_or_none
    from src.common.model_value import _exact_money
    from src.common.observability_value import point_value_or_none
    from src.common.evidence_value import bounded_int
    from src.common.gateway_value import int_or_default
    from src.common.permission_value import clamped_limit
    from src.common.gitlab_value import gitlab_text_value

    for fn in (golden_finite_or_none, _exact_money, point_value_or_none):
        assert fn(10 ** 400) is None
        assert fn(1.5) == 1.5
        assert fn(float("nan")) is None
    assert bounded_int(5, 0, _EvilInt(1), 10) == 0
    assert bounded_int(5, 0, 1, _EvilInt(10)) == 0
    assert bounded_int("x", _EvilInt(3), 1, 10) == 0
    assert bounded_int(50, 0, 1, 10) == 10
    assert bounded_int(-5, 0, 1, 10) == 1
    assert bounded_int("x", 7, 1, 10) == 7
    # wrapper faces keep their own defaults/keyword bounds
    assert int_or_default(5, 0, low=_EvilInt(1)) == 0
    assert int_or_default(50, 0, low=1, high=10) == 10
    assert int_or_default("x", 7, low=1) == 7
    assert clamped_limit(5, low=_EvilInt(1)) == 100
    assert clamped_limit(9999) == 500
    assert clamped_limit("x") == 100
    from src.common.trello_value import trello_text_value

    assert trello_text_value("x" * 20000) == "x" * 10000
    assert gitlab_text_value("hello", _EvilInt(3)) == "hello"
    assert gitlab_text_value("hello") == "hello"
    assert gitlab_text_value(42) == "42"


def test_benign_flag_count_keep_unchanged():
    from src.common.cron_value import flag_or_none
    from src.common.workflow_value import workflow_bool_or_none
    from src.common.org_value import org_seq
    from src.common.ticket_value import ticket_cap_or_none

    assert flag_or_none(True) is True
    assert flag_or_none(1) is True
    assert flag_or_none(0) is False
    assert flag_or_none("false") is None
    assert workflow_bool_or_none(2) is None
    assert org_seq(5) == 5
    assert org_seq(-1) == 0
    assert org_seq(10 ** 15) == 10 ** 12
    assert ticket_cap_or_none(100_000) == 100_000
    assert ticket_cap_or_none(100_001) is None
    assert ticket_cap_or_none(True) is None
