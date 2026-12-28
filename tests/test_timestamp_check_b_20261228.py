"""timestamp-check-b: evil/影子/巨值残留。"""
from src.avatar_state.engine import AvatarState, Snapshot
from src.common.portable_value import judged_epoch_iso
from src.common.timestamp_value import clock_jump_threshold, judged_epoch


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("hook")


class EvilFloat(float):
    def __float__(self):
        raise RuntimeError("hook")


def test_clock_threshold_evil_and_shadow():
    assert clock_jump_threshold(EvilStr("5")) == 60.0
    assert clock_jump_threshold("1_0") == 60.0
    assert clock_jump_threshold("\u202e10") == 60.0
    assert clock_jump_threshold("１０") == 10.0
    assert clock_jump_threshold("10") == 10.0


def test_judged_epoch_str_shadow():
    assert judged_epoch("1_000", allow_str=True) is None
    assert judged_epoch("１０００", allow_str=True) == 1000.0
    assert judged_epoch(EvilStr("1000"), allow_str=True) is None


def test_portable_epoch_iso_no_crash():
    assert judged_epoch_iso(EvilStr("1000")) == ""
    assert judged_epoch_iso(EvilFloat(1000)) == ""
    assert judged_epoch_iso(10**400) == ""
    assert judged_epoch_iso("1_000") == ""
    assert judged_epoch_iso("１０００") == "1970-01-01T00:16:40"
    assert judged_epoch_iso(True) == ""
    assert judged_epoch_iso(1000) == "1970-01-01T00:16:40"


def test_snapshot_updated_at_iso_no_crash():
    def snap(v):
        return Snapshot(agent_id="a", state=AvatarState.IDLE, label_zh="x",
                        locked=False, base_state=AvatarState.IDLE, tasks={},
                        last_seq=0, last_event_id=None, updated_at=v)
    assert snap(float("inf")).updated_at_iso is None
    assert snap(10**30).updated_at_iso is None
    assert snap(True).updated_at_iso is None
    assert snap("1000").updated_at_iso is None
    assert snap(1000.0).updated_at_iso == "1970-01-01T00:16:40+00:00"
