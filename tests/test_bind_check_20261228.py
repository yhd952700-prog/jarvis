"""bind-check 20261228: binding residual shadow identity/text.

Probe-proved (temp-only, fake secret): namespace/Windows-alias/
reserved/PUA/fullwidth/homoglyph spellings rode bot/owner/goal/
blocked_by identity beside the bare name -- a fullwidth/homoglyph
probation Bot resolved to nobody and read legacy/promoted past
the gate; PUA/unassigned/enclosing glyphs rode reason/goal/
result; separator-split secrets rode reason; conflicting
identity keys read first-only; a fullwidth shadow ``bot_id`` key
read unnamed and allowed.  binding a/b/c judged faces not redone.
"""
from src.ai import pump_binding as pb
from src.common.binding_value import (
    bot_key_state, executor_item_or_none, executor_out_or_none,
    governance_block_or_none, judged_id_or_none, reason_or_empty)

SECRET = "sk-" + "a" * 24


def test_namespace_alias_reserved_identity_refused():
    for bad in ("agent:alice", "bot:alice", "space:alice",
                "human/alice", "human:alice", "owner:alice",
                "system:alice", "company:alice", "CON", "con.txt",
                "nul", "COM1", "alice.", "null", "none",
                "global_legacy", "__unassigned__", "alice:ads",
                "alice::$DATA", "../alice", "a/b", "a\\b",
                "alice%3aads", "alice%2fbob"):
        assert judged_id_or_none(bad) is None, bad
        assert bot_key_state({"bot_id": bad})[0] == "invalid", bad
    assert governance_block_or_none(
        {"allowed": False, "blocked_by": "agent:alice"}
    )["blocked_by"] == "paused"
    # Legitimate spellings stay.
    for good in ("alice", "bot-a", "emergency_stop", "café",
                 "员工甲", "llama3:8b", "g1"):
        assert judged_id_or_none(good) == good, good


def test_shadow_identity_folds_or_refuses():
    # Fullwidth folds to the one identity (employee lookup hits).
    assert judged_id_or_none("ａｌｉｃｅ") == "alice"
    assert bot_key_state({"bot_id": "ａｌｉｃｅ"}) == ("named", "alice")
    # PUA/unassigned/enclosing/mixed-homoglyph refuse outright.
    for bad in ("\ue000alice", "alice\ue000", "\u0378alice",
                "a\u20d0lice", "\u0430lice", "alice\u2800"):
        assert judged_id_or_none(bad) is None, repr(bad)


def test_shadow_text_and_split_secret_refused():
    assert reason_or_empty("ok \ue000x") == ""
    assert reason_or_empty("ok \u0378x") == ""
    assert reason_or_empty("ok a\u20d0") == ""
    assert executor_item_or_none(
        {"description": "do \ue000thing", "bot_id": "alice"}) is None
    out = executor_out_or_none(
        {"status": "completed", "result_text": "done \ue000x"}, "r")
    assert out["status"] == "failed"
    for split in ("s.k-", "sk/-", "sk_-", "sk@-", "ghp/."):
        assert reason_or_empty(
            "x " + split + "a" * 24) == "", split
    assert reason_or_empty("docs/guide: intro") == "docs/guide: intro"
    # Accented/CJK free text stays legitimate.
    assert executor_item_or_none(
        {"description": "café 员工任务 do it",
         "bot_id": "alice"}) is not None


def test_identity_key_conflict_and_shadow_key_refused():
    assert bot_key_state(
        {"bot_id": "alice", "assignee_id": "mallory"})[0] == "invalid"
    # Same identity in two spellings is one identity.
    assert bot_key_state(
        {"bot_id": "alice", "assignee_id": "ａｌｉｃｅ"}
    ) == ("named", "alice")
    # ci38: goal_id + queue id are not one identity (ci37 s3_2
    # real promoted item carries both); goal_id wins.
    assert executor_item_or_none(
        {"description": "do x", "goal_id": "g1", "id": "g2"}
    )["goal_id"] == "g1"
    assert executor_item_or_none(
        {"description": "do x", "bot_id": "alice",
         "assignee_id": "mallory"}) is None
    # Fullwidth shadow key never reads unnamed/allowed.
    assert bot_key_state({"ｂｏｔ＿ｉｄ": "mallory"})[0] == "invalid"
    assert executor_item_or_none(
        {"description": "do x", "ｂｏｔ＿ｉｄ": "mallory"}) is None


def test_shadow_stored_employee_still_consulted():
    class Emp:
        def __init__(self, name):
            self.name = name
            self.probation = {"state": "probation"}

    # Stored shadow spelling still resolves to her, never
    # legacy/promoted past the probation gate.
    assert pb._employee_matches(Emp("ａｌｉｃｅ"), "alice")
    assert pb._employee_matches(Emp("\u0430lice"), "alice")
    assert not pb._employee_matches(Emp("mallory"), "alice")
