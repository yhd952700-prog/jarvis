"""Cost anomaly adapter residual shapes (cost-check-b 2026-12-27).

Probe-proven: huge-int ledger cost OverflowError'd the whole
scan; bare-string/dict/None rows iterated garbage or crashed;
container/bool/NaN min_days/threshold crashed or rode into IPC
(threshold error echoed the value); rows_truncated="false" read
True; container today crashed; 100k-char actor rode to the
report; scan_and_pause read paused="false" as paused (fake
pause), container delegated_to rode out, non-dict result
crashed. Verdict rows from the core were trusted blindly
(KeyError / container tier riding).
"""
import pytest

import src.ai.cost_anomaly as ca
from src.ai.cost_anomaly import scan_and_pause, scan_cost_anomaly


class _Client:
    def __init__(self, verdict=None):
        self.verdict = verdict or {"tier": "ready", "bots": []}
        self.params = None

    def call(self, method, space, params):
        self.params = params
        # Echo one judged row per requested bot by default.
        if self.verdict.get("bots") is None:
            bots = [{"index": b["index"], "tier": "normal"}
                    for b in params["bots"]]
            return {"tier": "ready", "bots": bots}
        return self.verdict


@pytest.fixture
def client(monkeypatch):
    fake = _Client({"tier": "ready", "bots": None})
    monkeypatch.setattr(
        "src.dual_engine.cost_anomaly.default_client",
        lambda: fake)
    return fake


def _row(day=20, cost=1.0, bot="b1"):
    return {"actor": bot,
            "created_at": f"2026-12-{day:02d}T00:00:00",
            "cost": cost}


def test_huge_int_cost_is_unknown_not_crash(client):
    report = scan_cost_anomaly([_row(cost=10 ** 400)])
    assert report["unknown_price_rows"] == 1
    assert report["bots"] == []


def test_rows_shape_judged(client):
    for bad in ("abc", {"a": 1}, None, 42):
        with pytest.raises(ValueError) as exc:
            scan_cost_anomaly(bad)
        assert "SECRET" not in str(exc.value)


def test_params_judged_no_echo(client):
    for kwargs in ({"min_days": {"x": "SECRET"}},
                   {"min_days": True}, {"min_days": 0},
                   {"min_days": 10 ** 9},
                   {"threshold": "SECRET"},
                   {"threshold": float("nan")},
                   {"threshold": float("inf")},
                   {"threshold": -1},
                   {"today": {"x": "SECRET"}}):
        with pytest.raises(ValueError) as exc:
            scan_cost_anomaly([], **kwargs)
        assert "SECRET" not in str(exc.value)


def test_rows_truncated_flag_true_only(client):
    report = scan_cost_anomaly([], rows_truncated="false")
    assert report["rows_truncated"] is False
    assert client.params["rows_truncated"] is False


def test_actor_bounded_label(client):
    report = scan_cost_anomaly([_row(bot="A" * 100000)])
    assert report["bots"] == []
    assert report["unattributed_rows"] == 1
    report = scan_cost_anomaly([_row(bot="b1\nSECRET")])
    assert "SECRET" not in str(report["bots"])


def test_verdict_shape_judged(monkeypatch):
    fake = _Client({"tier": {"s": "SECRET"}, "bots": "nope"})
    monkeypatch.setattr(
        "src.dual_engine.cost_anomaly.default_client",
        lambda: fake)
    with pytest.raises(ValueError) as exc:
        scan_cost_anomaly([_row()])
    assert "SECRET" not in str(exc.value)
    fake.verdict = {"tier": "ready", "bots": [
        {"index": 0, "tier": {"s": "SECRET"},
         "median_daily_cost": {"s": "SECRET"},
         "mean_daily_cost": float("nan"),
         "judgement_basis": {"s": "SECRET"}}]}
    report = scan_cost_anomaly([_row()])
    assert "SECRET" not in str(report)
    assert report["anomalies"] == []


def test_scan_and_pause_result_judged(monkeypatch):
    monkeypatch.setattr(
        ca, "scan_cost_anomaly",
        lambda rows, **k: {"anomalies": [{
            "bot_id": "b1", "day": "2026-12-20", "cost": 99,
            "median_daily_cost": 1}]})
    report = scan_and_pause([], control_fn=lambda *a, **k: {
        "paused": "false", "delegated_to": {"s": "SECRET"}})
    assert report["actions"][0]["paused"] is False
    assert "SECRET" not in str(report["actions"])
    report = scan_and_pause([], control_fn=lambda *a, **k: "nope")
    assert report["actions"][0]["paused"] is False
