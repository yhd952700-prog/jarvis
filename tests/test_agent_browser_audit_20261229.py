"""agent-browser audit guard (vercel-labs/agent-browser, Apache-2.0).

Learned design: snapshot refs (@e1) describe the page at snapshot
time; after navigation or a DOM change refs are stale and must be
re-snapshotted before acting. Jarvis had no snapshot-ref judgement
authority. Garbage/stale refs must never act.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from common.browser_value import judged_snapshot_ref, snapshot_ref_may_act


def test_fresh_ref_acts():
    assert judged_snapshot_ref("@e1", 3, 3) == 1
    assert judged_snapshot_ref("@e42", 0, 0) == 42
    assert snapshot_ref_may_act("@e7", 5, 5) is True


def test_stale_generation_refused():
    assert judged_snapshot_ref("@e1", 3, 4) is None
    assert judged_snapshot_ref("@e1", 4, 3) is None
    assert snapshot_ref_may_act("@e1", 3, 4) is False


def test_garbage_ref_refused():
    for bad in ("e1", "@e0", "@e-1", "@e01", "@E1", "@e1 ", " @e1",
                "@e1x", "@e", "", None, 1, True, "@e999999999999"):
        assert judged_snapshot_ref(bad, 1, 1) is None, bad


def test_garbage_generation_refused():
    for bad in (None, "3", 3.0, True, -1):
        assert judged_snapshot_ref("@e1", bad, 3) is None, bad
        assert judged_snapshot_ref("@e1", 3, bad) is None, bad
