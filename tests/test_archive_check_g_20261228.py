"""archive-check-g: non-ASCII namespace / leet-reserved member
second identities, bank/pin/ssh labelled member/pattern/marker
values, synonym-namespace marker keys, bare email refused."""
import json

from src.common.archive_value import (
    archive_relpath_or_none,
    judged_archive_patterns_or_none,
    package_marker_or_none,
)


def test_namespace_leet_reserved_member_pattern_refused():
    for name in ("src/human\u5bc6alice.txt",
                 "src/role\U0001f600alice.txt",
                 "src/account\u5bc6alice.txt",
                 "src/nu11.txt", "src/n0ne.txt",
                 "src/undef1ned.txt", "src/gl0bal_legacy.txt"):
        assert archive_relpath_or_none(name) is None, name
    for pat in ("src/human\u5bc6alice/**", "src/nu11/**"):
        assert judged_archive_patterns_or_none([pat]) is None, pat
    for name in ("src/alice.txt", "src/caf\u00e9.txt",
                 "src/mary-ann.txt", "src/agent.txt",
                 "src/null.txt", "notes.txt"):
        assert archive_relpath_or_none(name) == name


def test_bank_pin_labelled_member_pattern_refused():
    for name in ("src/bank_account-12345678.txt",
                 "src/pin-code-1234.txt",
                 "src/my-pin-is-1234.txt",
                 "src/ssh_key-abcdef123456.txt",
                 "src/account_number-12345678.txt",
                 "src/magic.link.abcdef123456.txt",
                 "src/credit.sc0re.750.txt",
                 "src/bank.acc0unt.12345678.txt"):
        assert archive_relpath_or_none(name) is None, name
    pat = "src/\u8eab\u4efd\u8bc1\u53f7-110101199001011234.txt"
    assert judged_archive_patterns_or_none([pat]) is None
    assert judged_archive_patterns_or_none(
        ["src/bank_account-12345678.txt"]) is None
    for name in ("src/password-manager.txt",
                 "src/token-count.txt",
                 "src/bank-account-explained.txt"):
        assert archive_relpath_or_none(name) == name
    assert judged_archive_patterns_or_none(["src/**"]) == ("src/**",)


def test_marker_labelled_value_refused_bare_email_keeps():
    for value in ("bank_account-12345678", "my pin is 1234",
                  "pin code 1234",
                  "magic.link.abcdef123456"):
        raw = json.dumps({"note": value}).encode()
        assert package_marker_or_none(raw) is None, value
    for value in ("pin count is 3", "bank account explained",
                  "alice@example.com"):
        raw = json.dumps({"author": value}).encode()
        assert package_marker_or_none(raw) == {"author": value}


def test_marker_namespace_leet_key_refused():
    for marker in ({"account:author": "a", "author": "b"},
                   {"human\u5bc6author": "a", "author": "b"},
                   {"nu11": "x"}):
        raw = json.dumps(marker).encode()
        assert package_marker_or_none(raw) is None, marker
    assert package_marker_or_none(
        b'{"author":"a","name":"b","token_count":3}') == {
            "author": "a", "name": "b", "token_count": 3}
