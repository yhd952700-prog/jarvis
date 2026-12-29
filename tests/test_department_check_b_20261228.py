"""Department-check-b: department faces beside the registry/binding
authority still judged raw text.

Before: bot_memory_visible compared raw department strings, so two
bots stored with a garbage department (``null``/``agent:alice``/
entity spelling) shared department memory with each other while
canonical variants (fullwidth/NFD/double-space colon title) of one
real department split; validate_advanced_config let any non-empty
garbage department satisfy the department_shared gate; backup
restore landed garbage/secret/container/5000-char departments raw
with memory_scope=department kept; the creation draft staged any
department string.  Judgement delegates to the sole department
authority (space_value.department_or_none / registry face), no
second copy.
"""
import copy

from src.gateway.account_backup import _bot_row_with_legacy_defaults
from src.integrations.openmausbot.creation_draft import _validate_profile
from src.workbench.advanced_config import (
    DEFAULT_ADVANCED_CONFIG, AdvancedConfigError,
    bot_memory_visible, validate_advanced_config)

CFG = {"model_memory": {"memory": {"department_shared": True}}}
GARBAGE = ["null", "undefined", "agent:alice", "alice&ampbob",
           "caf=C3=A9", "sk-" + "A" * 40]


def _vis(reader_dept, source_dept):
    return bot_memory_visible(
        {"id": "r", "department": reader_dept, "space_id": "s1",
         "company_id": "c1"},
        {"id": "s", "department": source_dept, "space_id": "s1",
         "company_id": "c1", "advanced_config": CFG})


def test_garbage_department_never_shares_memory():
    for bad in GARBAGE:
        assert _vis(bad, bad) is False, bad
    assert _vis("", "") is False
    assert _vis("Engineering", "Engineering") is True
    assert _vis("工程部", "工程部") is True


def test_canonical_department_variants_share_one_identity():
    full = "".join(
        chr(0xFF21 + ord(c) - 65) if c.isupper()
        else chr(0xFF41 + ord(c) - 97) for c in "Engineering")
    assert _vis(full, "Engineering") is True
    assert _vis("cafe\u0301 部", "caf\u00e9 部") is True
    assert _vis("Team:  Alpha", "Team: Alpha") is True
    assert _vis("Engineering", "Sales") is False


def test_department_shared_gate_needs_judged_department():
    for bad in GARBAGE + [""]:
        cfg = copy.deepcopy(DEFAULT_ADVANCED_CONFIG)
        cfg["model_memory"]["memory"]["department_shared"] = True
        try:
            validate_advanced_config(cfg, department=bad)
        except AdvancedConfigError as exc:
            assert exc.code == "memory_scope_exceeds", bad
        else:
            raise AssertionError(f"garbage department passed: {bad!r}")
    cfg = copy.deepcopy(DEFAULT_ADVANCED_CONFIG)
    cfg["model_memory"]["memory"]["department_shared"] = True
    validate_advanced_config(cfg, department="工程部")


def test_backup_restore_department_judged():
    for bad in GARBAGE + ["x" * 5000, 123, ["x"], None]:
        row = {"id": "b1", "department": bad, "avatar_url": "",
               "avatar_id": "01", "shape": "blob", "system_prompt": "",
               "tools": "[]", "probation": "{}",
               "memory_scope": "department"}
        _bot_row_with_legacy_defaults(row)
        assert row["department"] == "", bad
        assert row["memory_scope"] == "private", bad
    row = {"id": "b1", "department": "Ｅngineering", "avatar_url": "",
           "avatar_id": "01", "shape": "blob", "system_prompt": "",
           "tools": "[]", "probation": "{}",
           "memory_scope": "department"}
    _bot_row_with_legacy_defaults(row)
    assert row["department"] == "Engineering"
    assert row["memory_scope"] == "department"


def test_creation_draft_department_judged():
    for bad in GARBAGE + ["x" * 5000]:
        try:
            _validate_profile(
                {"name": "A", "duty": "d", "department": bad})
        except ValueError:
            pass
        else:
            raise AssertionError(f"garbage department staged: {bad!r}")
    cleaned = _validate_profile(
        {"name": "A", "duty": "d", "department": "Ｅngineering"})
    assert cleaned["department"] == "Engineering"
    cleaned = _validate_profile(
        {"name": "A", "duty": "d", "department": "运营"})
    assert cleaned["department"] == "运营"
