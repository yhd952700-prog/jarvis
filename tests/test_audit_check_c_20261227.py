import json
import pytest
from src.audit.export import export_jsonl
from src.audit.models import AuditLogEvent, auth_event, system_event
from src.audit.store import LegacyJsonAuditStore


def _store(tmp_path):
    return LegacyJsonAuditStore(str(tmp_path / "e.json"))


def test_kwargs_not_silently_dropped(tmp_path):
    s = _store(tmp_path)
    eid = s.emit_simple("login", "auth", user_id="u1",
                        session_id="sess-1", extra={"k": "v"})
    e = s.get(eid)
    assert e.session_id == "sess-1" and e.extra == {"k": "v"}
    with pytest.raises(ValueError):
        s.emit_simple("login", "auth", bogus="x")
    a = auth_event("login", "u1", True, session_id="s2", extra={"a": 1})
    assert a.session_id == "s2" and a.extra == {"a": 1}
    with pytest.raises(ValueError):
        auth_event("login", "u1", True, bogus=1)
    with pytest.raises(ValueError):
        system_event("boot", "sys", bogus=1)


def test_filter_garbage_never_widens(tmp_path):
    s = _store(tmp_path)
    s.emit_simple("login", "auth")
    s.emit_simple("login", "auth", user_id="u1")
    assert s.filter_by_user("u1")[0].user_id == "u1"
    for bad in (None, "", ["u1"], "u1 x"):
        assert s.filter_by_user(bad) == []
    assert s.filter_by_type(["login"]) == []
    assert s.filter_by_severity("bogus") == []
    assert s.filter_by_status("false") == []


def test_mutated_event_never_rides_or_crashes(tmp_path):
    s = _store(tmp_path)
    eid = s.emit_simple("login", "auth", user_id="u1")
    e = s.get(eid)
    e.event_type = ["secret-type"]
    with pytest.raises(ValueError):
        e.to_dict()
    with pytest.raises(ValueError):
        s.get_stats()
    e.event_type = "login"; e.timestamp = float("nan")
    with pytest.raises(ValueError):
        e.to_dict()


def test_from_dict_never_invents_identity():
    base = {"event_id": "e1", "event_type": "login",
            "timestamp": 1700000000.0, "source": "auth"}
    assert AuditLogEvent.from_dict(dict(base)).event_id == "e1"
    for drop in ("event_id", "timestamp", "event_type", "source"):
        bad = {k: v for k, v in base.items() if k != drop}
        with pytest.raises(ValueError):
            AuditLogEvent.from_dict(bad)
    with pytest.raises(ValueError):
        AuditLogEvent.from_dict({**base, "unknown_secret": "x"})


def test_export_duplicates_and_exc_secret():
    with pytest.raises(ValueError):
        export_jsonl([{"event_id": "1"}, {"event_id": "1"}])
    class Bad:
        def to_dict(self):
            raise RuntimeError("token=SECRET999")
    with pytest.raises(ValueError) as ei:
        export_jsonl([Bad()])
    assert "SECRET999" not in str(ei.value)


def test_load_bounded_hash_chain(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text(json.dumps({"events": {}, "hash_alg": "sha256",
                             "hash_chain": ["x" * 100000]}))
    with pytest.raises(ValueError):
        LegacyJsonAuditStore(str(p))
