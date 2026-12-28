"""delegate-check-e: edge/encoded identity, garbage-prefix chain/caps,
split-secret text/params keys, registry tamper re-judgement."""
from src.ai.delegation_registry import DelegationRecord, DelegationRegistry
from src.common.delegate_value import (
    judged_action, judged_capabilities, judged_chain,
    judged_delegate_id, judged_delegate_text, judged_params,
    judged_principal, judged_space_id, judged_title,
)

BAD_IDS = [".alice", "alice.", "-alice", "(alice)", "[alice]",
           "../alice", "a//b", "a..b", "&#97;lice", "%61lice",
           "alice:ads.txt", "conin$", "CON", "con.txt", "(null)",
           "alice,", "alice!", "s,k-1234567890abcdef"]


def test_identity_shape_second_identity_refused():
    for bad in BAD_IDS:
        assert judged_principal(bad) == "", bad
        assert judged_delegate_id(bad) == "", bad
        assert judged_space_id(bad) == "", bad
        assert judged_action(bad) == "", bad
    assert judged_principal("alice") == "alice"
    assert judged_principal("café") == "café"
    assert judged_principal("llama3:8b") == "llama3:8b"
    assert judged_principal("jarvis.memory.search") == \
        "jarvis.memory.search"
    assert judged_action("*") == "*"
    assert judged_capabilities(
        [".read", "read", "%72ead", "../read", "conin$", "*"]) == \
        ("read", "*")


def test_garbage_prefix_cannot_hide_chain_or_caps():
    assert judged_chain([None] * 10000 + ["alice", ".alice"]) == \
        ("alice",)
    assert judged_capabilities([None] * 10000 + ["read"]) == ("read",)


def test_split_secret_text_and_params_keys():
    assert judged_title("do s,k-1234567890abcdef now") is None
    assert judged_delegate_text("err s,k-1234567890abcdef x") == ""
    assert judged_title("ordinary task") == "ordinary task"
    out = judged_params({"api,key": "v", "pass,word": "v",
                         "authorization": "v", "ok": 1,
                         "nested": {"t,o,k,e,n": "v2", "keep": "x"}})
    assert out == {"ok": 1, "nested": {"keep": "x"}}


def test_record_edge_identity_and_split_secret_goal():
    try:
        DelegationRecord("dlg_1", ".alice", "alice", "sp1")
        raise AssertionError("edge parent accepted")
    except ValueError:
        pass
    rec = DelegationRecord("dlg_1", "alice", "bob", "sp1",
                           goal="s,k-1234567890abcdef",
                           chain=("alice", ".alice"))
    assert rec.goal == ""
    assert rec.chain == ("alice",)


def test_registry_tamper_rejudged():
    reg = DelegationRegistry(recent_cap=2)
    rec = DelegationRecord("dlg_1", "alice", "bob", "sp1")
    rec.goal = "sk-1234567890abcdef1234"
    rec.status = "garbage"
    reg._active[rec.delegation_id] = rec
    reg._max_depth = 999
    reg._recent_cap = 10 ** 9
    att = reg.attribution("dlg_1")
    assert att["goal"] == ""
    assert att["status"] in ("active", "completed", "failed",
                             "cancelled")
    assert reg.attribution(".dlg_1") is None
    done = reg.finish("dlg_1", status="completed")
    assert done is not None and done.status == "completed"
    assert len(reg._recent) <= 10000


def test_registry_garbage_containers_fail_closed():
    reg = DelegationRegistry()
    reg._active = "garbage"
    reg._recent = None
    assert reg.list_active() == []
    assert reg.list_recent() == []
    assert reg.attribution("dlg_1") is None
    assert reg.finish("dlg_1") is None
