"""Guard: exact-int / finite band faces have one authority
(ci-guard-value-cluster30).

Fourteen faces each copied ``x = strict_int/finite_number_or_none
(value); if x is None or not lo <= x <= hi: return None; return
x`` beside the policy leaf authority, only bounds differing.
They must delegate to ``int_in_range_or_none`` /
``finite_in_range_or_none`` only.  probation timestamp stays
out: it returns the original value (int stays int), a different
judgement; scheduler due_epoch stays out: its finite probe
rejects bit_length > 63, not the policy probe.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"

# module -> {face: (authority, lo source, hi source)}
FACES = {
    "action_value": {
        "step_or_none": ("int_in_range_or_none", "1", "MAX_STEP"),
        "finite_time_or_none": ("finite_in_range_or_none",
                                "-MAX_TIME", "MAX_TIME"),
    },
    "anchor_value": {
        "index_or_none": ("int_in_range_or_none", "0", "cap"),
        "count_or_none": ("int_in_range_or_none", "1", "cap"),
    },
    "audit_value": {
        "count_cap_or_none": ("int_in_range_or_none", "1", "cap"),
        "limit_or_none": ("int_in_range_or_none", "0", "cap"),
    },
    "capacity_value": {
        "activation_or_none": ("finite_in_range_or_none", "0", "1"),
    },
    "journal_value": {
        "older_than_or_none": ("finite_in_range_or_none", "0",
                               "MAX_OLDER_THAN_SECONDS"),
    },
    "retention_value": {
        "max_delete_or_none": ("int_in_range_or_none", "1",
                               "MAX_DELETE_CAP"),
        "count_or_none": ("int_in_range_or_none", "0", "cap"),
        "retention_days_or_none": ("int_in_range_or_none", "0",
                                   "MAX_RETENTION_DAYS"),
        "seq_or_none": ("int_in_range_or_none", "0", "MAX_SEQ"),
    },
    "upload_value": {
        "_epoch": ("finite_in_range_or_none", "0", "_MAX_EPOCH"),
    },
    "validator_value": {
        "max_tasks_or_none": ("int_in_range_or_none", "1",
                              "MAX_TASKS"),
    },
}


def test_faces_delegate_only():
    for module, faces in FACES.items():
        src = (COMMON / f"{module}.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        by_name = {n.name: n for n in tree.body
                   if isinstance(n, ast.FunctionDef)}
        for face, (authority, lo, hi) in faces.items():
            node = by_name[face]
            body = [b for b in node.body
                    if not (isinstance(b, ast.Expr)
                            and isinstance(b.value, ast.Constant)
                            and isinstance(b.value.value, str))]
            assert len(body) == 1, (module, face)
            ret = body[0]
            assert isinstance(ret, ast.Return), (module, face)
            call = ret.value
            assert isinstance(call, ast.Call), (module, face)
            assert isinstance(call.func, ast.Name), (module, face)
            assert call.func.id == authority, (module, face)
            assert [ast.get_source_segment(src, a)
                    for a in call.args[1:]] == [lo, hi], \
                (module, face)


def test_authority_and_faces_behaviour():
    from src.common.policy_value import finite_in_range_or_none
    from src.common.action_value import finite_time_or_none, \
        step_or_none
    from src.common.capacity_value import activation_or_none
    from src.common.retention_value import max_delete_or_none

    assert finite_in_range_or_none(0, 0, 1) == 0.0
    assert finite_in_range_or_none(1, 0, 1) == 1.0
    assert finite_in_range_or_none(2, 0, 1) is None
    assert finite_in_range_or_none(True, 0, 1) is None
    assert finite_in_range_or_none("0.5", 0, 1) is None
    assert finite_in_range_or_none(float("nan"), 0, 1) is None
    assert finite_in_range_or_none(10 ** 400, 0, 1) is None
    assert step_or_none(1) == 1
    assert step_or_none(0) is None
    assert step_or_none(True) is None
    assert max_delete_or_none(-1) is None
    assert activation_or_none(0.5) == 0.5
    assert activation_or_none(1.5) is None
    assert finite_time_or_none(0) == 0.0
