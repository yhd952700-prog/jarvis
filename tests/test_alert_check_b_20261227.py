"""alert-check-b: observability alert store residual shapes."""
import json

import pytest

from src.observability.alerts import store as store_mod
from src.observability.alerts.models import (
    Alert, AlertSeverity, AlertType)
from src.observability.alerts.store import AlertStore


def _alert(aid="a1"):
    return Alert(id=aid, alert_type=AlertType.CUSTOM, name="n",
                 severity=AlertSeverity.LOW, message="m", source="s")


def test_store_path_judged(tmp_path):
    for bad in ({"secret": "S"}, "", "  ", 123, True, ["x"]):
        with pytest.raises(ValueError) as exc:
            AlertStore(bad)
        assert "S" not in str(exc.value)
    ok = AlertStore(str(tmp_path / "a.json"))
    assert ok.list_alerts() == []


def test_tampered_hash_fields_do_not_ride(tmp_path):
    p = tmp_path / "a.json"
    p.write_text(json.dumps({
        "alerts": {}, "rules": {},
        "hash_alg": {"secret": "S2"},
        "hash_chain": [{"secret": "S3"}]}), encoding="utf-8")
    s = AlertStore(str(p))
    assert s._hash_alg is None
    assert s._hash_chain is None
    assert s.verify_integrity() is True  # empty store
    # unknown alg string also unverified, never rides into save crash
    p.write_text(json.dumps({
        "alerts": {}, "rules": {}, "hash_alg": "banana",
        "hash_chain": ["zz"]}), encoding="utf-8")
    s = AlertStore(str(p))
    assert s._hash_alg is None and s._hash_chain is None


def test_filters_and_stats_tampered(tmp_path):
    s = AlertStore(str(tmp_path / "a.json"))
    s.emit_alert(_alert(), dispatch=False)
    assert len(s.list_alerts({"severity": AlertSeverity.LOW})) == 1
    assert s.list_alerts([("severity", "x")]) == []
    assert s.list_alerts({("k",): 1}) == []
    assert s.list_alerts({"__class__": object}) == []
    s._alerts["bad"] = object()
    stats = s.get_stats()
    assert stats["total_alerts"] == 1
    assert stats["by_severity"] == {"LOW": 1}


def test_dispatch_flag_only_true(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(store_mod, "dispatch_alert",
                        lambda alert: calls.append(alert.id))
    s = AlertStore(str(tmp_path / "a.json"))
    s.emit_alert(_alert("a1"), dispatch="false")
    s.emit_alert(_alert("a2"), dispatch=1)
    assert calls == []
    s.emit_alert(_alert("a3"), dispatch=True)
    assert calls == ["a3"]
