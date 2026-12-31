"""sync-check residual guards: adapter payload/turns, proof shape."""
import pytest


def _adapter():
    from src.sync.adapters import SyncAdapter
    class WB:
        def get_bot_unscoped(self, i): return None
        def upsert_bot_for_sync(self, o, p): self.saved = p
    class Conv:
        def get_chat_session(self, s, o): return None
        def load_turns(self, s): return []
        def append(self, *a, **k): self.appended = getattr(self, "appended", []) + [a]
    wb, conv = WB(), Conv()
    return SyncAdapter("owner", workbench=wb, conversations=conv), wb, conv


def test_put_garbage_payload_no_crash_no_write():
    a, wb, _ = _adapter()
    a.put("workbench_bots", {"id": "b1", "payload": [1, 2]})
    a.put("workbench_bots", {"id": ["b1"], "payload": {}})
    assert not hasattr(wb, "saved")


def test_put_scrubs_credentials_and_approval():
    a, wb, _ = _adapter()
    a.put("workbench_bots", {"id": "b1", "payload": {
        "name": "x", "api_key": "k", "approval_id": "a",
        "nested": {"token": "t"}, "vault_ref": "v"}})
    assert wb.saved["name"] == "x" and wb.saved["vault_ref"] == "v"
    assert "api_key" not in wb.saved and "approval_id" not in wb.saved
    assert wb.saved["nested"] == {}


def test_merge_turns_garbage_cleaned_not_crash():
    a, _, conv = _adapter()
    assert a.merge_append_only("conversations",
        {"id": "s1", "payload": {"turns": "abc"}}) == ("identical", [])
    out, _ = a.merge_append_only("conversations", {"id": "s1", "payload": {"turns": [
        {"turn": "banana", "role": "user", "content": "x"},
        {"turn": True, "role": "user", "content": "x"},
        {"turn": 1.9, "role": "user", "content": "x"},
        {"turn": 2, "role": ["user"], "content": "x"},
        {"turn": 3, "role": "user", "content": {"token": "t"}},
        {"turn": 4, "role": "user", "content": "real"},
    ]}})
    assert out == "applied"
    assert conv.appended == [("s1", 4, "user", "real")]


def test_proof_ts_only_true_int():
    from src.sync.transport import TransportError, make_proof, token_hash, verify_proof
    proof = make_proof("secret", "GET", "/x", 1000, "n", "pub")
    verify_proof([token_hash("secret")], "GET", "/x", 1000, "n", "pub", proof, now=1000)
    # HTTP 头恒为字符串：十进制整数字符串同判（ci16），余形拒绝。
    verify_proof([token_hash("secret")], "GET", "/x", "1000", "n", "pub", proof, now=1000)
    for bad in (1000.9, "10x0", True, None):
        with pytest.raises(TransportError):
            verify_proof([token_hash("secret")], "GET", "/x", bad, "n", "pub", proof, now=1000)
    with pytest.raises(TransportError):
        verify_proof([token_hash("secret")], "GET", "/x", 1000, ["n"], "pub", proof, now=1000)
