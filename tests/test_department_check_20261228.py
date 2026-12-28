"""Department-check: registry department delegates to the sole
department label authority (space_value.department_or_none).

Before: profile registry exempted department from the identity
face, so reserved/namespace/encoded/shadow departments landed
on the Bot row, then _sync_bot_binding -> bind_bot refused the
same value with an uncaught ValueError; fullwidth spellings
stored raw split department-shared memory (exact equality)
from the canonical spelling.
"""
from src.common.profile_value import registry_or_none, registry_or_empty
from src.common.space_value import department_or_none

BAD = [
    "null", "undefined", "n/a", "global_legacy", "__unassigned__",
    "agent:alice", "space:acme", "human:alice", "role:admin",
    "agent.alice", "agent;alice",
    "alice%3aads", "%2e%2e%2falice", "human%3aalice",
    chr(0x301) + "Engineering",
    "Engineering" + chr(0xE000),
    "Engineering" + chr(0x378),
    "Engineering" + chr(0x20D0),
    "Eng" + chr(0x456) + "neering",
    "s;k-" + "A" * 40,
    "sk@-" + "A" * 40,
    "Engineering" + chr(0x200C),
    chr(0x200C) + "Engineering",
]


def test_reserved_namespace_encoded_department_refused():
    for bad in BAD[:14]:
        assert department_or_none(bad) is None, bad
        assert registry_or_none("department", bad) is None, bad
        assert registry_or_empty("department", bad) == "", bad


def test_shadow_glyph_split_secret_department_refused():
    for bad in BAD[14:]:
        assert department_or_none(bad) is None, bad
        assert registry_or_none("department", bad) is None, bad


def test_fullwidth_department_canonicalises_to_one_identity():
    full = "".join(
        chr(0xFF21 + ord(c) - 65) if c.isupper()
        else chr(0xFF41 + ord(c) - 97)
        for c in "Engineering")
    assert registry_or_none("department", full) == "Engineering"
    assert registry_or_none("department", "Engineering") == "Engineering"


def test_legit_department_keeps_and_caps():
    for good in ("工程部", "Engineering", "Team: Alpha",
                 "R&D 部", "财务", "café 部"):
        assert registry_or_none("department", good) == good, good
    assert registry_or_none("department", " 财务 ") == "财务"
    assert registry_or_none("department", " " * 2000 + "财务") == "财务"
    assert registry_or_none("department", "") == ""
    assert registry_or_none("department", None) == ""
    assert registry_or_none("department", "财" * 101) is None
    assert registry_or_none("department", ["财务"]) is None

    class Evil(str):
        def strip(self):
            raise RuntimeError("hook")

    assert registry_or_none("department", Evil("财务")) is None
