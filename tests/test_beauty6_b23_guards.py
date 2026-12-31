"""Beauty6 b23: backend-all frontend reflection (Hughes令).

The 5 not-reflected families from BACKEND-FRONTEND-RECONCILE
(multimodal/sync/tech-ops/trust/workspace) get real entries in the
existing settings page, wired to real backend routes through the
adapter; 22-question detail checklist lands in UI coverage doc.
Shape unchanged, no new first-level entry.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISLAND = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
    encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
HOST = (ROOT / "ui2-clean/assets/host-settings.js").read_text(
    encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")
RECONCILE = (ROOT / "docs/BACKEND-FRONTEND-RECONCILE-20261226.md").read_text(
    encoding="utf-8")


def test_b23_five_families_adapter_routes():
    for route in ("/v1/multimodal/status", "/v1/multimodal/perceive",
                  "/v1/sync/status", "/v1/sync/pairing-token",
                  "/v1/sync/peers", "/v1/sync/enable", "/v1/sync/run",
                  "/v1/tech-ops/logs/analyze",
                  "/v1/tech-ops/api-debug/execute",
                  "/v1/tech-ops/db/query",
                  "/v1/trust/", "/v1/workspace/name"):
        assert route in INDEX, route
    for fn in ("multimodalStatus", "multimodalPerceive", "syncStatus",
               "syncPairingToken", "syncAddPeer", "syncEnable",
               "syncRun", "techOpsLogAnalyze", "techOpsApiDebug",
               "techOpsDbQuery", "trustStatus", "workspaceName",
               "workspaceNameSet"):
        assert fn in INDEX, fn


def test_b23_settings_entries_chinese():
    for label in ("图片理解", "多端同步", "技术运维", "信任状态",
                  "工作区名字"):
        assert label in ISLAND, label
    assert "onB23" in ISLAND and "onB23" in HOST
    # Honest unconnected copy, no fake success.
    assert "还没连接后端" in ISLAND.split('<Line t="图片理解"')[1][:400]


def test_b23_checklist_22_questions():
    assert "二十二问" in CHECKLIST
    for q in ("看得懂吗", "找得到吗", "状态分得清吗", "点了有反应吗",
              "重复吗", "空的时候好看吗", "多了还撑得住吗",
              "手机上一样吗", "后端有的都体现了吗", "数字对得上吗",
              "删错了能救吗", "断网", "刷新回来还在吗",
              "键盘能走完吗", "深色", "第一次来懂吗", "等得起吗",
              "权限分得清吗", "时间对吗", "弹窗压得住吗",
              "图标认得出吗", "跟定版比变了吗", "横着比"):
        assert q in CHECKLIST, q


def test_b23_reconcile_updated():
    assert "没体现 0" in RECONCILE or "没体现0" in RECONCILE
