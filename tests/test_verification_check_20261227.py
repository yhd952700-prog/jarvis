"""verification-check 2026-12-27 guards.

Residual faces of src/ai/verification.py (dual-engine verdict
adapter already judged in verdict-check, not redone): fake
success flags, garbage criteria, tampered experience payloads,
one bad stored row killing retrieve, fake store success.
"""
from src.ai.verification import (
    ExperienceEngine,
    ExperienceEntry,
    VerificationEngine,
    Verdict,
)


def test_false_string_and_container_success_not_verified():
    e = VerificationEngine()
    assert e.verify({"success": "false"})["verdict"] == Verdict.FAILED
    assert e.verify({"success": {"secret": "S"}})["verdict"] != Verdict.VERIFIED
    assert e.verify({"failed": "true"})["verdict"] == Verdict.FAILED
    assert e.verify({"failed": "false"})["verdict"] == Verdict.VERIFIED


def test_garbage_criteria_unknown_not_crash_not_verified():
    e = VerificationEngine()
    for criteria in ("a", ["a"], 3):
        out = e.verify({"success": True, "output": {"a": 1}}, criteria=criteria)
        assert out["verdict"] == Verdict.UNKNOWN
        assert out["score"] == 0.0


def test_extract_judges_shapes():
    eng = ExperienceEngine(memory_kernel=object())
    entry = eng.extract(
        {"verdict": {"secret": "S"}},
        {"tags": "alpha", "owner": {"secret": "S"},
         "summary": {"secret": "S"}, "id": {"secret": "S"}},
    )
    assert isinstance(entry.id, str) and "secret" not in entry.id
    assert isinstance(entry.summary, str) and "secret" not in entry.summary
    assert entry.tags == []
    assert entry.owner == "system"
    assert entry.verdict == "unknown"
    entry2 = eng.extract("junk", "junk")
    assert entry2.verdict == "unknown" and entry2.tags == []


def test_from_payload_tampered_no_crash_no_char_split():
    entry = ExperienceEntry.from_payload({
        "id": "1", "summary": "s", "verdict": "verified",
        "tags": "alpha", "created_at": "junk",
        "context": "junk", "owner": {"secret": "S"},
    })
    assert entry.tags == [] and entry.context == {}
    assert entry.owner == "system"
    assert entry.created_at.tzinfo is not None
    bad = ExperienceEntry.from_payload({"__type__": "experience"})
    assert bad.id and bad.verdict == "unknown"


def test_store_fake_success_and_tag_split():
    class BadMem:
        def store(self, **kwargs):
            return False

    eng = ExperienceEngine(memory_kernel=BadMem(),
                           space_id={"secret": "S"})
    assert eng._space_id == ""
    entry = ExperienceEntry(id="e1", summary="s", verdict="verified",
                            tags="alpha")
    assert eng.store(entry) is False
    assert "a" not in entry.tags


def test_retrieve_one_bad_row_and_string_tags():
    class Row:
        def __init__(self, value, tags):
            self.value = value
            self.tags = tags

    class Mem:
        def scope_filter(self, *args, **kwargs):
            return [
                Row({"__type__": "experience", "id": "bad"}, {"experience"}),
                Row({"__type__": "experience", "id": "ok", "summary": "s",
                     "verdict": "verified",
                     "created_at": "2026-01-01T00:00:00"},
                    {"experience"}),
                Row("junk", "junk"),
            ]

    eng = ExperienceEngine(memory_kernel=Mem())
    got = eng.retrieve()
    assert [e.id for e in got] == ["ok", "bad"] or [e.id for e in got] == ["bad", "ok"]
    assert eng.retrieve(tags="experience") == []
    assert len(eng.retrieve(tags=["experience"])) == 2
