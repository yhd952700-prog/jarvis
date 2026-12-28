"""trial-check-b guards (2026-12-28): shadow promotion never
re-requests, report whitelist/cost judged, secret never rides
output/error/usage, shadow usage never reads zero-complete,
Windows dir keys never collide, strict bounded report read."""
from __future__ import annotations

import json
import os

import pytest

from src.ai.trial_zone import TrialZone, estimate_cost
from src.common.trial_value import (
    clean_error, clean_output, clean_report, clean_usage, dir_key,
    routine_or_none, run_id_or_none)

FAKE = "sk-" + "A" * 24


class _Req:
    id = "apX"


class _Workflow:
    def __init__(self):
        self.submits = 0
        self.decisions = []

    def submit(self, **kw):
        self.submits += 1
        return _Req()

    def approve(self, *a):
        self.decisions.append(a)
        return object()

    def reject(self, *a):
        self.decisions.append(a)
        return object()


class _Gate:
    def __init__(self):
        self.workflow = _Workflow()


class _Formal:
    def __init__(self):
        self.created = []

    def load(self, name):
        return None

    def create_employee(self, **kw):
        self.created.append(kw["name"])


def _zone(tmp_path):
    gate, formal = _Gate(), _Formal()
    return TrialZone(root=tmp_path, formal_store=formal, gate=gate), gate, formal


def test_shadow_status_promotion_never_rerequests(tmp_path):
    zone, gate, _ = _zone(tmp_path)
    report = zone.run_trial("bot1", "例程", lambda ctx: {"output": "ok"})
    path = zone.run_dir("bot1", report["run_id"]) / "report.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(status="ｃｏｍｐｌｅｔｅｄ",
                promotion_status="ｐｅｎｄｉｎｇ",
                promotion_approval_id="apOld")
    path.write_text(json.dumps(data), encoding="utf-8")
    got = zone.get_report("bot1", report["run_id"])
    assert got["status"] == "completed"
    assert got["promotion_status"] == "pending"
    again = zone.request_promotion("bot1", report["run_id"])
    assert again["reason"] == "promotion_already_pending"
    assert gate.workflow.submits == 0
    data["promotion_status"] = "Ｐｒｏｍｏｔｅｄ"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert zone.request_promotion(
        "bot1", report["run_id"])["reason"] == "promotion_already_promoted"
    assert gate.workflow.submits == 0
    # shadow identity stock row reads as the addressed bot/run
    assert clean_report(
        {"bot": "ｂｏｔ１", "run_id": "ｔｒｉａｌ－１",
         "status": "completed", "promotion_status": "none"},
        "bot1", "trial-1")["bot"] == "bot1"


def test_report_whitelist_cost_and_timestamps_judged(tmp_path):
    report = clean_report(
        {"bot": "b", "run_id": "r", "status": "completed",
         "promotion_status": "none", "promotion_approval_id": "ap1",
         "note": FAKE, "blob": "x" * 100000, "run_dir": "/etc",
         "estimated_cost": {"cost": -999, "complete": "yes",
                            "unknown_calls": -5,
                            "usage": {"model": FAKE, "calls": 1}},
         "started_at": -5, "finished_at": 99999999999,
         "promotion_decided_at": "soon"}, "b", "r")
    assert "note" not in report and "blob" not in report
    assert "run_dir" not in report
    assert "promotion_approval_id" not in report
    assert report["estimated_cost"]["cost"] == 0.0
    assert report["estimated_cost"]["complete"] is False
    assert report["estimated_cost"]["unknown_calls"] == 0
    assert FAKE not in str(report)
    assert "started_at" not in report and "finished_at" not in report
    assert "promotion_decided_at" not in report
    # zone recomputes cost from judged usage; tampered cost ignored
    zone, _, _ = _zone(tmp_path)
    run = zone.run_trial("bot1", "例程", lambda ctx: {"output": "ok"})
    path = zone.run_dir("bot1", run["run_id"]) / "report.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["estimated_cost"] = {"cost": 999999, "complete": True,
                              "unknown_calls": 0, "usage": {}}
    data["run_dir"] = "/etc"
    path.write_text(json.dumps(data), encoding="utf-8")
    got = zone.get_report("bot1", run["run_id"])
    assert got["estimated_cost"]["cost"] == 0.0
    assert got["run_dir"] == str(path.parent)


def test_secret_never_rides_output_error_routine_model(tmp_path):
    assert FAKE not in clean_output("key " + FAKE)
    assert FAKE not in str(clean_output({"k": FAKE, FAKE: 1}))
    assert "s,k-" not in clean_output("s,k-" + "A" * 24)
    assert "ｓｋ－" not in clean_output("ｓｋ－" + "Ａ" * 24)
    assert "\u202e" not in clean_output("a\u202eb")
    assert FAKE not in clean_error("boom " + FAKE)
    assert routine_or_none("run " + FAKE) is None
    assert FAKE not in str(clean_usage({"model": FAKE, "calls": 1}))
    zone, _, _ = _zone(tmp_path)

    def boom(ctx):
        raise RuntimeError("key " + FAKE)

    report = zone.run_trial("bot1", "例程", boom)
    assert report["status"] == "failed" and FAKE not in report["error"]
    deep = []
    cur = deep
    for _ in range(5000):
        nxt = []
        cur.append(nxt)
        cur = nxt
    report = zone.run_trial(
        "bot1", "例程",
        lambda ctx: {"output": {"deep": deep, "giant": 10 ** 100000}})
    assert report["status"] == "completed"
    json.dumps(report)  # report stays serialisable, never crashes save


def test_shadow_usage_never_reads_zero_complete():
    folded = clean_usage({"model": "m", "ｔｏｋｅｎｓ＿ｉｎ": 1000,
                          "tokens_out": 5, "calls": 1})
    assert folded["tokens_in"] == 1000
    conflict = estimate_cost({"model": "m", "tokens_in": 10,
                              "ｔｏｋｅｎｓ＿ｉｎ": 99999, "calls": 1})
    assert conflict["complete"] is False
    garbage = estimate_cost({"model": "m", "tokens_in": "50", "calls": 1})
    assert garbage["complete"] is False
    labels = clean_usage({"by_label": {
        "GPU": {"calls": 1}, "ｇｐｕ": {"calls": 2}, "gpu": {"calls": 3}}})
    assert len(labels["by_label"]) == 1
    many = {f"bad{i}": "junk" for i in range(20000)}
    many["late"] = {"calls": 1}
    assert "late" not in clean_usage({"by_label": many}).get("by_label", {})

    class Evil(dict):
        def get(self, key, default=None):
            return FAKE

    assert FAKE not in str(clean_usage(Evil()))


def test_windows_dir_keys_and_run_id_shapes():
    assert dir_key("bot1") == "bot1"
    assert dir_key("Bot1") != dir_key("bot1")
    assert dir_key("BOT1").casefold() != dir_key("Bot1").casefold()
    for key in ("CON", "con", "con.txt", "bot.", "...", "a" * 300):
        assert dir_key(key) not in (key, ".", "..")
        assert len(dir_key(key)) <= 110
    assert run_id_or_none("trial-abc123") == "trial-abc123"
    assert run_id_or_none("ｔｒｉａｌ－１") == "trial-1"
    for bad in (".trial", "trial.", "trial..1", "-trial", "trial:ads",
                "CON", "a/b", "x" * 129, ["trial-1"]):
        assert run_id_or_none(bad) is None


def test_strict_report_read_and_padded_lock(tmp_path):
    zone, gate, _ = _zone(tmp_path)
    report = zone.run_trial("bot1", "例程", lambda ctx: {"output": "ok"})
    assert zone.request_promotion(" bot1 ", report["run_id"])["ok"]
    assert sorted(os.listdir(tmp_path)) == ["bot1"]  # no stray lock dir
    path = zone.run_dir("bot1", report["run_id"]) / "report.json"
    path.write_text(
        '{"bot":"bot1","run_id":"%s","status":"failed",'
        '"status":"completed","promotion_status":"none","output":NaN}'
        % report["run_id"], encoding="utf-8")
    assert zone.get_report("bot1", report["run_id"]) is None
    path.unlink()
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps(
        {"bot": "bot1", "run_id": report["run_id"],
         "status": "completed", "promotion_status": "none",
         "output": "outside"}), encoding="utf-8")
    os.symlink(outside, path)
    assert zone.get_report("bot1", report["run_id"]) is None
    with pytest.raises(ValueError):
        TrialZone(root=123)
