"""gate-check-d 20261228 guards: residual gate shapes.

Space-token / slash-dot-pipe namespace / wrapped / variant
second identities rode gate identity, text, Space, block and
path segment beside the bare spelling; evil dict/str/set
hooks crashed clean_block/clean_only/gate_path; shadow
only-names ran zero gates and read as an empty pass;
labelled lines rode clean_tail; sensitive/shadow params
keys and labelled values rode gate IPC params; shadow
duplicate verdict facts were ignored beside the exact key.
"""
import pytest


def test_identity_text_space_second_identity():
    from src.common.gate_value import (
        gate_identity_or_none, gate_path_segment, gate_text,
        judged_gate_space)
    for bad in ("teacher account:alice", "lead human\u5bc6alice",
                "team nu11", "tenant/alice", "tenant.alice",
                "\u3010alice\u3011", "alice\u2022bob", "alice|bob",
                "global legacy"):
        assert gate_identity_or_none(bad) is None, bad
        assert gate_text(bad) == "", bad
        assert judged_gate_space(bad) is None, bad
        assert gate_path_segment(bad) == "<invalid-key>", bad
    for keep in ("alice", "Alice Smith", "read:docs", "llama3:8b",
                 "docs/guide", "system.status", "a@b.com",
                 "password-manager"):
        assert gate_identity_or_none(keep) == keep, keep
    assert gate_identity_or_none("global_legacy") == "global_legacy"
    assert judged_gate_space("global_legacy") == "global_legacy"
    assert gate_text("\u540e\u7aef\u5168\u91cf pytest") == \
        "\u540e\u7aef\u5168\u91cf pytest"
    assert gate_text("token count 5") == "token count 5"
    assert gate_text("bank account explained") == \
        "bank account explained"


def test_block_only_evil_and_shadow():
    from src.common.gate_value import clean_block, clean_only

    class EvilDict(dict):
        def get(self, key, default=None):
            raise RuntimeError("boom")

    block = clean_block(EvilDict())
    assert block["dispatch_blocked"] is True
    assert block["bot_id"] == ""
    # Shadow-only key reads the same field; conflicting
    # shadow duplicate fails closed to the default block.
    assert clean_block({"Bot_Id": "alice",
                        "message": "hi"})["bot_id"] == "alice"
    conflict = clean_block({"bot_id": "alice", "Bot_Id": "bob",
                            "message": "hi"})
    assert conflict["bot_id"] == ""
    assert clean_block({
        "bot_id": "teacher account:alice",
        "code": "\u3010blocked\u3011",
        "message": "teacher account:alice",
    })["bot_id"] == ""

    class EvilSet(set):
        def __iter__(self):
            raise RuntimeError("boom")

    with pytest.raises(ValueError):
        clean_only(EvilSet(["read"]))
    # Wrapped only-name reads the true gate name; exact
    # repeats do not eat the scan budget.
    assert clean_only(["\u3010read\u3011"]) == {"read"}
    assert clean_only(["garbage"] * 10000 + ["read"]) == \
        {"garbage", "read"}
    with pytest.raises(ValueError):
        clean_only([f"gate-{i}" for i in range(2000)])


def test_only_shadow_runs_no_gate_is_fail(tmp_path):
    from src.selfupgrade.gates import run_gates
    results = run_gates(tmp_path, include_frontend=False,
                        only=["no-such-gate"])
    assert results
    assert any(r.status == "fail" for r in results)


def test_tail_and_path_labelled():
    from src.common.gate_value import clean_tail, gate_path

    class EvilStr(str):
        def strip(self, *args):
            raise RuntimeError("boom")

    tail = clean_tail("ok line\nmy pin is 1234\n"
                      "teacher account:alice\nlast ok", 4)
    assert "1234" not in tail
    assert "account:alice" not in tail
    assert "ok line" in tail and "last ok" in tail
    for bad in ("docs/\u3010alice\u3011.txt", "docs/team nu11.txt",
                "docs/magiclinkABC123.txt"):
        with pytest.raises(ValueError):
            gate_path(bad)
    with pytest.raises(ValueError):
        gate_path(EvilStr("docs/guide.txt"))
    assert str(gate_path("docs/guide.txt")) == "docs/guide.txt"
    assert str(gate_path("docs/password-manager.txt")) == \
        "docs/password-manager.txt"


def test_params_sensitive_shadow_labelled():
    from src.common.gate_value import judged_gate_params
    params = judged_gate_params({
        "author": "alice", "4uthor": "bob",
        "bank_account": "123", "pin_code": "1",
        "note": "teacher account:alice",
        "items": ["my pin is 1234", "ok"],
        "nested": {"ssh_key": "x", "keep": 1},
        "token_count": 5,
    })
    assert params == {"author": "alice", "items": ["ok"],
                      "nested": {"keep": 1}, "token_count": 5}
    # Deep staged facts keep (owner tree): depth past the
    # report-params default must not truncate to half facts.
    deep = {"keep": 1}
    for _ in range(20):
        deep = {"child": deep}
    judged = judged_gate_params(deep)
    node = judged
    for _ in range(20):
        node = node["child"]
    assert node == {"keep": 1}


def test_verdict_shadow_facts_refused():
    from src.common.gate_value import (
        automation_verdict_or_none, ops_verdict_or_none)
    assert ops_verdict_or_none(
        "batch_flush",
        {"empty": True, "batch_size": 0, "error": None},
        {"queue_len": 0, "Queue_Len": 5}) is None
    facts = {
        "assembly_value": "true", "backend_value": "native",
        "principal_kind": "human", "backend_kinds": ["native"],
        "principal_present": True, "space_present": True,
        "member_ok": True, "desktop_open": True,
        "Assembly_Value": "false",
    }
    verdict = {
        "allowed": True, "reason": "open",
        "assembly_open": True, "backend_open": True,
        "principal_open": True, "space_open": True,
        "backend_kind": "native", "principal_kind": "human",
    }
    assert automation_verdict_or_none(verdict, facts) is None
    del facts["Assembly_Value"]
    assert automation_verdict_or_none(verdict, facts) == verdict
