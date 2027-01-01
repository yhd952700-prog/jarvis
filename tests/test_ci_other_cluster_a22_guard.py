"""ci-other-cluster-a22: method/params/email/pii/attr/int/index/shadow
judgement copies to their sole authorities.

29 faces each copied the same body beside failure/distill/policy
authorities; any copy drifting (looser email pattern, clamped index,
bool-as-int) splits judgement per slice.
"""
import ast
import os

COMMON = os.path.join(os.path.dirname(__file__), "..", "src", "common")

# (file, face, authority module, authority name)
FACES = [
    ("audio_value.py", "playlist_method_or_none", "failure_value", "failure_method_or_none"),
    ("goal_value.py", "goal_method_or_none", "failure_value", "failure_method_or_none"),
    ("social_value.py", "soc_contract_method", "failure_value", "failure_method_or_none"),
    ("task_value.py", "task_contract_method", "failure_value", "failure_method_or_none"),
    ("goal_value.py", "goal_params_or_none", "failure_value", "failure_params_or_none"),
    ("social_value.py", "soc_contract_params", "failure_value", "failure_params_or_none"),
    ("task_value.py", "task_contract_params", "failure_value", "failure_params_or_none"),
    ("approval_value.py", "_bare_email", "distill_value", "bare_email_text"),
    ("audit_value.py", "_bare_email", "distill_value", "bare_email_text"),
    ("backup_value.py", "_bare_email", "distill_value", "bare_email_text"),
    ("org_value.py", "_bare_email", "distill_value", "bare_email_text"),
    ("backup_value.py", "_pii_text", "distill_value", "pii_shaped"),
    ("retention_value.py", "_pii", "distill_value", "pii_shaped"),
    ("errorcode_value.py", "exc_attr", "policy_value", "safe_attr"),
    ("lifecycle_value.py", "lifecycle_attr_or_none", "policy_value", "safe_attr"),
    ("prompt_value.py", "prompt_attr", "policy_value", "safe_attr"),
    ("probation_value.py", "_exact_int", "policy_value", "exact_int_between"),
    ("render_value.py", "_pdf_int", "policy_value", "exact_int_between"),
    ("scenario_value.py", "exact_int_in_range", "policy_value", "exact_int_between"),
    ("vector_value.py", "_bounded_int", "policy_value", "exact_int_between"),
    ("event_value.py", "dead_letter_index", "policy_value", "index_or_none"),
    ("ledger_value.py", "ledger_index_or_none", "policy_value", "index_or_none"),
    ("task_value.py", "task_index_or_none", "policy_value", "index_or_none"),
    ("analytics_value.py", "_shadow_spelling", "policy_value", "shadow_spelling"),
    ("dashboard_value.py", "_shadow_spelling", "policy_value", "shadow_spelling"),
    ("discovery_value.py", "_shadow_spelling", "policy_value", "shadow_spelling"),
    ("report_value.py", "_shadow_spelling", "policy_value", "shadow_spelling"),
    ("usage_value.py", "_shadow_spelling", "policy_value", "shadow_spelling"),
    ("step_value.py", "step_int_or_none", "policy_value", "int_in_range_or_none"),
]


def test_no_copy_defs_aliases_point_at_authority():
    assert len(FACES) == 29
    for fname, face, auth_mod, auth_name in FACES:
        src = open(os.path.join(COMMON, fname)).read()
        tree = ast.parse(src)
        defs = [n.name for n in tree.body
                if isinstance(n, ast.FunctionDef)]
        assert face not in defs, (fname, face)
        # Direct import alias, or lint5 private-import +
        # assignment re-export -- both keep object identity.
        private = set()
        direct = False
        for n in tree.body:
            if isinstance(n, ast.ImportFrom) and n.module in (
                    "src.common." + auth_mod, auth_mod):
                for a in n.names:
                    if a.name == auth_name:
                        if a.asname == face:
                            direct = True
                        private.add(a.asname or a.name)
        assigned = any(
            isinstance(n, ast.Assign) and len(n.targets) == 1
            and isinstance(n.targets[0], ast.Name)
            and n.targets[0].id == face
            and isinstance(n.value, ast.Name)
            and n.value.id in private
            for n in tree.body)
        assert direct or assigned, (fname, face, auth_mod, auth_name)


def test_authority_behaviour_kept():
    from src.common.policy_value import (
        exact_int_between, index_or_none, int_in_range_or_none,
        safe_attr, shadow_spelling)
    from src.common.distill_value import bare_email_text
    from src.common.failure_value import (
        failure_method_or_none, failure_params_or_none)

    assert exact_int_between(2, 1, 3)
    assert not exact_int_between(True, 0, 3)
    assert not exact_int_between(4, 1, 3)
    assert index_or_none(1, 3) == 1
    assert index_or_none(3, 3) is None
    assert index_or_none(True, 3) is None
    assert index_or_none(0, "3") is None
    assert int_in_range_or_none(2, 1, 3) == 2
    assert int_in_range_or_none(True, 0, 3) is None

    class Boom:
        @property
        def x(self):
            raise RuntimeError("boom")

    assert safe_attr(Boom(), "x") is None
    assert safe_attr(object(), "missing") is None
    assert shadow_spelling("plain") is False
    assert shadow_spelling("pаypal") is True
    assert shadow_spelling("中文名") is False
    assert bare_email_text("a@b.co")
    assert not bare_email_text("password=x@evil.example")
    assert failure_method_or_none is not None
    assert failure_params_or_none is not None
