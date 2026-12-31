"""Notification-check 2026-12-27 guards: exact/secret/bounded
shapes in notify_value + a2a notice outward/ownership faces."""
import pytest

from src.common import notify_value as nv

SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self, *a, **k):
        return SECRET

    def replace(self, *a, **k):
        return SECRET


class EvilDict(dict):
    def get(self, k, d=None):
        return SECRET if k in ("title", "body", "owner", "id") else d


class EvilList(list):
    def __len__(self):
        return 1

    def __iter__(self):
        return iter([0] * 100000)


class EvilInt(int):
    def __lt__(self, other):
        return False


def test_evil_subclass_hooks_never_run():
    assert nv.notice_title_or_none(EvilStr("hi")) is None
    assert nv.notice_body_or_none(EvilStr("hi")) is None
    assert nv.notice_owner_or_none(EvilStr("me")) is None
    assert nv.push_identity_or_none(EvilStr("x")) is None
    assert nv.subscription_key_or_none(
        EvilStr("A" * 20), min_len=16, max_len=64) is None
    assert nv.vapid_subject_or_none(EvilStr("a@b.com")) is None
    assert nv.shorten_text_or_none(EvilStr("hi")) is None
    assert nv.push_payload_or_none(
        EvilDict(title="t", body="b")) is None
    assert nv.notice_text_or_empty(EvilStr("hi")) == ""
    assert nv.push_sent_count(EvilInt(-5)) == 0
    assert type(nv.push_sent_count(3)) is int
    assert nv.shorten_units_or_none({"units": EvilList([0])}, 5) is None
    assert nv.shorten_units_or_none({"units": [EvilInt(0)]}, 5) is None
    assert nv.shorten_units_or_none(EvilDict(units=[0]), 5) is None


def test_secret_shaped_text_refused():
    assert nv.notice_title_or_none(SECRET) is None
    assert nv.notice_body_or_none("x " + SECRET) is None
    assert nv.notice_owner_or_none(SECRET) is None
    assert nv.notice_id_or_none(SECRET) is None
    assert nv.notice_text_or_empty(SECRET) == ""
    assert nv.push_payload_or_none({"title": SECRET, "body": "b"}) is None
    wire = nv.push_payload_or_none(
        {"title": "t", "body": "b", "url": "/x#" + SECRET,
         "tag": SECRET})
    assert wire == {"title": "t", "body": "b"}
    assert nv.shorten_text_or_none(SECRET) is None
    assert nv.push_field_text(SECRET) == ""
    assert nv.push_reason_or_empty(SECRET) == ""
    assert nv.approval_id_or_none(SECRET) is None
    # legit text still passes
    assert nv.notice_title_or_none("搞定了") == "搞定了"
    assert nv.notice_body_or_none("结果在桌面。") == "结果在桌面。"


def test_unbounded_and_outward_shape():
    assert nv.notice_title_or_none(" " * 200000 + "hi") is None
    assert nv.notice_text_or_empty("x" * 100000) == ""
    assert nv.notice_text_or_empty("bad\u202etitle") == ""
    assert nv.notice_text_or_empty("line1\nline2") == "line1\nline2"
    assert nv.push_sent_count(10 ** 9) == 0


def test_a2a_notice_out_whitelist_and_ownership():
    from src.gateway import a2a

    row = {"id": "n1", "kind": "done", "title": "t", "body": "b",
           "owner": "me", "bot_id": "", "event": "task_done",
           "created_at": "2026-12-27T00:00:00Z", "acked": False,
           "api_key": SECRET, "extra": {"k": SECRET}}
    out = a2a._notice_out(row)
    assert SECRET not in repr(out)
    assert "api_key" not in out and "extra" not in out
    assert out["title"] == "t" and out["acked"] is False
    # evil stored owner eq must not claim ownership
    class EvilOwner(str):
        def __eq__(self, other):
            return True

        __hash__ = str.__hash__

    assert a2a._notice_belongs_to(
        {"owner": EvilOwner("other")}, "me", False) is False
    assert a2a._notice_belongs_to({"owner": "me"}, "me", False) is True
    assert a2a._notice_belongs_to({"owner": ""}, "", "false") is False


def test_push_notice_kind_event_exact(monkeypatch):
    from src.gateway import a2a

    class EvilKind(str):
        def __eq__(self, other):
            return True

        __hash__ = str.__hash__

    with pytest.raises(ValueError):
        a2a.push_notice(EvilKind("banana"), "t", "b")
    with pytest.raises(ValueError):
        a2a.report_done({"k": SECRET}, "桌面")


def test_notice_state_strict_bounded(tmp_path, monkeypatch):
    from src.gateway import a2a

    path = tmp_path / "state.json"
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(path))
    path.write_text(
        '{"notifications": [], "notifications": [{"id": "x"}]}',
        encoding="utf-8")
    with pytest.raises(a2a.NoticeStateCorruptError):
        a2a._load_notice_state()
    path.write_text('{"notifications": [{"id": NaN}]}', encoding="utf-8")
    with pytest.raises(a2a.NoticeStateCorruptError):
        a2a._load_notice_state()
