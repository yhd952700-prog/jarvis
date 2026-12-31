"""faststream single-exit guard, Hughes 2026-12-30 patrol8."""
from src.common.faststream_spec import faststream_spec_check


def test_faststream_spec_check_builds_asyncapi():
    out = faststream_spec_check("orders.created, orders.shipped\nbilling.paid")
    assert out is not None
    assert out["provider"] == "faststream"
    assert out["subject_count"] == 3
    assert out["channel_count"] == 3
    assert out["operation_count"] == 3
    assert out["asyncapi"] == "3.0.0"
    assert out["subjects"] == [
        "orders.created", "orders.shipped", "billing.paid"]


def test_faststream_spec_check_rejects_bad_input():
    assert faststream_spec_check("") is None
    assert faststream_spec_check("bad subject") is None
    assert faststream_spec_check("a,a") is None
    assert faststream_spec_check("orders..created") is None
    assert faststream_spec_check(".orders") is None
    assert faststream_spec_check("orders.") is None
    assert faststream_spec_check(None) is None
