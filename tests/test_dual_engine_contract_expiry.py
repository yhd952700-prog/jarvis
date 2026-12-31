"""Dual-engine 116A: contract expiry judgement TS sole authority."""
from __future__ import annotations

import pytest


def test_register_due_poll_renew_branches(tmp_path):
    from src.ai import contract_expiry as ce

    store = tmp_path / "contract-expiry.json"
    c = ce.register_contract(
        space_id="sp-a", title="供货框架协议", counterparty="Supplier X",
        expires_on="2027-01-15", lead_days=30, path=store)
    assert c["status"] == "active"
    assert ce.due_contracts(space_id="sp-a", today="2026-12-01",
                            path=store) == []
    due = ce.due_contracts(space_id="sp-a", today="2026-12-20",
                           path=store)
    assert [d["id"] for d in due] == [c["id"]]
    assert due[0]["days_left"] == 26
    notes = []
    out = ce.poll_expiries(
        today="2026-12-20",
        notifier=lambda eid, t, b: notes.append(eid) or {"ok": True},
        path=store)
    assert out == {"due": 1, "notified": 1, "errors": 0}
    assert c["id"] in notes[0]
    out2 = ce.poll_expiries(
        today="2026-12-21",
        notifier=lambda *a: notes.append(a) or {"ok": True},
        path=store)
    assert out2["notified"] == 0
    ce.renew_contract(c["id"], space_id="sp-a",
                      expires_on="2028-01-15", path=store)
    assert ce.due_contracts(space_id="sp-a", today="2027-01-20",
                            path=store) == []


def test_space_isolation_and_validation(tmp_path):
    from src.ai import contract_expiry as ce

    store = tmp_path / "contract-expiry.json"
    c = ce.register_contract(
        space_id="sp-a", title="保密协议", counterparty="Y",
        expires_on="2027-02-01", lead_days=7, path=store)
    assert ce.list_contracts(space_id="sp-b", path=store) == []
    assert ce.get_contract(c["id"], space_id="sp-b", path=store) is None
    with pytest.raises(ce.ContractExpiryError):
        ce.renew_contract(c["id"], space_id="sp-b",
                          expires_on="2028-02-01", path=store)
    with pytest.raises(ce.ContractExpiryError):
        ce.register_contract(space_id="", title="x", counterparty="y",
                             expires_on="2027-01-01", path=store)
    with pytest.raises(ce.ContractExpiryError):
        ce.register_contract(space_id="sp-a", title="x", counterparty="y",
                             expires_on="not-a-date", path=store)
    with pytest.raises(ce.ContractExpiryError):
        ce.register_contract(space_id="sp-a", title="x", counterparty="y",
                             expires_on="2027-01-01", lead_days=-1,
                             path=store)


def test_core_unavailable_fails_closed(tmp_path, monkeypatch):
    import src.dual_engine.contract_expiry as contract
    from src.ai import contract_expiry as ce

    def _down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(RuntimeError, match="core down"):
        ce.list_contracts(space_id="sp-a",
                          path=tmp_path / "contract-expiry.json")
