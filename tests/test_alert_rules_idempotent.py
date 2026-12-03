"""R2 cold-start fix #5: production alert rule registration is idempotent.

Re-registering the same production rules at every boot used to rewrite
the whole alert store once per rule. With content-hash comparison, a
second registration with unchanged rules must perform zero store writes,
while a changed rule must still be written.
"""

import src.observability.alerts as alerts_module
from src.observability.alerts.store import AlertStore


def _count_saves(monkeypatch):
    counter = {"n": 0}
    real_save = AlertStore._save

    def counting(self):
        counter["n"] += 1
        return real_save(self)

    monkeypatch.setattr(AlertStore, "_save", counting)
    return counter


def test_second_install_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ALERTS_STORE_PATH", str(tmp_path / "alerts.json"))
    counter = _count_saves(monkeypatch)

    alerts_module.install_production_rules()
    first_writes = counter["n"]
    assert first_writes > 0

    counter["n"] = 0
    alerts_module.install_production_rules()
    assert counter["n"] == 0

    store = AlertStore()
    ids = {rule.id for rule in store.list_rules()}
    assert {
        "svc_heartbeat_missing",
        "err_rate_high",
        "latency_p99_high",
        "mem_usage_high",
        "cpu_usage_high",
        "audit_lag_high",
        "audit_write_failing",
    } <= ids


def test_changed_rule_is_written(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ALERTS_STORE_PATH", str(tmp_path / "alerts.json"))
    alerts_module.install_production_rules()

    store = AlertStore()
    rule = store.list_rules()[0]
    changed = type(rule)(**{**rule.__dict__, "name": "Changed Name"})
    counter = _count_saves(monkeypatch)
    store.add_rule(changed)
    assert counter["n"] == 1
    assert AlertStore().get_rule(rule.id).name == "Changed Name"
