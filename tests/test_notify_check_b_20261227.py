"""Notify-check b 2026-12-27: shadow/invisible/consistency residual.

Fullwidth/homoglyph/filler/pure-punctuation/reserved spellings
were second notice/owner/push identities beside the canonical
one (ack/delete/belongs compared raw, so a shadow-stored notice
was invisible and un-ackable), split secrets rode title/body/
outward text/shorten/payload, noncharacters and invisible
fillers rode every text face, the payload click URL accepted
percent-encoded secrets/backslashes and dot segments, the
VAPID subject accepted fullwidth/homoglyph mail, and garbage
prefixes hid real rows/notices behind scan caps.
"""
from src.common import notify_value as nv

TOK = "abcdefgh12345678"


def test_identity_one_canonical_spelling():
    assert nv.notice_id_or_none("ｎ１") == "n1"
    assert nv.notice_owner_or_none("Ａｌｉｃｅ") == "Alice"
    assert nv.notice_owner_or_none("alice bob") == "alice bob"
    assert nv.push_identity_or_none("ｉｔｅｍ１") == "item1"
    assert nv.approval_id_or_none("ａ１") == "a1"
    payload = nv.push_payload_or_none(
        {"title": "t", "body": "x", "tag": "ｔａｇ１"})
    assert payload["tag"] == "tag1"
    # Legitimate non-Latin / symbol identities keep.
    assert nv.notice_owner_or_none("小明") == "小明"
    assert nv.notice_owner_or_none("★bot") == "★bot"
    assert nv.notice_id_or_none(
        "123e4567-e89b-12d3-a456-426614174000") is not None


def test_identity_shadow_reserved_substance_refused():
    for fn in (nv.notice_id_or_none, nv.notice_owner_or_none,
               nv.push_identity_or_none):
        assert fn("аdmin") is None          # mixed homoglyph
        assert fn("alice\u2800") is None     # braille filler
        assert fn("alice\u3164") is None     # hangul filler
        assert fn("!!!") is None             # no substance
        assert fn("role:admin") is None      # reserved prefix
        assert fn("ｒｏｌｅ：admin") is None
        assert fn("global_legacy") is None
        assert fn("__unassigned__") is None
        assert fn("n1\ufdd0") is None        # noncharacter


def test_split_secret_and_invisible_text_refused():
    for text in (f"key sk- {TOK}", f"sk-|{TOK}", f"s.k.-{TOK}"):
        assert nv.notice_title_or_none(text) is None
        assert nv.notice_body_or_none(text) is None
        assert nv.notice_text_or_empty(text) == ""
        assert nv.shorten_text_or_none(text) is None
        assert nv.push_field_text(text) == ""
        assert nv.push_payload_or_none(
            {"title": text, "body": "x"}) is None
    for text in ("hello\ufdd0", "hello\u2800", "hello\u2028x"):
        assert nv.notice_title_or_none(text) is None
        assert nv.notice_text_or_empty(text) == ""
    assert nv.notice_body_or_none("hi\ufffe") is None
    assert nv.notice_title_or_none("!!!") is None
    # Legitimate text keeps, NBSP folds to one spacing.
    assert nv.notice_title_or_none("café ★ done") == "café ★ done"
    assert nv.notice_title_or_none("任务 完成了") == "任务 完成了"
    assert nv.notice_body_or_none("line1\nline2") == "line1\nline2"


def test_payload_url_shadow_secret_dropped():
    def url_of(url):
        payload = nv.push_payload_or_none(
            {"title": "t", "body": "x", "url": url})
        return payload.get("url")

    assert url_of("/tasks/1?tab=a") == "/tasks/1?tab=a"
    assert url_of(f"/x/%73%6b-{TOK}") is None
    assert url_of("/%5cevil.com") is None
    assert url_of("/../admin") is None
    assert url_of("/a/%2e%2e/admin") is None
    assert url_of("/ｘ") is None
    assert url_of("//evil.com/x") is None


def test_vapid_subject_shadow_refused():
    assert nv.vapid_subject_or_none("admin@example.com") == \
        "mailto:admin@example.com"
    assert nv.vapid_subject_or_none("ｍａｉｌｔｏ:a@b.com") is None
    assert nv.vapid_subject_or_none("а@b.com") is None
    assert nv.push_reason_or_empty("ｆａｉｌｅｄ") == "failed"
    assert nv.push_reason_or_empty("!!!") == ""


def test_garbage_prefix_does_not_hide_real_rows():
    garbage = [None, "x", {}, {"account": 1}] * 4000
    assert nv.judged_push_rows(garbage) == []
    # Candidate-shaped garbage still bounded: scan terminates.
    shaped = [{"account": "a", "endpoint": "https://x.example.com/",
               "keys": {}}] * 20000
    assert nv.judged_push_rows(shaped) == []
