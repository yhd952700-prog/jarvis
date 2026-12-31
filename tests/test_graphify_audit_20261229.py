"""Graphify audit guard: edge provenance judgement.

Graphify tags every edge EXTRACTED (explicit in source)
or INFERRED (resolved by the tool). Jarvis graph edges
had no provenance authority: an inferred connection could
present as source fact. Sole authority graph_value.
"""
from src.common.graph_value import (
    edge_may_present_as_fact,
    judged_edge_provenance,
)


def test_exact_provenance_only():
    assert judged_edge_provenance("EXTRACTED") == "EXTRACTED"
    assert judged_edge_provenance("INFERRED") == "INFERRED"
    for bad in ("extracted", "Extracted", " EXTRACTED",
                "EXTRACTED ", "ＥＸＴＲＡＣＴＥＤ", "inferred",
                "", None, True, 1, b"EXTRACTED", ["EXTRACTED"]):
        assert judged_edge_provenance(bad) is None, bad


def test_inferred_never_fact():
    assert edge_may_present_as_fact("EXTRACTED") is True
    assert edge_may_present_as_fact("INFERRED") is False


def test_garbage_never_fact():
    for bad in ("extracted", "", None, True, 0, "FACT"):
        assert edge_may_present_as_fact(bad) is False, bad


def test_row_provenance_field():
    from src.common.graph_value import judged_edge_row_provenance
    assert judged_edge_row_provenance(
        {"provenance": "INFERRED"}) == "INFERRED"
    assert judged_edge_row_provenance({}) is None
    assert judged_edge_row_provenance(
        {"provenance": "extracted"}) is None
    assert judged_edge_row_provenance("INFERRED") is None
    assert judged_edge_row_provenance(None) is None
