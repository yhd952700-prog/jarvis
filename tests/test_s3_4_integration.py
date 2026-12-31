"""S3-4 协调员合并集成测试：GOV 数据面与 PATROL / EXEC 的接线。

两条接线都是各线在并行施工时预留、由协调员在合并树上接通的：
1. PATROL 巡检的默认急停读数须同时认 GOV 总急停（落盘状态）——
   GOV 急停触发时巡检绝不自动拉起任何 Bot。
2. EXEC 桌面控制默认服务的白名单检查点须绑到 GOV B3 数据面——
   高危「电脑操控」类别只有机主逐项授权过的 Bot 才放行，其余默认拒绝。
"""

import asyncio

import pytest

from src.ai import governance_control as gov_mod
from src.ai.governance_control import GovernanceControl


@pytest.fixture()
def gov(tmp_path, monkeypatch):
    ctl = GovernanceControl(
        tmp_path / "gov.json", audit_fn=lambda *a, **k: None
    )
    monkeypatch.setattr(gov_mod, "_default", ctl)
    return ctl


@pytest.fixture()
def no_legacy_estop(monkeypatch):
    class _Off:
        # 与真实 EmergencyStop 同形：active 是 @property 不是方法。
        # 旧桩写成方法形恰好喂饱了 bot_patrol 的 .active() 误写，
        # R3 F-1 修复后桩必须回到真实接口形状。
        @property
        def active(self):
            return False

    monkeypatch.setattr(
        "src.automation.estop.get_emergency_stop", lambda: _Off()
    )


class _FakePump:
    def __init__(self, status):
        self._status = status
        self.tried_reports = []

    def status(self):
        return dict(self._status)


class _Queue:
    def status(self):
        return {}


def _run_patrol(tmp_path, pumps):
    from src.ai.bot_patrol import run_patrol_once

    restarts = []
    coro = run_patrol_once(
        pumps=pumps,
        queue=_Queue(),
        restarter=lambda pump: restarts.append(pump),
        notifier=lambda *a, **k: {},
        anomaly_notifier=lambda *a, **k: {},
        probation_lookup=lambda bot_id: "promoted",
        state_path=tmp_path / "patrol-state.json",
    )
    return asyncio.run(coro), restarts


def test_patrol_default_estop_reads_governance(gov, no_legacy_estop, tmp_path):
    pump = _FakePump({"bot_id": "bot-x", "state": "idle", "resident": False})
    gov.trigger_estop(actor="owner", owner=True, reason="integration test")
    report, restarts = _run_patrol(tmp_path, {"bot-x": pump})
    assert report["estop_active"] is True
    assert report["bots"][0]["verdict"] == "protected"
    assert report["bots"][0]["reason"] == "emergency_stop"
    assert restarts == []


def test_patrol_without_governance_estop_not_protected(
    gov, no_legacy_estop, tmp_path
):
    pump = _FakePump({"bot_id": "bot-x", "state": "idle", "resident": False})
    report, _restarts = _run_patrol(tmp_path, {"bot-x": pump})
    assert report["estop_active"] is False
    assert report["bots"][0]["verdict"] != "protected"


def test_desktop_default_service_wired_to_governance_whitelist(gov):
    from src.ai.desktop_control import service as svc_mod

    svc_mod.reset_default_service()
    try:
        service = svc_mod.get_default_service()
        # 未授权：高危「电脑操控」默认拒绝（fail-closed）。
        with pytest.raises(svc_mod.WhitelistDeniedError):
            service._check_whitelist("bot-x")
        # 机主逐项授权后只放行被授权的 Bot。
        gov.grant_tool(
            "bot-x", svc_mod.TOOL_NAME, actor="owner", owner=True
        )
        service._check_whitelist("bot-x")
        with pytest.raises(svc_mod.WhitelistDeniedError):
            service._check_whitelist("bot-y")
    finally:
        svc_mod.reset_default_service()
