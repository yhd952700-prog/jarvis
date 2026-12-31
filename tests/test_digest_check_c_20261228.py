"""Digest-check-c guards: giant/evil shapes never crash, secret or
invisible text never rides a digest, shadow vocab reads true word,
duplicate rows count once, package paths are judged relpaths."""
import time

from src.common.digest_value import digest_epoch_or_none, digest_rows, digest_text
from src.gateway.skill_share import _package_digest
from src.tasks.routines import (
    TRIGGER_SCHEDULE, build_daily_digest_text, send_missed_routines_digest)

SECRET = "sk-" + "1234567890abcdefghij"


class _Store:
    def __init__(self, rows, runs=None):
        self.rows = rows
        self.runs = runs or []
        self.claimed = []

    def list_routines(self, **kw):
        return self.rows

    def list_runs(self, *a, **kw):
        return self.runs

    def claim_missed_digest(self, occurrence):
        self.claimed.append(occurrence)
        return True

    def release_missed_digest(self, occurrence):
        pass


def test_epoch_giant_evil_and_negative_zero():
    assert digest_epoch_or_none(10 ** 400) is None
    assert digest_epoch_or_none(-0.0) == 0.0
    assert str(digest_epoch_or_none(-0.0)) == "0.0"

    class EvilInt(int):
        def __float__(self):
            raise RuntimeError("boom")

    assert digest_epoch_or_none(EvilInt(5)) is None
    assert digest_epoch_or_none(5) == 5.0


def test_text_secret_invisible_evil_never_rides():
    assert digest_text(SECRET) == ""
    assert digest_text("s,k-" + "1234567890abcdefghij") == ""
    assert digest_text("hello\u202eevil") == ""
    assert digest_text("hello\ue000evil") == ""
    assert digest_text("100% coverage café") == "100% coverage café"

    class EvilStr(str):
        def strip(self):
            return SECRET

    assert digest_text(EvilStr("hello")) == ""


def test_rows_exact_bounded_garbage_prefix():
    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("boom")

    assert digest_rows(EvilList([{"a": 1}])) == []
    rows = ["junk"] * 5000 + [{"name": "real"}]
    assert digest_rows(rows) == [{"name": "real"}]
    assert len(digest_rows([{"a": 1}] * 200000)) <= 1000


def test_daily_owner_shadow_vocab_and_secret():
    now = time.time()
    rows = [
        {"name": "OTHER", "routine_id": "r1", "next_run_at": now,
         "owner_account_id": "mallory", "action_kind": "x"},
        {"name": SECRET, "routine_id": "r2", "next_run_at": now,
         "owner_account_id": "owner", "action_kind": "x"},
        {"name": "selfdigest", "routine_id": "r3", "next_run_at": now,
         "owner_account_id": "owner",
         "action_kind": "ｄａｉｌｙ＿ｄｉｇｅｓｔ"},
        {"name": "job", "routine_id": "r4",
         "next_run_at": now + 86400 * 3,
         "owner_account_id": "owner", "action_kind": "x"},
    ]
    store = _Store(rows, runs=[{"status": "ＦＡＩＬＥＤ",
                                "result_text": "boom"}])
    text = build_daily_digest_text(store, "owner")
    assert "OTHER" not in text
    assert SECRET not in text
    assert "selfdigest" not in text
    assert "boom" in text


def test_missed_shadow_trigger_duplicates_giant():
    sent = []
    row = {"trigger_type": "ｓｃｈｅｄｕｌｅ", "enabled": True,
           "next_run_at": 1, "routine_id": "r", "name": "n"}
    out = send_missed_routines_digest(
        _Store([row, dict(row), dict(row)]), now=2000000000,
        notify=lambda t: sent.append(t) or True)
    assert out["status"] == "digested" and out["count"] == 1
    assert len(sent) == 1
    giant = {"trigger_type": TRIGGER_SCHEDULE, "enabled": True,
             "next_run_at": 10 ** 400, "routine_id": "r", "name": "n"}
    out = send_missed_routines_digest(
        _Store([giant]), now=2000000000, notify=lambda t: True)
    assert out["status"] == "skipped"


def test_package_paths_keys_size_duplicates():
    good = {"path": "a/b.txt", "sha256": "a" * 64, "size": 3}
    assert len(_package_digest([good])) == 64
    for path in ("../evil", "/etc/passwd", "a/b:c", "a/CON.txt",
                 "a/file.", "./a.txt", "a//b.txt", "%2e%2e/evil",
                 "&#97;.txt", "a\\b.txt", "C:/evil"):
        assert _package_digest([dict(good, path=path)]) == "", path
    assert _package_digest([dict(good, size=10 ** 400)]) == ""
    assert _package_digest([dict(good, api_key=SECRET)]) == ""
    assert _package_digest([dict(good, **{"ｓｉｚｅ": 999})]) == ""
    dup = [dict(good, path="A.txt"),
           dict(good, path="a.txt", sha256="b" * 64)]
    assert _package_digest(dup) == ""
    shadow_dup = [dict(good, path="a.txt"),
                  dict(good, path="Ａ.txt", sha256="b" * 64)]
    assert _package_digest(shadow_dup) == ""
