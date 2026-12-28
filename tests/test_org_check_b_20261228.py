"""Org check residual guards 2026-12-28 (org-check-b).

Namespace/reserved/Windows/encoded/shadow org ids posed beside
the bare identity; fullwidth kind/subject read the wrong enum;
evil subclasses crashed numeric/kind judgement; domain/email
inputs rode namespace/secret/shadow spellings to the core.
"""
import pytest

TOK = "a" * 24


def test_org_id_no_second_identity():
    from src.common.org_value import org_id
    for bad in (
            "agent:alice", "bot/alice", "space:alice", "human/alice",
            "owner:alice", "system:alice", "company:alice",
            "ａｇｅｎｔ：alice", "CON", "con.txt", "nul", "COM1",
            "lpt9.log", "alice.", "a/b", "../alice", "alice\\bob",
            "null", "none", "undefined", "global_legacy",
            "__unassigned__", "alice%3aads", "%2e%2e%2falice",
            "alice%2fbob", "alice\ue000", "alice\u0378",
            "\u0301alice", "alice\u200d", "\u200dalice",
            "a\u20d0lice", "аlice", "sk-" + TOK, "s.k-" + TOK,
            "sk_-" + TOK, "ghp/" + TOK):
        assert org_id(bad) == "", bad
    # Canonical spelling is the one identity; legit ids keep.
    assert org_id("ａｌｉｃｅ") == "alice"
    for good in ("node-1", "中文部门", "café", "llama3:8b",
                 "humanity:alice", "term_abc-1.2:3", "console"):
        assert org_id(good) == good, good


def test_org_kind_subject_true_value_no_evil_crash():
    from src.common.org_value import org_kind, org_subject_type

    class EvilStr(str):
        def strip(self, *a, **k):
            raise RuntimeError("boom")

    assert org_kind("ｔｅａｍ") == "team"
    assert org_kind("Department ") == "department"
    assert org_kind(EvilStr("team")) == "department"
    assert org_kind("agent:team") == "department"
    assert org_subject_type("ｈｕｍａｎ") == "human"
    assert org_subject_type(EvilStr("human")) == "employee"


def test_org_numeric_exact_types():
    from src.common.org_value import (
        org_capacity, org_epoch, org_seq, org_sort_order)

    class EvilInt(int):
        def __lt__(self, other):
            raise RuntimeError("boom")

    assert org_sort_order(EvilInt(5)) == 0
    assert org_seq(EvilInt(5)) == 0
    assert org_epoch(EvilInt(5)) == 0.0
    with pytest.raises(ValueError):
        org_capacity(EvilInt(5))
    assert org_capacity(-0.0) == 0.0
    assert repr(org_capacity(-0.0)) == "0.0"
    assert org_epoch(4102444800) == 4102444800.0
    assert org_epoch(253402300799) == 0.0


def test_org_domain_email_canonical_no_ride():
    from src.common.org_value import (
        org_domain_input, org_domain_list, org_email_input)
    assert org_domain_input("EXAMPLE.com.") == "example.com"
    assert org_domain_input("ｅｘａｍｐｌｅ.com") == "example.com"
    for bad in ("agent:example.com", "example.com:8080",
                "user@example.com", "example..com", "-example.com",
                "example-.com", "CON", "sk-" + TOK, "s.k-" + TOK,
                "exam_ple.com", "example.com/path"):
        assert org_domain_input(bad) is None, bad
    assert org_email_input("A@EXAMPLE.com.") == "A@example.com"
    for bad in ("agent:a@example.com", "a@@example.com",
                "a@example..com", "sk-" + TOK + "@x.com",
                "a b@example.com", "@example.com", "a@"):
        assert org_email_input(bad) is None, bad
    # Shadow duplicates are one allowlist entry.
    assert org_domain_list(
        ["example.com", "ｅｘａｍｐｌｅ.com", "EXAMPLE.COM."]) == [
            "example.com"]

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("boom")

    assert org_domain_list(EvilList(["x.com"])) is None


def test_org_title_label_no_shadow_secret():
    from src.common.org_value import org_label_or_none, org_title_or_none
    for bad in ("sk-" + TOK, "s.k-" + TOK, "sk_-" + TOK,
                "\u0301abc", "title\ue000", "title\u0378"):
        assert org_title_or_none(bad) is None, bad
        assert org_label_or_none(bad) is None, bad
    assert org_title_or_none("研发部") == "研发部"
    assert org_label_or_none("café 团队") == "café 团队"
