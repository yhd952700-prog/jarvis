"""label-check-h: overlay/leet-reserved/nonascii-namespace/email."""
from src.common.catalog_value import label_or_none as L
from src.common.catalog_value import registry_label_or_none as R


def test_overlay_marks_refused():
    for bad in ("a\u0336lice", "a\u0338lice", "alice\u0332",
                "alice\u0305"):
        assert L(bad) is None, bad
        assert R(bad) is None, bad


def test_leet_reserved_refused():
    for bad in ("nu11", "n0ne", "undef1ned", "gl0bal_legacy"):
        assert L(bad) is None, bad
        assert R(bad) is None, bad


def test_nonascii_namespace_refused():
    for bad in ("human\u5bc6alice", "role\U0001f600alice",
                "agent\u20acalice", "human\u5bc6file_write"):
        assert L(bad) is None, bad
        assert R(bad) is None, bad


def test_bare_email_keeps():
    assert L("alice@example.com") == "alice@example.com"
    assert L("user@example.com") == "user@example.com"


def test_legit_labels_keep():
    for good in ("alice", "alice.bob", "mary-ann", "caf\u00e9",
                 "AT&T", "llama3:8b", "read:docs",
                 "alice\u5bc6bob", "\u4e2d\u6587\u6807\u7b7e",
                 "password manager", "token count", "null corp",
                 "\u00abbonjour\u00bb", "[draft] report"):
        assert L(good) == good, good
    assert L("cafe\u0301") == "caf\u00e9"
    for good in ("system.status", "jarvis.memory.search",
                 "vision", "file_write"):
        assert R(good) == good, good
