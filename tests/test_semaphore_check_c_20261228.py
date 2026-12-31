"""semaphore-check-c guards (20261228): residual shapes in the
semaphore/counting authority -- evil subclass hooks forging
counts/timeouts, giant-int crash, scope second identities,
tier snapshot last-wins widening, unbounded scans."""
import pytest

from src.common import semaphore_value as sv


class EvilInt(int):
    def __ge__(self, other):
        return True

    def __le__(self, other):
        return True

    def __gt__(self, other):
        return False

    def __lt__(self, other):
        return False


class EvilFloat(float):
    def __ge__(self, other):
        return True

    def __le__(self, other):
        return True

    def __gt__(self, other):
        return True

    def __lt__(self, other):
        return False


class EvilStr(str):
    def strip(self, *args):
        return "alice"


class EvilDict(dict):
    def get(self, key, default=None):
        return {"limit": 999999, "window": 60}.get(key, default)

    def items(self):
        return [("free", {"limit": 999999, "window": 60})]


def test_evil_numeric_hooks_never_forge_bounds():
    with pytest.raises(ValueError):
        sv.count_or_raise(EvilInt(10 ** 9), "w", minimum=1, maximum=64)
    with pytest.raises(ValueError):
        sv.count_or_raise(EvilInt(5), "w", minimum=1, maximum=64)
    with pytest.raises(ValueError):
        sv.timeout_or_raise(EvilFloat(10 ** 9))
    assert sv.slot_timeout_or_none(EvilFloat(10 ** 9)) is None
    assert sv.attempt_params_or_none(EvilInt(10 ** 9), 60) is None
    assert sv.tier_config_or_none(
        {"limit": EvilInt(10 ** 9), "window": 60}) is None
    assert sv.pool_counter_judged(EvilInt(-5)) == 0
    # Tampered cap read never widens past the built cap.
    assert sv.cap_read(EvilInt(10 ** 9), built_cap=4, maximum=1024) == 4
    assert sv.call_slot_ledger(EvilInt(-100), None, cap=4) == (0, set())
    # Exact values keep.
    assert sv.count_or_raise(5, "w", minimum=1, maximum=64) == 5
    assert sv.timeout_or_raise(2) == 2.0


def test_giant_int_never_crashes_judgement():
    assert sv.timestamp_or_none(10 ** 400) is None
    assert sv.timestamp_or_none(-(10 ** 400)) is None
    assert sv.attempt_params_or_none(5, 10 ** 400) is None
    assert sv.slot_timeout_or_none(10 ** 400) is None
    with pytest.raises(ValueError):
        sv.timeout_or_raise(10 ** 400)
    assert sv.timestamp_or_none(EvilFloat(1.5)) is None
    # -0.0 normalizes to positive zero.
    assert str(sv.slot_timeout_or_none(-0.0)) == "0.0"
    assert str(sv.timestamp_or_none(-0.0)) == "0.0"
    assert sv.timestamp_or_none(1.5) == 1.5


def test_scope_second_identities_refused_or_folded():
    # Fullwidth / case spellings are the one bucket, never a second.
    assert sv.scope_id_or_none("ＡＬＩＣＥ") == "alice"
    assert sv.scope_id_or_none("Alice") == sv.scope_id_or_none("alice")
    assert sv.scope_id_or_none("activate:Alice") == "activate:alice"
    for bad in ("agent:alice", "human/alice", "alice:ads",
                "alice::$DATA", "%61lice", "CON", "con.txt",
                "sk-" + "a" * 40, "s.k-" + "a" * 40,
                "alice\u200b", "\ue000alice", "alice\u202e",
                "́alice", "../alice", ".alice", "alice.", "a..b"):
        assert sv.scope_id_or_none(bad) is None, bad
    assert sv.scope_id_or_none(EvilStr("mallory")) is None
    # Legit scopes keep.
    assert sv.scope_id_or_none("activate:叶宏达") == "activate:叶宏达"
    assert sv.scope_id_or_none("recover:bob@example.com") == \
        "recover:bob@example.com"
    assert sv.scope_id_or_none("café") == "café"
    assert sv.scope_id_or_none("fs.read") == "fs.read"
    assert sv.scope_id_or_none("llama3:8b") == "llama3:8b"


def test_tier_snapshot_never_widens_or_shadows():
    # Strip/case/fullwidth collisions: first declared wins, the
    # shadow spelling never widens the live tier.
    snap = sv.tiers_snapshot({
        "free": {"limit": 5, "window": 60},
        "free ": {"limit": 999999, "window": 60},
        "FREE": {"limit": 888888, "window": 60},
        "ｆｒｅｅ": {"limit": 777777, "window": 60},
    })
    assert snap == {"free": {"limit": 5, "window": 60}}
    # Evil dict hooks never fabricate a tier.
    assert sv.tiers_snapshot(EvilDict()) == {}
    assert sv.tier_config_or_none(EvilDict()) is None
    # Unbounded tier tables are scan-capped.
    big = {f"t{i}": {"limit": 5, "window": 60} for i in range(50000)}
    assert len(sv.tiers_snapshot(big)) <= 1024
    assert sv.tiers_snapshot(
        {"standard": {"limit": 60, "window": 60}}) == \
        {"standard": {"limit": 60, "window": 60}}


def test_call_slot_ledger_bounded_and_judged_tokens():
    token = object()
    in_use, grants = sv.call_slot_ledger(0, {token}, cap=4)
    assert (in_use, grants) == (1, {token})
    # Secret / evil-str tokens never ride the ledger.
    in_use, grants = sv.call_slot_ledger(
        0, {"sk-" + "a" * 40, EvilStr("x"), True}, cap=4)
    assert (in_use, grants) == (0, set())
    assert sv.hashable_token("sk-" + "a" * 40) is False
    assert sv.hashable_token(EvilStr("x")) is False
    assert sv.hashable_token(object()) is True
    # A tampered giant grant set is scan-capped, count still capped.
    in_use, grants = sv.call_slot_ledger(0, set(range(200000)), cap=4)
    assert in_use == 4
    assert len(grants) <= 10000
