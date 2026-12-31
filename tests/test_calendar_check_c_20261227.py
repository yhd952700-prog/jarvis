"""calendar-check-c：调用方 verdict 回填 + 网关账号集残留守卫。

verdict 回填未判定：bogus action 照过 validate（空标题/倒置
入库）、fake empty 藏自己日程、upsert bogus IndexError、
insert_new 造重复、extra_count=999 扩删、import_row bogus
崩 dtstart、raise source 容器 repr 回吐 secret；evil str/
datetime 子类钩子崩且 secret 外抛；重复 id 原始
IntegrityError；账号集无界/dict 拆键；网关 subtree 裸串
逐字拆 + is_root="false" 读根。判定扩唯一权威
calendar_value，TS 核心仍是判定权威，对账只拒自相矛盾。
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

import src.dual_engine.calendar_store_judgement as judgement
from src.calendar_ledger.calendar_store import (
    CalendarEvent,
    CalendarStore,
    sync_caldav,
)

S = "SECRETXYZ"
NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def fake_judge(monkeypatch):
    def install(fn):
        monkeypatch.setattr(judgement, "judge", fn)
    return install


def proceed(method, envelope, facts):
    return {"action": "proceed"}


def test_validate_verdict_reconciled(tmp_path, fake_judge):
    store = CalendarStore(tmp_path / "a.db")
    fake_judge(lambda m, e, f: {"action": "bogus", "api_key": S})
    with pytest.raises(TypeError) as exc:
        store.create("t", NOW, NOW - timedelta(hours=1),
                     account_id="alice")
    assert S not in str(exc.value)
    with pytest.raises(TypeError):
        store.create("", NOW, account_id="alice")
    # fake refuse on a valid event is self-contradictory
    fake_judge(lambda m, e, f: {"action": "refuse_title"})
    with pytest.raises(TypeError):
        store.create("t", NOW, account_id="alice")
    # true refuse still refuses, true proceed still works
    def honest(m, e, f):
        if f.get("title_empty"):
            return {"action": "refuse_title"}
        if f.get("end_before_start"):
            return {"action": "refuse_range"}
        return {"action": "proceed"}
    fake_judge(honest)
    with pytest.raises(ValueError):
        store.create("", NOW, account_id="alice")
    with pytest.raises(ValueError):
        store.create("t", NOW, NOW - timedelta(hours=1),
                     account_id="alice")
    store.create("t", NOW, account_id="alice")
    assert len(store.list(account_ids=["alice"])) == 1


def test_account_set_verdict_reconciled(tmp_path, fake_judge):
    store = CalendarStore(tmp_path / "a.db")
    fake_judge(proceed)
    store.create("t", NOW, account_id="alice")
    fake_judge(lambda m, e, f: {"action": "empty"}
               if f.get("phase") == "account_set"
               else {"action": "proceed"})
    with pytest.raises(TypeError):
        store.list(account_ids=["alice"])
    fake_judge(lambda m, e, f: {"action": "proceed"})
    with pytest.raises(TypeError):
        store.list(account_ids=[])
    assert store.list(account_ids=["bob"]) == []
    assert len(store.list(account_ids=["alice"])) == 1


def test_upsert_verdict_reconciled(tmp_path, fake_judge):
    store = CalendarStore(tmp_path / "a.db")
    fake_judge(lambda m, e, f: {"action": "bogus"}
               if f.get("phase") == "upsert"
               else {"action": "proceed"})
    with pytest.raises(TypeError):
        store.upsert_imported(CalendarEvent(
            id="", title="t", start=NOW, uid="u1",
            account_id="alice"))
    fake_judge(lambda m, e, f: {"action": "insert_new"}
               if f.get("phase") == "upsert"
               else {"action": "proceed"})
    with pytest.raises(TypeError):
        store.upsert_imported(CalendarEvent(
            id="", title="t", start=NOW, uid="u1",
            account_id="alice"))
    # extra_count must equal match_count - 1 exactly
    fake_judge(proceed)
    store.create("old", NOW, uid="u1", account_id="alice")
    fake_judge(lambda m, e, f: {"action": "update_keep",
                                "extra_count": 999}
               if f.get("phase") == "upsert"
               else {"action": "proceed"})
    with pytest.raises(TypeError):
        store.upsert_imported(CalendarEvent(
            id="", title="new", start=NOW, uid="u1",
            account_id="alice"))


def test_import_and_raise_verdict(tmp_path, fake_judge):
    store = CalendarStore(tmp_path / "a.db")
    fake_judge(lambda m, e, f: {"action": "bogus"}
               if f.get("phase") == "import_row"
               else {"action": "proceed"})
    ics = (b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\n"
           b"UID:u9\r\nSUMMARY:hi\r\nEND:VEVENT\r\n"
           b"END:VCALENDAR\r\n")
    pytest.importorskip("icalendar")
    with pytest.raises(TypeError):
        store.import_ics(ics, account_id="alice")
    fake_judge(lambda m, e, f: {"action": "raise",
                                "source": {"api_key": S}})
    with pytest.raises(TypeError) as exc:
        store.create("t", NOW, account_id="alice")
    assert S not in str(exc.value)
    # oversized .ics refused before parse
    fake_judge(proceed)
    with pytest.raises(ValueError):
        store.import_ics(b"x" * (5 * 1024 * 1024 + 1),
                         account_id="alice")


def test_evil_shapes_and_dup_id(tmp_path, fake_judge):
    def honest(m, e, f):
        if f.get("phase") == "account_set":
            return {"action": "empty" if f["filtered"]
                    and f["account_count"] == 0 else "proceed"}
        return {"action": "proceed"}
    fake_judge(honest)
    store = CalendarStore(tmp_path / "a.db")

    class EvilStr(str):
        def strip(self, *a):
            raise RuntimeError(S)

    class EvilDT(datetime):
        @property
        def tzinfo(self):
            raise RuntimeError(S)

    with pytest.raises(ValueError) as exc:
        store.create(EvilStr("t"), NOW, account_id="alice")
    assert S not in str(exc.value)
    with pytest.raises(ValueError) as exc:
        store.create("t", EvilDT(2027, 1, 1), account_id="alice")
    assert S not in str(exc.value)
    with pytest.raises(ValueError):
        store.add({"title": "t"})
    store.add(CalendarEvent(id="dup", title="t", start=NOW,
                            account_id="alice"))
    with pytest.raises(ValueError):
        store.add(CalendarEvent(id="dup", title="t2", start=NOW,
                                account_id="alice"))
    # account set bounded, dict does not split keys
    assert store.list(account_ids={"alice": 1}) == []
    assert len(store.list(
        account_ids=[f"a{i}" for i in range(5000)])) == 0


def test_gateway_account_sets_judged():
    from src.gateway.calendar_ledger import (
        _visible_accounts,
        _writable_accounts,
    )

    class Ctx:
        subtree = "alice"
        is_root = "false"
        principal = "alice"

    assert _visible_accounts(Ctx()) == ["alice"]
    assert _writable_accounts(Ctx()) == ["alice"]

    class Root:
        subtree = ["root", "alice", {"api_key": S}]
        is_root = True
        principal = "root"

    assert _visible_accounts(Root()) == ["root", "alice", ""]
    assert _writable_accounts(Root()) == ["root", "alice", ""]


def test_caldav_entry_judged():
    with pytest.raises(ValueError):
        sync_caldav("file:///etc/passwd", "u", "p",
                    account_id="alice")
    with pytest.raises(ValueError):
        sync_caldav("https://user:pass@example.com/cal", "u", "p",
                    account_id="alice")
    with pytest.raises(ValueError):
        sync_caldav("https://example.com/cal", "u", "p",
                    store=object(), account_id="alice")
