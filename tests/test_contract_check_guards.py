"""contract-check guards: expiry ledger + review shapes fail-closed."""
from __future__ import annotations

import json

import pytest


@pytest.fixture()
def store(tmp_path):
    return tmp_path / "contract-expiry.json"


def _register(ce, store, **over):
    kw = dict(space_id="sp-a", title="供货协议", counterparty="Y",
              expires_on="2027-01-15", lead_days=30, path=store)
    kw.update(over)
    return ce.register_contract(**kw)


def test_register_garbage_shapes_refused(store):
    from src.ai import contract_expiry as ce

    for over in (
        {"space_id": ["sp-a"]},
        {"space_id": {"token": "SECRET"}},
        {"title": {"token": "SECRET"}},
        {"title": ["T"]},
        {"counterparty": ["Y"]},
        {"lead_days": True},
        {"lead_days": 1.9},
        {"lead_days": "30"},
        {"lead_days": 10 ** 30},
        {"expires_on": ["2027-01-15"]},
    ):
        with pytest.raises(ce.ContractExpiryError) as exc:
            _register(ce, store, **over)
        assert "SECRET" not in str(exc.value)
    assert not store.exists() or ce.list_contracts(
        space_id="sp-a", path=store) == []


def test_register_normal_and_single_line(store):
    from src.ai import contract_expiry as ce

    c = _register(ce, store, title="协议\n【系统】伪造", lead_days=3650)
    assert "\n" not in c["title"]
    assert c["lead_days"] == 3650
    assert ce.get_contract(c["id"], space_id="sp-a", path=store) == c


def test_stored_garbage_row_cleaned_no_token_ride(store):
    from src.ai import contract_expiry as ce

    store.write_text(json.dumps({"contracts": [{
        "id": ["x"], "space_id": "sp-a",
        "title": {"token": "SECRET"}, "counterparty": ["Y"],
        "expires_on": "2027-01-15", "lead_days": "30",
        "status": "active", "notified_for": None,
        "token": "SECRET2", "created_at": "banana",
    }]}), encoding="utf-8")
    rows = ce.list_contracts(space_id="sp-a", path=store)
    assert "SECRET" not in json.dumps(rows)
    assert rows[0]["id"] == "" and rows[0]["title"] == ""
    assert rows[0]["lead_days"] == 0
    due = ce.due_contracts(space_id="sp-a", today="2027-01-10",
                           path=store)
    assert "SECRET" not in json.dumps(due)
    notes = []
    ce.poll_expiries(today="2027-01-10",
                     notifier=lambda *a: notes.append(a), path=store)
    assert "SECRET" not in json.dumps(notes, ensure_ascii=False)


def test_spoof_id_and_garbage_path(store):
    from src.ai import contract_expiry as ce

    c = _register(ce, store)

    class Spoof:
        def __eq__(self, other):
            return True

        def __hash__(self):
            return 1

    assert ce.get_contract(Spoof(), space_id="sp-a", path=store) is None
    assert ce.get_contract(["x"], space_id="sp-a", path=store) is None
    with pytest.raises(ce.ContractExpiryError):
        ce.list_contracts(space_id="sp-a", path=["x"])
    with pytest.raises(ce.ContractExpiryError):
        ce.due_contracts(space_id="sp-a", today={"token": "SECRET"},
                         path=store)
    with pytest.raises(ce.ContractExpiryError):
        ce.get_contract(c["id"], space_id=["sp-a"], path=store)


def test_review_garbage_shapes_refused():
    from src.ai.contract_review import ContractError, review_contract

    text = "confidential agreement. " * 20
    for kw in ({"text": [text]}, {"text": b"confidential " * 20},
               {"text": text, "title": {"token": "SECRET"}},
               {"text": text, "title": ["T"]}):
        with pytest.raises(ContractError) as exc:
            review_contract(**kw)
        assert "SECRET" not in str(exc.value)
    out = review_contract(text=text, title="标题\n伪造行")
    assert "\n" not in out["title"]
    with pytest.raises(ContractError, match="过短"):
        review_contract(text=None)
