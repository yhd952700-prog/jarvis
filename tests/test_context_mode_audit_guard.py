from src.common.context_value import (
    judged_tool_output_admission,
    tool_output_may_enter_context,
)


def test_small_output_may_inline():
    assert judged_tool_output_admission(
        raw_chars=1200, indexed=False, summary_chars=0) == "inline"
    assert tool_output_may_enter_context(
        raw_chars=4096, indexed=False, summary_chars=0) is True


def test_large_output_only_as_indexed_summary():
    assert judged_tool_output_admission(
        raw_chars=56000, indexed=True, summary_chars=900) == "summary_only"
    # Large raw output never inlines, indexed or not.
    assert judged_tool_output_admission(
        raw_chars=56000, indexed=True, summary_chars=0) is None
    assert judged_tool_output_admission(
        raw_chars=56000, indexed=False, summary_chars=900) is None
    # Summary must stay small and far below the raw size.
    assert judged_tool_output_admission(
        raw_chars=56000, indexed=True, summary_chars=4096) is None
    assert judged_tool_output_admission(
        raw_chars=5000, indexed=True, summary_chars=2000) is None


def test_garbage_never_admitted():
    for bad in (None, True, "56000", 0, -1, 10**9):
        assert judged_tool_output_admission(
            raw_chars=bad, indexed=True, summary_chars=10) is None
    assert judged_tool_output_admission(
        raw_chars=100, indexed="yes", summary_chars=0) is None
    assert judged_tool_output_admission(
        raw_chars=100, indexed=False, summary_chars=True) is None
    assert tool_output_may_enter_context(
        raw_chars=None, indexed=None, summary_chars=None) is False


def test_boundary_and_summary_rules():
    # One char over the inline cap already needs the indexed route.
    assert judged_tool_output_admission(
        raw_chars=4097, indexed=False, summary_chars=0) is None
    assert judged_tool_output_admission(
        raw_chars=4097, indexed=True, summary_chars=512) == "summary_only"
    # A summary riding along with small output is not double-counted.
    assert judged_tool_output_admission(
        raw_chars=100, indexed=True, summary_chars=50) == "inline"
