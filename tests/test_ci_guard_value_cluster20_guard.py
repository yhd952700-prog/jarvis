"""Typed-annotation faces: evil subclass hooks never crash judgement.

Probe of *_value.py str/int/dict-annotated params (guard-value
cluster20): 24 crash faces. Pure transforms exact-copy, judgement
faces fail closed, dict faces use unbound items + exact keys.
"""
import pytest

from src.common.airtable_value import airtable_kwargs_or_raise
from src.common.asana_value import asana_kwargs_or_raise
from src.common.compat_value import rename_counterpart
from src.common.confluence_value import confluence_bool_value
from src.common.crm_value import crm_named_properties_or_raise
from src.common.dictionary_value import (
    dictionary_keyword_in_text, lexicon_tokens)
from src.common.distill_value import (
    labelled_bad_text, namespace_identity_refused)
from src.common.filename_value import cap_filename
from src.common.migration_value import sqlite_ro_uri
from src.common.permission_value import stricter_decision
from src.common.pkce_value import verifier_strength_facts
from src.common.policy_value import canonical_text
from src.common.renewal_value import env_renewal_days
from src.common.sanitize_value import windows_reserved
from src.common.trial_value import dir_key
from src.common.zendesk_value import zendesk_bool_value


class EvilStr(str):
    def _boom(self, *a, **k):
        raise RuntimeError("hook")
    strip = lower = upper = split = startswith = endswith = _boom
    replace = encode = casefold = _boom
    __eq__ = __hash__ = __len__ = __bool__ = _boom
    __contains__ = __iter__ = _boom


class EvilDict(dict):
    def _boom(self, *a, **k):
        raise RuntimeError("hook")
    keys = items = get = _boom
    __iter__ = __contains__ = __len__ = __eq__ = __bool__ = _boom


class EvilInt(int):
    def _boom(self, *a, **k):
        raise RuntimeError("hook")
    __eq__ = __lt__ = __le__ = __gt__ = __ge__ = _boom
    __bool__ = __index__ = __hash__ = _boom


def test_evil_typed_faces_fail_closed():
    with pytest.raises(ValueError):
        airtable_kwargs_or_raise(EvilDict({"a": 1}))
    assert asana_kwargs_or_raise(
        {"a": "x"}, EvilDict({"a": "text"})) == {"a": "x"}
    assert crm_named_properties_or_raise(
        EvilDict({"a": "x"}), {}) == {"a": "x"}
    assert confluence_bool_value(EvilDict({"a": True}), "a") is False
    assert zendesk_bool_value({"a": True}, EvilStr("a")) is False
    assert stricter_decision(EvilStr("auto"), "auto") == "deny"
    assert canonical_text(EvilStr("x")) == ""
    assert labelled_bad_text(EvilStr("hello")) is False
    assert namespace_identity_refused(EvilStr("alice")) is False
    assert windows_reserved(EvilStr("con")) is True
    assert env_renewal_days(EvilStr("NOPE_X"), 7) == 7


def test_evil_typed_transforms_exact_copy():
    assert rename_counterpart(
        EvilStr("new_x"), "new_", "old_") == "old_x"
    assert lexicon_tokens(EvilStr("hello world")) == [
        "hello", "world"]
    assert dictionary_keyword_in_text(
        EvilStr("use"), "use it") is True
    assert cap_filename(EvilStr("a.txt"), EvilInt(255)) == "a.txt"
    assert sqlite_ro_uri(EvilStr("/tmp/a b.db")) == \
        "file:/tmp/a%20b.db?mode=ro"
    assert dir_key(EvilStr("bot1")) == "bot1"
    distinct, period, run = verifier_strength_facts(
        EvilStr("abcdefgh"))
    assert distinct == 8 and period == 0


def test_benign_exact_values_kept():
    assert airtable_kwargs_or_raise(
        {"a": 1, "approval_id": "x"}, ("a",)) == {"a": 1}
    assert confluence_bool_value({"a": True}, "a") is True
    assert zendesk_bool_value({"a": True}, "a") is True
    assert stricter_decision("auto", "deny") == "deny"
    assert canonical_text("a b") == "a b"
    assert windows_reserved("con.txt") is True
    assert windows_reserved("report.txt") is False
    assert cap_filename("a.txt") == "a.txt"
    assert dir_key("Bot1") != "Bot1"
