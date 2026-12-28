"""watchdog-check-d guards: residual watchdog surfaces.

watchdog first/c, watch a-c, pressure, reliability judged
surfaces not redone. Residual: shadow/namespace/reserved/
secret component identities beside the bare one (separate
restart budget, triple restart), secret/bidi detail and
counts keys riding report+ledger, evil subclass hooks
crashing judgement, fullwidth state, -0.0 attr.
"""
from __future__ import annotations

from src.common.reliability_value import (
    clock_or_none, counts_or_none, detail_text, identity_or,
    otel_attributes, pid_or_none, state_or_unknown,
)
from src.reliability.self_heal import Component, SelfHealWatchdog

SECRET = "sk-" + "A" * 24


class _EvilStr(str):
    def strip(self, *a):  # noqa: ANN002, ANN202
        raise RuntimeError("boom")


class _EvilDict(dict):
    def items(self):  # noqa: ANN202
        raise RuntimeError("boom")


class _EvilInt(int):
    def __le__(self, other):  # noqa: ANN001, ANN202
        raise RuntimeError("boom")


def test_identity_shadow_namespace_reserved_secret() -> None:
    for bad in ("agent:gateway", "human/gateway", "gаteway",
                "null", "CON", "con.txt", "gateway.", SECRET,
                "gate\u202eway", "gate\u200bway", "gateway\u20d0",
                _EvilStr("gateway")):
        assert identity_or(bad, "unknown") == "unknown", bad
    assert identity_or("gateway", "unknown") == "gateway"
    assert identity_or("café", "unknown") == "café"
    assert identity_or("员工运行时", "unknown") == "员工运行时"


def test_detail_and_counts_secret_shadow() -> None:
    assert detail_text(f"token {SECRET}") == ""
    assert detail_text("正常 detail") == "正常 detail"
    assert counts_or_none({"ok": 1, "ｏｋ": 2}) is None
    assert counts_or_none({"ok": 1, SECRET: 2}) == {"ok": 1}
    assert counts_or_none(_EvilDict(ok=1)) is None
    assert counts_or_none({"ok": _EvilInt(1)}) == {}


def test_exact_types_and_canonical_state() -> None:
    assert pid_or_none(_EvilInt(5)) is None
    assert pid_or_none(5) == 5
    assert clock_or_none(_EvilInt(5)) is None
    assert state_or_unknown("ｄｏｗｎ") == "down"
    assert state_or_unknown(_EvilStr("down")) == "unknown"
    attrs = otel_attributes({"x": -0.0, "ｘ": 1.0, SECRET: 2})
    assert attrs == {"x": 0.0}
    assert otel_attributes(_EvilDict(x=1)) == {}


def test_shadow_components_one_restart() -> None:
    calls = []

    def mk(cid):  # noqa: ANN001, ANN202
        return Component(
            cid, cid, lambda: {"state": "down"},
            restart=lambda: (calls.append(cid), {"ok": True})[1])

    watchdog = SelfHealWatchdog(
        components=[mk("gateway"), mk("gаteway"),
                    mk("agent:gateway"), mk("gateway")],
        clock=lambda: 1000.0)
    report = watchdog.check_once()
    assert calls == ["gateway"]
    assert [c["id"] for c in report["components"]] == ["gateway"]
