"""Department-check-d: residual shapes beside the sole department
authority (space_value.department_or_none / binding_row_out).

Before: labelled PII / synonym-secret department values
(身份证号-<number> / voter-id-<value> / magic_link-<value>)
rode bind_bot/registry beside the tag and filename faces that
already refused them; leet sensitive spellings (passw0rd /
s3cret / t0ken) rode beside the tag/layout faces; synonym
department keys (dept/division/team/unit/department_id) in a
binding row presented a second department beside the canonical
key, or read as unset alone; colon/comma spacing variants
(``Team : Alpha`` / ``Team:  Alpha``) split one department
into two labels or refused beside the registry face that
folded them.  Judgement delegates to the redaction / privacy /
retention authorities, no second copy.  Bare topic labels
(password manager / token count / magic link) keep.
"""
from src.common.space_value import binding_row_out, department_or_none

KEEP = ["工程部", "Engineering", "Team: Alpha", "R&D 部", "café",
        "sales, ops", "password manager", "token count",
        "magic link", "credit score", "身份证号",
        "api key rotation", "password-manager", ""]


def test_labelled_pii_department_refused():
    for bad in ["身份证号-110101199001011234", "voter-id-12345",
                "credit-score-750", "取件码-1234"]:
        assert department_or_none(bad) is None, bad


def test_synonym_secret_department_refused():
    for bad in ["magic_link-abc123xyz", "invite_code-abc123",
                "reset_code-123456", "api_key-abc123",
                "password-hunter2"]:
        assert department_or_none(bad) is None, bad


def test_leet_sensitive_department_refused():
    for bad in ["passw0rd", "s3cret", "t0ken"]:
        assert department_or_none(bad) is None, bad


def test_binding_synonym_department_key_refused():
    base = {"bot_id": "bot1", "company_id": "c1", "space_id": "s1",
            "department": "sales", "created_at": 1700000000}
    for key in ["dept", "division", "team", "unit",
                "department_id", "department_name"]:
        row = dict(base, **{key: "ops"})
        assert binding_row_out(row) is None, key
        row = {k: v for k, v in base.items() if k != "department"}
        row[key] = "sales"
        assert binding_row_out(row) is None, key
    row = dict(base, note="x", author="alice", token_count=3)
    assert binding_row_out(row)["department"] == "sales"


def test_colon_comma_spacing_one_label():
    assert department_or_none("Team : Alpha") == "Team: Alpha"
    assert department_or_none("Team:  Alpha") == "Team: Alpha"
    assert department_or_none("sales , ops") == "sales, ops"


def test_legit_departments_keep():
    for good in KEEP:
        assert department_or_none(good) == good, good
