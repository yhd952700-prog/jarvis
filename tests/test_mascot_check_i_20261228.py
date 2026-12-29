"""Mascot-check-i guards: attribution namespace stems, squashed
labelled secret/PII, wrapped garbage prefix."""
from src.common.mascot_value import (
    collaborators_or_empty, detail_text, judged_avatar_space,
    mascot_id_or_none, persist_path_or_none, seen_ids_or_empty)


def test_attribution_namespace_identity_refused():
    for stem in ("actor", "delegate", "proxy", "representative",
                 "nominee", "trustee", "shareholder", "founder",
                 "director", "controller", "proprietor",
                 "stakeholder", "association", "society", "union",
                 "guild", "chamber", "federation", "confederation",
                 "alliance", "coalition", "consortium", "syndicate",
                 "cartel", "trust", "foundation", "charity",
                 "nonprofit", "cooperative", "collective",
                 "institution", "agency", "bureau", "ministry",
                 "authority", "government"):
        assert mascot_id_or_none(f"{stem}:alice") is None, stem
        assert judged_avatar_space(f"{stem}:alice") is None, stem
    assert mascot_id_or_none("actor密alice") is None
    assert mascot_id_or_none("teacher actor:alice") is None
    assert collaborators_or_empty(["actor:alice", "alice"]) == ["alice"]
    # keeps
    assert mascot_id_or_none("alice") == "alice"
    assert mascot_id_or_none("read:docs") == "read:docs"
    assert mascot_id_or_none("llama3:8b") == "llama3:8b"
    assert mascot_id_or_none("alice@example.com") == "alice@example.com"
    assert mascot_id_or_none("café") == "café"
    assert judged_avatar_space("global_legacy") == "global_legacy"
    assert judged_avatar_space("中文空间") == "中文空间"


def test_squashed_labelled_secret_pii_refused():
    for bad in ("magiclinkabc123xyz", "taxid123456",
                "sshkeyabc123xyz", "accesskeyidabc123",
                "invitecodeabc123", "resetcodeabc123"):
        assert detail_text(bad) == "", bad
        assert mascot_id_or_none(bad) is None, bad
        assert persist_path_or_none(bad + ".db") is None, bad
    # keeps
    assert detail_text("note abc123xyz") == "note abc123xyz"
    assert detail_text("gpt-4 guide") == "gpt-4 guide"
    assert detail_text("score750") == "score750"
    assert detail_text("token count 5") == "token count 5"
    assert detail_text("credit score explained") == \
        "credit score explained"
    assert persist_path_or_none("notes.db") == "notes.db"
    assert persist_path_or_none("password-manager.db") == \
        "password-manager.db"


def test_wrapped_garbage_prefix_never_hides_real_rows():
    for opener, closer in (("【", "】"), ("《", "》"), ("「", "」"),
                           ("『", "』"), ("〈", "〉")):
        rows = [f"{opener}alice{i}{closer}" for i in range(10001)]
        assert collaborators_or_empty(rows + ["realone"]) == \
            ["realone"], opener
    rows = [f"actor:alice{i}" for i in range(10001)]
    assert collaborators_or_empty(rows + ["realone"]) == ["realone"]
    rows = [f"magiclink{i}abc123xyz" for i in range(10001)]
    assert collaborators_or_empty(rows + ["realone"]) == ["realone"]
    rows = [f"【alice{i}】" for i in range(200001)]
    assert seen_ids_or_empty(rows + ["realone"]) == ["realone"]
