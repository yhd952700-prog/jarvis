"""calendar-check-f: shadow text / split secret / id identity."""
from src.common.calendar_value import event_id_or_none, text_or_none


def test_shadow_text_refused():
    for bad in ("meet\ue000x", "meet\u0378x", "meet\u20d0x",
                "\u0301meet"):
        assert text_or_none(bad, 1000) is None, repr(bad)
    # Zs variants canonicalise to a plain space, one title.
    assert text_or_none("meet\u00a0now", 1000) == "meet now"
    assert text_or_none("meet\u3000now", 1000) == "meet now"
    assert text_or_none("café 会议", 1000) == "café 会议"


def test_split_secret_refused():
    for bad in ("s.k-1234567890abcdef", "sk/-1234567890abcdef",
                "sk_-1234567890abcdef", "ghp/.1234567890abcdef"):
        assert text_or_none(bad, 1000) is None, bad
    assert text_or_none("docs/guide: intro", 1000) == "docs/guide: intro"


def test_event_id_second_identity_refused():
    for bad in ("agent:evt1", "human/evt1", "CON", "con.txt",
                "evt1.", "global_legacy", "null", "evt%3a1",
                "../evt1", "evt1::$DATA", "evt1::x", ":evt1",
                "\u0435vt1"):
        assert event_id_or_none(bad) is None, repr(bad)
    # Fullwidth canonicalises to the one id; legit UID shapes keep.
    assert event_id_or_none("ｅｖｔ１") == "evt1"
    assert event_id_or_none("abc@google.com") == "abc@google.com"
    assert event_id_or_none("urn:uuid:1234") == "urn:uuid:1234"
    assert event_id_or_none("café-1") == "café-1"
    assert event_id_or_none("中文-1") == "中文-1"


def test_stock_uid_identity_judged():
    import inspect

    from src.calendar_ledger import calendar_store

    src = inspect.getsource(calendar_store.CalendarStore._row_to_event) \
        if hasattr(calendar_store.CalendarStore, "_row_to_event") \
        else inspect.getsource(calendar_store)
    assert 'uid=uid_or_none(row["uid"])' in src
