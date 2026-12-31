"""ci-check-cluster-a53: evil str/list hooks never run on
security-evidence / journal / throttle judgement faces.

isinstance(str) then strip()/len()/startswith() let an evil subclass
decide whether judgement crashes; exact-type judgement reads garbage
defaults instead. Normal values unchanged.
"""
from src.common import journal_value as j
from src.common import security_evidence_value as s
from src.common import throttle_value as t
from src.common.policy_value import single_line_or_none


class EvilStr(str):
    def _boom(self, *a, **k):
        raise RuntimeError("evil hook")

    __len__ = _boom
    __iter__ = _boom
    __bool__ = _boom
    __contains__ = _boom
    __getitem__ = _boom
    strip = lstrip = rstrip = lower = upper = _boom
    startswith = endswith = split = replace = _boom


class EvilList(list):
    def _boom(self, *a, **k):
        raise RuntimeError("evil hook")

    __len__ = _boom
    __iter__ = _boom
    __bool__ = _boom
    __getitem__ = _boom


EVIL = EvilStr("x")


def test_security_evidence_faces_read_garbage():
    assert s.field_or_empty(EVIL) == ""
    assert s.name_or_empty(EVIL) == ""
    assert s.token_or_empty(EVIL) == ""
    assert s.digest_or_empty(EVIL) == ""
    assert s.stamp_or_empty(EVIL) == ""
    assert s.pubkey_id_or_none(EVIL) is None
    assert s.provider_name_judged(EVIL) == ""


def test_journal_and_policy_faces_read_garbage():
    assert single_line_or_none(EVIL, 64) is None
    assert j.execution_id_or_none(EVIL) is None
    assert j.task_name_or_none(EVIL) is None
    assert j.idempotency_key_or_none(EVIL) is None
    assert j.artifact_path_or_none(EVIL) is None
    assert j.event_type_or_none(EVIL) is None
    assert j.log_field_key_or_none(EVIL) is None


def test_throttle_faces_read_garbage():
    assert t.judged_scopes(EVIL) == []
    assert t.judged_scopes([EVIL, "ok"]) == ["ok"]
    assert t.judged_paths(EVIL) == ()
    assert t.judged_paths([EVIL, "/ok"]) == ("/ok",)
    assert t.judged_text(EVIL) is None
    assert t.judged_throttle_key(EVIL) == ""
    assert t.judged_scopes(EvilList(["x"])) == []


def test_normal_values_unchanged():
    assert s.field_or_empty(" abc ") == "abc"
    assert s.name_or_empty("a.b-1") == "a.b-1"
    assert s.digest_or_empty("A" * 64) == "a" * 64
    assert s.provider_name_judged(" Foo ") == "foo"
    assert j.execution_id_or_none("exec-1") == "exec-1"
    assert j.event_type_or_none("task.done") == "task.done"
    assert t.judged_scopes("read") == ["read"]
    assert t.judged_paths("/etc") == ("/etc",)
    assert t.judged_text("hi") == "hi"
    assert t.judged_throttle_key("k") == "k"
