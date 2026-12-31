"""Experience-check guards: ledger shapes fail closed."""
import pytest

from src.intelligence.correction import ExperienceLedger
from src.intelligence import IntelError

S = "space-a"


def _add(led, **kw):
    base = dict(key="k", text="rule", evidence_ref="e1", scope="build")
    base.update(kw)
    return led.add(S, **base)


def test_expires_judged_and_expired_not_candidate():
    led = ExperienceLedger()
    with pytest.raises(IntelError):
        _add(led, expires_at={"secret": "SEKRET"})
    with pytest.raises(IntelError):
        _add(led, expires_at="not-a-date")
    row = _add(led, expires_at="2000-01-01")
    assert row["status"] == "expired"
    assert led.list(S)[0]["status"] == "expired"
    # expired row does not create a conflict for a fresh candidate
    fresh = _add(led, text="other")
    assert fresh["conflict"] is False
    assert fresh["status"] == "candidate"


def test_fields_bounded_single_line_labels():
    led = ExperienceLedger()
    with pytest.raises(IntelError):
        _add(led, text="x" * 200000)
    with pytest.raises(IntelError):
        _add(led, key="k\nFAKE")
    with pytest.raises(IntelError):
        _add(led, key="k" * 201)
    with pytest.raises(IntelError):
        led.add("s" * 100000, key="k", text="t",
                evidence_ref="e", scope="build")
    row = _add(led, key=" k ", scope=" build ")
    assert row["key"] == "k" and row["scope"] == "build"
    conflict = _add(led, key="k", text="two")
    assert conflict["conflict"] is True


def test_tampered_row_never_fake_applied_or_secret():
    led = ExperienceLedger()
    _add(led)
    led._rows.append({
        "id": {"secret": "SEKRET"}, "space_id": S, "key": "k2",
        "text": ["SEKRET"], "evidence_ref": "e", "scope": "build",
        "expires_at": None, "status": "applied", "conflict": "false",
        "auto_applied": True, "extra": {"secret": "SEKRET"}})
    led._rows.append({
        "id": 99, "space_id": S, "key": "k3", "text": "ok",
        "evidence_ref": "e", "scope": "build", "expires_at": None,
        "status": "applied", "conflict": "false", "auto_applied": True})
    rows = led.list(S)
    assert "SEKRET" not in repr(rows)
    assert all(r["auto_applied"] is False for r in rows)
    assert all(r["status"] in ("candidate", "expired") for r in rows)
    assert all(isinstance(r["conflict"], bool) for r in rows)


def test_bad_rows_do_not_crash_list_or_add():
    led = ExperienceLedger()
    led._rows = [{"space_id": S}, "junk", None, 42]
    assert led.list(S) == []
    row = _add(led)
    assert row["status"] == "candidate"
    led2 = ExperienceLedger()
    led2._rows = "junkstring"
    assert led2.list(S) == []
    assert _add(led2)["key"] == "k"


def test_tampered_id_counter_never_duplicate_or_garbage():
    led = ExperienceLedger()
    led._ids = iter(["x", "x", True, 1, 1])
    ids = [_add(led, key=f"k{i}")["id"] for i in range(4)]
    assert all(isinstance(i, int) and not isinstance(i, bool) and i >= 1
               for i in ids)
    assert len(set(ids)) == len(ids)
