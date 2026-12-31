"""shadow-check 20261227 guards: shadow principal / shadow history key.

Residual surfaces after migration-check-c (shadow_migrate judged):
_persistence load bool()-flip, missing-field default grant, schema
default, and gateway chat shadow history candidates garbage shapes.
"""
import pytest

from src.gateway import chat as chat_module
from src.kernels.identity import _persistence as P


def test_missing_superior_flag_never_grants():
    rec = P._normalize_account_record({"principal": "alice"})
    assert rec["allow_superior_key_use"] is False
    assert '"allow_superior_key_use":false' in P._canonical_account(
        {"principal": "alice"})
    for garbage in ("false", "yes", 2, -1, 1.0, None, {"x": 1}, ["x"]):
        rec = P._normalize_account_record(
            {"principal": "alice", "allow_superior_key_use": garbage})
        assert rec["allow_superior_key_use"] is False, garbage
    for legit in (True, 1):
        rec = P._normalize_account_record(
            {"principal": "alice", "allow_superior_key_use": legit})
        assert rec["allow_superior_key_use"] is True


def test_sqlite_load_does_not_bool_flip_stored_text():
    # The load path must hand the raw cell to the judged normalize,
    # never bool() it first ('false' text bool-reads True).
    import inspect
    src = inspect.getsource(P.SqliteHumanIdentityStore.load_accounts)
    assert 'bool(row["allow_superior_key_use"])' not in src
    assert "DEFAULT 1" not in P._SQLITE_ACCOUNT_SCHEMA.split(
        "allow_superior_key_use")[1].split(",")[0]


def test_shadow_history_candidates_judge_shapes():
    assert chat_module._history_principal_candidates("alice", "s1")[0] == \
        "jarvis-alice-s1"
    assert "jarvis-human:alice-s1" in \
        chat_module._history_principal_candidates("alice", "s1")
    # garbage session: no key minted, no repr/secret riding, no crash
    for garbage in ({"api_key": "x"}, ["x"], None, 123, "a" * 100000, ""):
        assert chat_module._history_principal_candidates(
            "alice", garbage) == [], garbage
    # garbage principal must not fall back to the legacy global key
    for garbage in ({"api_key": "x"}, ["alice"], 123, True):
        assert chat_module._history_principal_candidates(
            garbage, "s1") == [], garbage
    # None principal keeps the legacy global view
    assert chat_module._history_principal_candidates(None, "s1") == \
        ["jarvis-s1"]


def test_shadow_history_evil_str_hooks_never_run():
    class Evil(str):
        def strip(self, *a):
            raise RuntimeError("secret-leak")
        def __format__(self, spec=""):
            raise RuntimeError("secret-leak")
    assert chat_module._history_principal_candidates(Evil("alice"), "s1") == []
    assert chat_module._history_principal_candidates("alice", Evil("s1")) == []
    with pytest.raises(ValueError):
        chat_module._resolve_history_principal("alice", {"api_key": "x"})
