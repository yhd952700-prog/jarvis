"""principal-check-g: residual exact/secret/unbounded shapes.

Probe-proven (temp dir only): secret-shaped principals rode into
stored identities, invisible CGJ/variation-selector suffixes split
one visual name into shadow principals, ``__unassigned__`` /
``principal:`` reserved spellings passed the write judgement, the
catalog principals set was a second authority (no human: folding,
role:/secret/overlong accepted, evil subclass hooks crashed with
the secret in the error), audit scope principals kept human:/role:
spellings, and a generator visibility set was materialised whole
before the cap applied.
"""
from src.common.audit_value import stats_principals
from src.common.catalog_value import principals_or_empty as catalog_set
from src.common.principal_names import (
    normalize_principal, principal_or_none, principals_or_empty)

SECRET = "sk-" + "A" * 40


def test_secret_and_invisible_principals_refused():
    assert principal_or_none(SECRET) is None
    assert principal_or_none("alice\u034f") is None  # CGJ
    assert principal_or_none("alice\ufe0f") is None  # variation selector
    assert principal_or_none("alice") == "alice"
    assert principal_or_none("human:alice") == "alice"


def test_reserved_spellings_refused():
    assert principal_or_none("__unassigned__") is None
    assert principal_or_none("principal:alice") is None
    assert principal_or_none("principal:role:admin") is None
    assert principal_or_none("role:admin") is None


def test_catalog_set_delegates_to_principal_authority():
    assert catalog_set("human:alice") == {"alice"}
    assert catalog_set(["role:admin", SECRET, "x" * 150, "bob"]) == {"bob"}

    class EvilSet(set):
        def __iter__(self):
            raise RuntimeError(SECRET)

    class EvilStr(str):
        def strip(self):
            raise RuntimeError(SECRET)

    assert catalog_set(EvilSet(["alice"])) == {"alice"}
    assert catalog_set(EvilStr("alice")) == {"alice"}


def test_stats_principals_fold_and_refuse_reserved():
    assert stats_principals(
        ["human:alice", "role:admin", SECRET, "bob"]) == ["alice", "bob"]
    assert stats_principals("human:alice") == ["alice"]
    assert stats_principals(None) is None


def test_unbounded_shapes_bounded():
    pulled = []

    def gen():
        for i in range(300000):
            pulled.append(i)
            yield "alice"

    assert principals_or_empty(gen()) == frozenset({"alice"})
    assert len(pulled) <= 1000
    assert normalize_principal("human:" * 20000 + "alice") == ""
    assert normalize_principal(" " * 2000000 + "alice") == ""
    assert normalize_principal(" human: alice ") == "alice"
