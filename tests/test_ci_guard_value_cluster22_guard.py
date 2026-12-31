"""ci-guard-value-cluster22: residual identical judgement bodies
are aliases of their sole authority, never re-copied bodies."""
import ast
import pathlib

COMMON = pathlib.Path(__file__).resolve().parents[1] / "src" / "common"
FACES = {'finite_number_or_none': [('refresh_value.py', '_finite_number'), ('reliability_value.py', 'clock_or_none')], 'finite_nonnegative_or_none': [('estimate_value.py', '_finite_nonnegative'), ('rule_value.py', 'finite_epoch_or_none'), ('redteam_value.py', '_moment'), ('step_value.py', 'step_epoch_or_none')], 'finite_positive_number_or_none': [('capacity_value.py', 'decay_or_none'), ('hub_value.py', 'expires_at_or_none')], 'bytes_or_none': [('retention_value.py', 'payload_bytes_or_none'), ('terminal_value.py', 'output_bytes_or_none')], 'bounded_int_or_none': [('config_value.py', '_judged_bound'), ('distill_value.py', 'count_or_none')], 'int_in_range_or_none': [('rotation_value.py', 'days_or_none'), ('settings_value.py', '_exact_int')], 'nonneg_int_or_none': [('manifest_value.py', 'clean_size'), ('search_value.py', '_phase_count')], 'bounded_count_or_zero': [('bulk_value.py', '_count'), ('salesforce_value.py', 'sf_count_value')], 'decoded_copies': [('actor_value.py', '_decoded_copies'), ('broker_value.py', '_decoded_copies')], 'single_line_or_none': [('checkpoint_value.py', '_single_line'), ('journal_value.py', '_single_line')], 'epoch_us': [('global_legacy.py', '_epoch_us'), ('money_time.py', '_epoch_us')]}


def test_no_copy_bodies_only_aliases():
    for auth, faces in FACES.items():
        for fname, func in faces:
            tree = ast.parse((COMMON / fname).read_text())
            defs = [n.name for n in tree.body
                    if isinstance(n, ast.FunctionDef)]
            assert func not in defs, (fname, func, "copy body back")
            assigns = [n for n in tree.body if isinstance(n, ast.Assign)
                       and len(n.targets) == 1
                       and isinstance(n.targets[0], ast.Name)
                       and n.targets[0].id == func]
            assert len(assigns) == 1, (fname, func)
            assert isinstance(assigns[0].value, ast.Name)
            assert assigns[0].value.id == auth, (fname, func, auth)


def test_authority_behavior():
    from datetime import datetime, timezone
    from src.common import policy_value as pv
    assert pv.finite_number_or_none(3) == 3.0
    assert pv.finite_number_or_none(10 ** 400) is None
    assert pv.finite_number_or_none("3") is None
    assert pv.finite_nonnegative_or_none(0) == 0.0
    assert pv.finite_nonnegative_or_none(-1) is None
    assert pv.finite_nonnegative_or_none(10 ** 400) is None
    assert pv.finite_positive_number_or_none(2) == 2.0
    assert pv.finite_positive_number_or_none(0) is None
    assert pv.bytes_or_none(b"x") == b"x"
    assert pv.bytes_or_none(bytearray(b"x")) == b"x"
    assert pv.bytes_or_none("x") is None
    assert pv.bounded_int_or_none(5, 10) == 5
    assert pv.bounded_int_or_none(11, 10) is None
    assert pv.bounded_int_or_none(True, 10) is None
    assert pv.int_in_range_or_none(5, 1, 10) == 5
    assert pv.int_in_range_or_none(0, 1, 10) is None
    assert pv.nonneg_int_or_none(0) == 0
    assert pv.nonneg_int_or_none(-1) is None
    assert pv.bounded_count_or_zero(5) == 5
    assert pv.bounded_count_or_zero(10 ** 13) == 0
    assert pv.decoded_copies("%41") == ["A"]
    assert pv.decoded_copies("plain") == []
    assert pv.single_line_or_none("ab", 10) == "ab"
    assert pv.single_line_or_none("a\nb", 10) is None
    assert pv.single_line_or_none("  ", 10) is None
    assert pv.epoch_us(datetime(1970, 1, 1, tzinfo=timezone.utc)) == 0
    assert pv.is_noncharacter("\ufdd0")
    assert not pv.is_noncharacter("a")
    assert pv.true_bool(True) and not pv.true_bool(1)
