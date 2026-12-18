"""G1 右侧 Bot 操作台：四区真接口接线与诚实未接通（静态契约）。

覆盖：
- adapter 新增任务台账/ops 接管观察回放/桌面会话真接口并导出；
- 页面操作台四区（电脑/任务/活动/成果）+ 顶部状态 + 控制按钮齐全；
- 无真能力（画面流/浏览器/终端）明示未接通，无假按钮文案；
- 员工资料移独立抽屉，右侧不再渲染资料行；
- 状态复用 E 线 avatar_state 字段，不建第二状态机。
"""

from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
ADAPTER = (ROOT / "ui2-workbench" / "adapter.js").read_text(encoding="utf-8")


def test_adapter_real_endpoints_exported():
    for path in (
        "/v1/tasks?limit=50&assignee_id=",
        "/v1/tasks/batch",
        "/v1/ops/bots/",
        "/takeover",
        "/release",
        "/observe",
        "/v1/ops/replay/",
        "/v1/desktop-control/status",
        "/v1/desktop-control/sessions/",
    ):
        assert path in ADAPTER, path
    for name in (
        "listBotTasks",
        "getTaskDetail",
        "cancelTask",
        "observeBot",
        "takeoverBot",
        "releaseBot",
        "replayTask",
        "desktopStatus",
        "desktopSessionControl",
    ):
        assert f"{name}: {name}" in ADAPTER, name


def test_console_four_zones_and_controls():
    assert 'id="botconsole-g1-js"' in INDEX
    for zone in ("电脑", "任务", "活动", "成果"):
        assert zone in INDEX
    for action in ("pause", "stop", "takeover", "release", "results", "log", "refresh"):
        assert f'data-bc="{action}"' in INDEX or f'data-bc=\\"{action}\\"' in INDEX, action
    # 契约重锁（fix27 B）：4fd03415「抽屉与资料按钮对称/员工页去重」有意移除
    # 操作台头 data-bc="drawer" 员工资料钮，抽屉入口改走两端顶栏——桌面聊天
    # 顶栏「员工资料」(chatActs) + 手机 phDetailBtn，两端均真开 openDrawer；
    # act("drawer")/openBotDrawer 处理保留。旧标记不得回潮成重复入口。
    assert 'data-bc="drawer"' not in INDEX
    assert 'b.textContent="员工资料"' in INDEX
    assert 'id="phDetailBtn"' in INDEX and "员工资料</button>" in INDEX
    assert INDEX.count("openDrawer(e)") >= 2  # 桌面顶栏 + 手机顶栏
    assert 'if(kind==="drawer"){openDrawer(e);return}' in INDEX
    assert "Hughes 接管" in INDEX and "释放接管" in INDEX
    assert "停止当前任务" in INDEX and "打开成果" in INDEX and "执行日志" in INDEX


def test_honest_unconnected_no_fake_screen():
    # H1 后：浏览器/画面走真接口，终端仍明示未接通；无真画面不放假画面。
    assert "浏览器画面(真截图)" in INDEX
    assert "打开网页" in INDEX
    assert "终端" in INDEX and "未接通" in INDEX
    assert "不放假画面" in INDEX


def test_profile_moved_to_drawer():
    assert "bc-drawer" in INDEX
    assert "openBotDrawer" in INDEX
    # 抽屉内配置走既有 openEdit、归档走 archiveEmp（不另造保存路径）
    assert "openEdit(drawerEmp.id)" in INDEX
    assert "archiveEmp(drawerEmp.id)" in INDEX


def test_reuses_e_line_state_no_second_machine():
    # 操作台只读 E 线已写入的 activity/stateDetail/blocked/waiting
    assert "e.activity" in INDEX
    assert "e.blockedTasks" in INDEX
    assert "statusOf(e)" in INDEX
    # 页面零后端路径字符串（adapter 单接缝口径不变）
    g1 = INDEX.split('id="botconsole-g1-js"', 1)[1]
    assert "/v1/" not in g1 and "/api/v2/" not in g1
