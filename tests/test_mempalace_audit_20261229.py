"""MemPalace audit guard: provenance may claim verbatim only
for exact raw/verbatim modes; compressed/summary/garbage never."""
from src.common.memory_value import (
    judged_memory_provenance, provenance_may_claim_verbatim)


def test_exact_raw_modes_claim_verbatim():
    assert judged_memory_provenance("verbatim") == "verbatim"
    assert judged_memory_provenance("raw") == "raw"
    assert provenance_may_claim_verbatim("verbatim") is True
    assert provenance_may_claim_verbatim("raw") is True


def test_lossy_modes_never_claim_verbatim():
    for mode in ("aaak", "compressed", "summary", "extract"):
        assert judged_memory_provenance(mode) == mode
        assert provenance_may_claim_verbatim(mode) is False


def test_garbage_and_variants_read_none():
    for bad in (None, True, 1, "VERBATIM", " verbatim", "ｖerbatim",
                "verbatim ", "", ["raw"]):
        assert judged_memory_provenance(bad) is None
        assert provenance_may_claim_verbatim(bad) is False


def test_evil_str_subclass_refused():
    class Evil(str):
        pass
    assert judged_memory_provenance(Evil("raw")) is None
    assert provenance_may_claim_verbatim(Evil("raw")) is False
