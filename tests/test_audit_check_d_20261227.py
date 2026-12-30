import json

from src.ai import audit as ai_audit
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


def test_ai_emit_reason_redacted(monkeypatch):
    import src.kernels.audit as kernels

    captured = {}
    monkeypatch.setattr(kernels, "log_event",
                        lambda **kw: captured.update(kw))
    assert ai_audit.emit("act", module="mod",
                         reason="password=" + SECRET) is True
    assert SECRET not in json.dumps(captured)
    assert ai_audit.emit(EvilStr("act"), module="mod") is False
