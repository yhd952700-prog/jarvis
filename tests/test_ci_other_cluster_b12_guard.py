"""ci-other-cluster-b12: method-vocab containment never runs hooks.

failure_method_or_none is the authority behind ~83 judged_*_method
faces; its set/frozenset branch used ``text in methods``, so an evil
str-subclass element's eq hook crashed judgement while the list/tuple
branch already filtered exact strings. report _vocab and
judged_verdict_method scanned caller vocab unbounded (shadow
judgement per word), and policy exact_str_items materialised a huge
container whole. Benign exact methods keep judging as before.
"""
from __future__ import annotations


class _EvilStr(str):
    def __eq__(self, other):
        raise RuntimeError("eq hook")

    __hash__ = str.__hash__


def test_evil_method_element_never_crashes():
    from src.common.aggregate_value import judged_aggregate_method
    from src.common.alert_value import judged_alert_method
    from src.common.failure_value import failure_method_or_none
    from src.common.verdict_value import judged_verdict_method

    for methods in ({_EvilStr("run")}, frozenset({_EvilStr("run")}),
                    [_EvilStr("run")], (_EvilStr("run"),)):
        assert failure_method_or_none("run", methods) is None
        assert judged_alert_method("run", methods) is None
        assert judged_verdict_method("run", methods) is None
        assert judged_aggregate_method("run", methods) is None


def test_oversized_vocab_reads_unknown_and_scan_bounded():
    from src.common.aggregate_value import judged_aggregate_method
    from src.common.policy_value import exact_str_items, exact_str_member
    from src.common.report_value import judged_report_vocab
    from src.common.verdict_value import judged_verdict_method

    huge = ["m%d" % i for i in range(10001)] + ["run"]
    assert judged_verdict_method("run", huge) is None
    assert judged_aggregate_method("run", huge) is None
    assert judged_report_vocab("run", huge) == ""
    assert len(exact_str_items(["x"] * 100001)) == 100000
    assert exact_str_member("run", {"run"}) is True


def test_benign_exact_methods_keep():
    from src.common.aggregate_value import judged_aggregate_method
    from src.common.alert_value import judged_alert_method
    from src.common.failure_value import failure_method_or_none
    from src.common.verdict_value import judged_verdict_method

    for methods in ({"run"}, frozenset({"run"}), ["run"], ("run",)):
        assert failure_method_or_none("run", methods) == "run"
        assert judged_alert_method("run", methods) == "run"
        assert judged_verdict_method("run", methods) == "run"
        assert judged_aggregate_method("run", methods) == "run"
    assert failure_method_or_none("nope", {"run"}) is None
    assert judged_verdict_method("nope", {"run"}) is None
