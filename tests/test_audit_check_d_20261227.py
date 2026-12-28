import json
import time

import pytest

from src.ai import audit as ai_audit
from src.audit.export import export_jsonl
from src.audit.models import AuditLogEvent
from src.audit.store import LegacyJsonAuditStore
from src.common import audit_value as av

SECRET = "sk-FAKESECRET1234567890"


class EvilStr(str):
    def strip(self, *a, **k):
        return SECRET

    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("x")


class EvilDict(dict):
    def items(self):
        return [("api_key", SECRET)]


class EvilList(list):
    def __iter__(self):
        return iter([SECRET])


def test_exact_shapes_no_evil_hooks():
    assert av.token_or_none(EvilStr("ok")) is None
    assert av.text_or_none(EvilStr("ok")) is None
    assert av.message_or_none(EvilStr("ok")) is None
    assert av.vocab_or_none(EvilStr("banana"), ("low", "high")) is None
    assert av.details_copy_or_none(EvilDict({"a": 1})) is None
    assert av.details_copy_or_none({"a": EvilList([1])}) is None
    assert av.export_redact_or_none(EvilDict({"a": 1})) is None
    assert av.export_redact_or_none(EvilList([1])) is None
    assert av.projection_redact(EvilDict({"a": 1})) == "[unsupported]"
    assert av.token_or_none(SECRET) is None
    assert av.export_redact_or_none({SECRET: 1}) is None
    assert av.export_redact_or_none({"n": 10 ** 5000}) is None
    assert av.export_redact_or_none({"m": "\ud800"}) is None


def _event():
    return AuditLogEvent("e1", "error", time.time(), "src", message="hi")


def test_store_envelope_duplicate_keys_fail_closed(tmp_path):
    path = tmp_path / "e.json"
    ev = _event().to_dict()
    for raw in (
        '{"version":1,"hash_alg":null,"hash_chain":null,"events":{"e1":'
        + json.dumps(ev) + '},"events":{}}',
        json.dumps({"version": 999, "saved_at": "junk",
                    "extra_key": SECRET, "hash_alg": None,
                    "hash_chain": None, "events": {"e1": ev}}),
        json.dumps({"version": 1, "saved_at": "junk", "hash_alg": None,
                    "hash_chain": None, "events": {"e1": ev}}),
    ):
        path.write_text(raw)
        with pytest.raises(ValueError):
            LegacyJsonAuditStore(str(path))


def test_store_emit_subclass_property_never_rides(tmp_path):
    store = LegacyJsonAuditStore(str(tmp_path / "e.json"))

    class Sub(AuditLogEvent):
        @property
        def event_id(self):
            return SECRET

    ev = object.__new__(Sub)
    ev.__dict__.update(event_id="x", event_type="error",
                       timestamp=time.time(), source="s", user_id=None,
                       session_id=None, severity="low", status="success",
                       message="", details={}, request_id=None,
                       trace_id=None, extra={})
    with pytest.raises(ValueError):
        store.emit(ev)
    assert store.list() == []
    # Mutated exact event is re-judged/copied on emit.
    good = _event()
    store.emit(good)
    good.message = SECRET
    assert store.get("e1").message == "hi"


def test_export_bounded_and_neutral():
    consumed = [0]

    def gen():
        for i in range(2_000_000):
            consumed[0] += 1
            yield {"event_id": str(i)}

    with pytest.raises(ValueError):
        export_jsonl(gen())
    assert consumed[0] <= 1_000_001
    for bad in ([{"event_id": "a", "n": 10 ** 5000}],
                [{"event_id": "a", "m": "\ud800"}],
                [{SECRET: 1, "event_id": "a"}]):
        with pytest.raises(ValueError):
            export_jsonl(bad)


def test_ai_emit_reason_redacted(monkeypatch):
    import src.kernels.audit as kernels

    captured = {}
    monkeypatch.setattr(kernels, "log_event",
                        lambda **kw: captured.update(kw))
    assert ai_audit.emit("act", module="mod",
                         reason="password=" + SECRET) is True
    assert SECRET not in json.dumps(captured)
    assert ai_audit.emit(EvilStr("act"), module="mod") is False
