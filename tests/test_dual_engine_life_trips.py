"""Life trips judgement sole authority is the TS core
(dual265 A): src/life/trips.py judges through
sidecar/src/life-trips-judgement.ts via the resident
test transport injected in conftest; only typed facts
cross IPC and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.life_trips_judgement as contract
from src.life import trips
from src.life._common import LifeError


def test_create_add_summary_list(tmp_path):
    path = tmp_path / "trips.json"
    trip = trips.create_trip(
        space_id="s1", title=" 京都 ", start="2027-01-02",
        end="2027-01-05", destination=" Kyoto ", path=path)
    assert trip["title"] == "京都"
    assert trip["destination"] == "Kyoto"
    assert "items" not in trip
    a = trips.add_item(
        space_id="s1", trip_id=trip["id"], kind="stay",
        title="hotel", start="2027-01-02T15:00",
        end="2027-01-04T11:00", cost="100.50",
        currency="jpy", path=path)
    b = trips.add_item(
        space_id="s1", trip_id=trip["id"], kind="activity",
        title="tour", start="2027-01-03T09:00",
        end="2027-01-03T10:00", cost="20", currency="CNY",
        booked_ref="BK1", path=path)
    c = trips.add_item(
        space_id="s1", trip_id=trip["id"], kind="transport",
        title="late", start="2027-01-06T09:00",
        end="2027-01-06T10:00", cost="5", currency="CNY",
        path=path)
    summary = trips.trip_summary(
        space_id="s1", trip_id=trip["id"], path=path)
    assert summary["days"] == 4
    assert summary["cost_by_currency"] == {
        "CNY": "25", "JPY": "100.50"}
    assert summary["unbooked"] == 2
    assert summary["conflicts"] == [[a["id"], b["id"]]]
    assert summary["outside_window"] == [c["id"]]
    assert summary["booking_placed"] is False
    listed = trips.list_trips(space_id="s1", path=path)
    assert listed["count"] == 1
    assert listed["trips"][0]["item_count"] == 3
    assert trips.list_trips(space_id="other", path=path)["count"] == 0


def test_gates_refuse_in_old_order(tmp_path):
    path = tmp_path / "trips.json"
    with pytest.raises(LifeError, match="space_id"):
        trips.create_trip(space_id=" ", title="x",
                          start="2027-01-02", end="2027-01-01",
                          path=path)
    with pytest.raises(LifeError, match="返程日早于出发日"):
        trips.create_trip(space_id="s1", title="x",
                          start="2027-01-02", end="2027-01-01",
                          path=path)
    # add_item: currency gate runs before the space gate
    with pytest.raises(LifeError, match="币种非法"):
        trips.add_item(space_id="", trip_id="t", kind="bogus",
                       title="x", start="2027-01-02T09:00",
                       end="2027-01-02T10:00", currency="CN",
                       path=path)
    with pytest.raises(LifeError, match="条目类型非法"):
        trips.add_item(space_id="s1", trip_id="t", kind="bogus",
                       title="x", start="2027-01-02T09:00",
                       end="2027-01-02T10:00", path=path)
    with pytest.raises(LifeError, match="行程不存在于本 Space"):
        trips.trip_summary(space_id="s1", trip_id="nope", path=path)


def test_probe_errors_propagate(tmp_path):
    class _Evil:
        def __bool__(self):
            raise RuntimeError("bool boom")

    with pytest.raises(RuntimeError, match="bool boom"):
        trips.create_trip(space_id=_Evil(), title="x",
                          start="2027-01-02", end="2027-01-03",
                          path=tmp_path / "t.json")


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        trips.list_trips(space_id="s1", path=tmp_path / "t.json")
    with pytest.raises(contract.SidecarUnavailableError):
        trips.create_trip(space_id="s1", title="x",
                          start="2027-01-02", end="2027-01-03",
                          path=tmp_path / "t.json")
