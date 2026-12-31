"""Guard/value cluster9: feature/chain reserved judgement
delegates to the catalog leet authority.

Exact-only reserved sets let glob@l_legacy / gl0bal-legacy /
__un@ssigned__ pose beside the bare reserved envelope as a
flag key / Space / subject / chain id while member faces
already refused leet placeholders.
"""
from src.common.chain_value import _reserved
from src.common.feature_value import identity

BAD = ("global_legacy", "glob@l_legacy", "gl0bal-legacy",
       "global legacy", "__unassigned__", "__un@ssigned__",
       "__unassign3d__", "unassigned", "null", "nu11",
       "none", "n0ne", "undefined", "undef1ned",
       "role:admin", "principal:alice")


def test_reserved_variants_refused_both_faces():
    for bad in BAD:
        assert identity(bad) == "", bad
        assert _reserved(bad), bad
    assert _reserved("nan")


def test_legit_identities_kept():
    for good in ("alice", "alice-42", "flag-key_1",
                 "alice@example.com", "global-team",
                 "unassigned-tasks"):
        assert identity(good) == good, good
        assert not _reserved(good), good
