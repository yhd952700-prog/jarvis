"""Department-check-c: residual shapes beside the sole department
authority (space_value.department_or_none).

Before: wrapped/trailing-variant/overlay departments
(``[sales]``/``sales•``/strike-overlay) rode bind_bot/binding/
advanced-config beside the bare label while the registry face
(profile-check-g) already refused them -- one department, two
labels, department-shared memory split.  Non-ASCII namespace
spellings (``human<CJK>alice``) rode beside the ASCII namespace
refusal.  The colon-prose fallback (``Team: Alpha``) let wrapped/
variant/overlay tails ride.  Leet reserved placeholders
(``nu11``/``undef1ned``/``gl0bal_legacy``) rode as departments
beside the bare reserved refusal.  Judgement delegates to the
principal/catalog/grant/retention authorities, no second copy.
"""
from src.common.space_value import binding_row_out, department_or_none

KEEP = ["工程部", "Engineering", "Team: Alpha", "Sales Team: Alpha",
        "R&D 部", "café", "sales, ops", "财务部", "alice密bob",
        "alice.bob", "mary-ann", ""]


def test_wrapped_overlay_department_refused():
    for bad in ["[sales]", "«sales»", "(sales)", "sales•",
                "sales。", "a\u0336lice", "sales (ops)"]:
        assert department_or_none(bad) is None, bad


def test_nonascii_namespace_department_refused():
    for bad in ["human密alice", "role😀alice", "agent€alice",
                "subject密alice"]:
        assert department_or_none(bad) is None, bad


def test_colon_prose_tail_shadow_refused():
    for bad in ["Team: [alice]", "Team: alice•bob",
                "Dept: a\u0336lice", "Team: human密alice",
                "Team: nu11"]:
        assert department_or_none(bad) is None, bad


def test_leet_reserved_department_refused():
    for bad in ["nu11", "undef1ned", "gl0bal_legacy", "n0ne"]:
        assert department_or_none(bad) is None, bad


def test_binding_row_wrapped_department_skipped():
    row = {"bot_id": "bot1", "company_id": "c1", "space_id": "s1",
           "department": "[sales]", "created_at": 1700000000}
    assert binding_row_out(row) is None
    row["department"] = "sales"
    assert binding_row_out(row)["department"] == "sales"


def test_legit_departments_keep():
    for good in KEEP:
        assert department_or_none(good) == good, good
