"""Source-check-b guard: RSS source adapter envelope and
verdict backfill shapes fail closed (rss_value sole authority).
Probes use fake transports/judges and temp dirs only."""
import json

import pytest

from src.common.rss_value import (
    rss_status_verdict_or_none,
    rss_subscription_verdict_or_none,
)
from src.dual_engine import rss_status as st
from src.dual_engine import rss_subscription_judgement as sub

SECRET = {"api_key": "SECRETVALUE"}
MODULES = [st, sub]


def test_envelope_and_build_judged():
    for mod in MODULES:
        assert mod.envelope_space_id(SECRET) == "global_legacy"
        assert mod.envelope_space_id("x" * 100000) == "global_legacy"
        assert mod.envelope_space_id(" s1 ") == "s1"
        method = next(iter(mod.METHODS))
        for bad_method in (["x"], "evilSECRET", None):
            with pytest.raises(Exception) as exc:
                mod.build_request(bad_method, "s1", {})
            assert "SECRET" not in str(exc.value)
        with pytest.raises(Exception):
            mod.build_request(method, "s1", "abc")
        req = mod.build_request(method, "s1", dict(SECRET))
        assert req["params"] == {}
        with pytest.raises(Exception):
            mod.build_request(method, SECRET, {})


def test_unwrap_and_transport_no_echo():
    for mod in MODULES:
        with pytest.raises(Exception):
            mod.unwrap_response(["x"])
        with pytest.raises(Exception) as exc:
            mod.unwrap_response({"ok": False, "error": {
                "name": SECRET, "message": SECRET,
                "reason": SECRET, "params": SECRET}})
        assert "SECRETVALUE" not in str(exc.value)
        client_cls = (st.RssStatusClient if mod is st
                      else sub.RssSubscriptionClient)
        method = next(iter(mod.METHODS))

        def boom(request):
            raise RuntimeError("SECRETVALUE boom")

        with pytest.raises(Exception) as exc:
            client_cls(boom).call(method, "s1", {})
        assert "SECRETVALUE" not in str(exc.value)
        with pytest.raises(Exception):
            client_cls(None).call(method, "s1", {})


def test_sidecar_garbage_zero_reach_and_outcome_judged():
    for mod in MODULES:
        seen = []

        class Fake:
            def call(self, *args, **kwargs):
                seen.append(args)
                return {"outcome": {"action": "ok"}}

        transport = mod.sidecar_transport(Fake())
        for bad in ({"space_id": SECRET, "method": ["x"],
                     "params": "abc"},
                    {"space_id": "s1", "method": ["x"],
                     "params": {}},
                    {"space_id": "s1",
                     "method": next(iter(mod.METHODS)),
                     "params": "abc"},
                    ["x"]):
            with pytest.raises(Exception):
                transport(bad)
        assert seen == []

        class FakeBad:
            def call(self, *args, **kwargs):
                return ["x"]

        with pytest.raises(Exception):
            mod.sidecar_transport(FakeBad())({
                "space_id": "s1",
                "method": next(iter(mod.METHODS)), "params": {}})


def test_subscription_verdict_backfill():
    # list -1 wraps to another Space; extra secret key rides.
    assert rss_subscription_verdict_or_none(
        {"action": "ok", "indices": [-1]},
        {"phase": "list", "space_eq": [True, False]}) is None
    assert rss_subscription_verdict_or_none(
        {"action": "ok", "indices": [0], "api_key": "x"},
        {"phase": "list", "space_eq": [True, False]}) is None
    assert rss_subscription_verdict_or_none(
        {"action": "ok", "indices": [0]},
        {"phase": "list", "space_eq": [True, False]}) is not None
    # delete keep wrap / wrong keep set.
    params = {"phase": "delete",
              "sub_id_eq": [True, False],
              "sub_space_eq": [True, False],
              "entry_id_eq": [True, False],
              "entry_space_eq": [True, False],
              "seen_id_eq": [], "seen_space_eq": []}
    assert rss_subscription_verdict_or_none(
        {"action": "ok", "index": 0, "keep_subscriptions": [-1],
         "keep_entries": [1], "keep_seen": []}, params) is None
    assert rss_subscription_verdict_or_none(
        {"action": "ok", "index": 0, "keep_subscriptions": [1],
         "keep_entries": [1], "keep_seen": []},
        params) is not None
    # enabled="false" / interval garbage / fake ok past refusal.
    gate = {"phase": "add_gate", "name_empty": False,
            "name_length": 3, "url_error": False,
            "interval_error": False, "interval_value": 3600,
            "enabled": False}
    assert rss_subscription_verdict_or_none(
        {"action": "ok", "name_keep": 3, "interval": 3600,
         "enabled": "false"}, gate) is None
    assert rss_subscription_verdict_or_none(
        {"action": "ok", "name_keep": 3, "interval": 3600,
         "enabled": False}, gate) is not None
    assert rss_subscription_verdict_or_none(
        {"action": "ok", "interval": 999999},
        {"phase": "interval", "interval_error": False,
         "interval_value": 999999}) is None
    assert rss_subscription_verdict_or_none(
        {"action": "ok"},
        {"phase": "space", "space_empty": True}) is None
    assert rss_subscription_verdict_or_none(
        ["x"], {"phase": "space", "space_empty": False}) is None


def test_status_verdict_backfill():
    params = {"space_code": 0,
              "entries": [
                  {"space_code": 0, "has_title": True,
                   "published_truthy": True},
                  {"space_code": 1, "has_title": True,
                   "published_truthy": True}],
              "limit": {"truthy": True, "value": "50",
                        "error": None}}
    assert rss_status_verdict_or_none(
        {"kept": [-1], "error": None}, "entries", params) is None
    assert rss_status_verdict_or_none(
        {"kept": [1], "error": None}, "entries", params) is None
    assert rss_status_verdict_or_none(
        {"kept": [0], "error": None}, "entries",
        params) is not None
    assert rss_status_verdict_or_none(
        {"kept": [0], "error": "SECRET"}, "entries",
        params) is None
    status_params = dict(params)
    status_params.update({
        "failure_codes": [2],
        "subs": [{"space_code": 0, "enabled": True,
                  "status_code": 2},
                 {"space_code": 1, "enabled": True,
                  "status_code": 2}],
        "first_entry_space_codes": [0, 1]})
    good = {"subscriptions": 1, "enabled": 1, "entries": 1,
            "failing": 1, "latest_index": 0,
            "latest_at_from": "published_at", "error": None}
    assert rss_status_verdict_or_none(
        good, "status", status_params) is not None
    for bad in (dict(good, subscriptions=999),
                dict(good, latest_index=-1),
                dict(good, latest_at_from="api_key"),
                dict(good, api_key="SECRETVALUE")):
        assert rss_status_verdict_or_none(
            bad, "status", status_params) is None


def test_caller_list_cross_space_blocked(tmp_path, monkeypatch):
    from src.ai import rss_monitor as rm

    path = tmp_path / "rss.json"
    path.write_text(json.dumps({
        "subscriptions": [
            {"id": "a", "space_id": "s1"},
            {"id": "b", "space_id": "s2"}],
        "entries": [], "seen_keys": []}))

    def fake_judge(method, envelope, params):
        if params.get("phase") == "space":
            return {"action": "ok"}
        return {"action": "ok", "indices": [-1]}

    monkeypatch.setattr(sub, "judge", fake_judge)
    with pytest.raises(rm.RssError):
        rm.list_subscriptions(space_id="s1", path=path)
