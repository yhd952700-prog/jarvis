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
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）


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
        "getTask",
        "setTaskStatus",
        "opsObserve",
        "opsTakeover",
        "opsRelease",
        "replayTask",
        "desktopStatus",
        "desktopAct",
    ):
        assert f"{name}: {name}" in ADAPTER, name
    # fe25 单权威：重复通道整删，不得回潮（canonical 见上）
    for gone in ("observeBot", "takeoverBot", "releaseBot",
                 "desktopSessionControl"):
        assert gone not in ADAPTER, gone


def test_console_four_zones_and_controls():
    assert 'id="botconsole-g1-js"' in INDEX
    for zone in ("电脑", "任务", "活动", "成果"):
        assert zone in INDEX
    for action in ("pause", "stop", "results", "log", "refresh"):
        assert f'"{action}",null' in INDEX or f'data-bc="{action}"' in INDEX, action
    # button-opt B 合并：接管/交还唯一入口在电脑岛，botconsole 删重复槽
    # （act 处理保留）；旧重复槽不得回潮。
    bc = INDEX.split('id="botconsole-g1-js"', 1)[1].split("</script>", 1)[0]
    assert '"Hughes 接管","takeover"' not in bc
    assert '"释放接管","release"' not in bc
    assert 'else if(kind==="takeover")' in bc
    assert "交还入口在上方电脑区「交还派工」" in bc
    # 契约重锁（fix27 B）：4fd03415「抽屉与资料按钮对称/员工页去重」有意移除
    # 操作台头 data-bc="drawer" 员工资料钮，抽屉入口改走两端顶栏——桌面聊天
    # 顶栏「员工资料」(chatActs) + 手机 phDetailBtn，两端均真开 openDrawer；
    # act("drawer")/openBotDrawer 处理保留。旧标记不得回潮成重复入口。
    assert 'data-bc="drawer"' not in INDEX
    assert 'b.textContent="员工资料"' in INDEX
    # 手机顶栏员工资料走 mobile-island chip（phDetailBtn 旧标记已退役，
    # 基线 e4842a22 全文 0 处）；桌面顶栏直达在宿主。
    assert "员工资料" in INDEX
    assert INDEX.count("openDrawer(e)") >= 1  # 桌面顶栏
    assert 'if(kind==="drawer"){openDrawer(e);return}' in INDEX
    assert "交还派工" in INDEX  # 电脑岛唯一接管/交还入口（bundle 文案）
    assert "停止当前任务" in INDEX and "打开成果" in INDEX and "执行日志" in INDEX


def test_honest_unconnected_no_fake_screen():
    # 清理版等强重定向：电脑区 = 模块12。浏览器/画面走真接口，
    # 终端仍明示未接通；无真画面不放假画面。断言锚定模块12段内，
    # 防同名文案在别处冒充电脑区在位。
    comp = INDEX.split("/* 模块12 电脑执行", 1)[1].split("</script>", 1)[0]
    # 非 live 明示未连接、只承诺连接后真画面，不渲染假画面
    assert "演示模式：电脑未连接。正式版连接后显示真实画面。" in comp
    # 终端状态真值渲染：连上才显已连接，否则未接通+后端原因
    assert "'终端：'+(t.connected?\"已连接\":(\"未接通\"" in comp
    # 浏览器真接线：打开网页/看浏览器画面走 adapter 真接口
    assert 'data-comp="nav">打开网页</button>' in comp
    assert 'data-comp="bscreen">看浏览器画面</button>' in comp
    assert "A.browserScreen(id)" in comp
    # 画面图只在真帧 blob 到达后渲染；无真桌面如实标注、错误上屏
    assert 'if(c.frame)h+=\'<img class="frame" alt="电脑真实画面"' in comp
    assert "（当前系统无真画面）" in comp
    assert "原型不放假画面" in INDEX


def test_profile_moved_to_drawer():
    # 清理版等强重定向：旧 bc-drawer/openBotDrawer 已退役，员工资料
    # 移独立资料页（window.openEdit 只读页），右侧电脑区不再渲染
    # 资料行。资料页行齐全、性格未接通模型时诚实不编造。
    profile = INDEX.split(
        "/* 员工资料页:只读资料+编辑按钮,危险操作折叠底部 */", 1)[1]
    profile = profile.split("</script>", 1)[0]
    assert "window.openEdit=function(id){" in profile
    for row in ('row("生日"', 'row("性格",pers)', 'row("状态",status)',
                'row("空间",space)', 'row("部门"', 'row("汇报对象"',
                'row("模型",model)', 'row("用量","见设置 · 用量")'):
        assert row in profile, row
    assert "接通模型后由它自己讲述" in profile
    # 编辑走既有 openEditForm、归档/删除折叠危险操作走既有
    # archiveEmp/deleteEmp（不另造保存/处置路径），id 均 esc2 转义
    assert "openEditForm(\\''+esc2(e.id)+'\\')" in profile
    assert "+'<details class=\"jc-adv\"><summary>危险操作</summary>" in profile
    assert "onclick=\"archiveEmp(\\''+esc2(e.id)+'\\')\">归档</button>" in profile
    assert "onclick=\"deleteEmp(\\''+esc2(e.id)+'\\')\">删除</button>" in profile
    # 旧抽屉标记不得回潮
    assert "bc-drawer" not in INDEX
    assert "openBotDrawer" not in INDEX


def test_reuses_e_line_state_no_second_machine():
    # 清理版等强重定向：状态只读 E 线字段，不建第二状态机——
    # adapter 映射 activity/waiting_tasks、avatar_state 快照/增量
    # 写入 e.activity/stateDetail/waitingTasks/blockedTasks，
    # 显示统一经 statusOf/normalizeStatus，无事件不随机冒充。
    assert "activity: it.activity || null," in INDEX
    assert "waiting_tasks: Array.isArray(it.waiting_tasks) ? it.waiting_tasks : []," in INDEX
    assert "avatar_state.snapshot" in INDEX
    assert "e.activity=act;" in INDEX
    assert "e.stateDetail=d.detail;" in INDEX
    assert "e.waitingTasks=d.waiting_tasks;" in INDEX
    assert "e.blockedTasks=d.blocked_tasks;" in INDEX
    assert "(emp(id)||{}).activity" in INDEX
    assert ('function statusOf(e){if(!e)return"idle";if(e.paused)'
            'return"paused";return normalizeStatus(e.status)}') in INDEX
    assert "无事件不随机冒充：舞台只读员工 status/activity 字段。" in INDEX
    # 页面零后端路径字符串（adapter 单接缝口径不变）：清理版
    # adapter 内嵌在同一文件，须先剥内嵌 adapter 段再查页面代码；
    # 注释里的真源说明不算路径。剥后唯一残留是推送 SW 脚本 URL
    # （serviceWorker.register 必须给脚本地址、无法走 adapter
    # fetch），逐字枚举钉死，新增任何 /v1/ 即红。
    start = INDEX.index("/* adapter.js 内嵌")
    end = INDEX.index("</script>",
                      INDEX.index("window.JarvisAdapter = {", start))
    page = INDEX[:start] + INDEX[end:]
    code = re.sub(r"/\*.*?\*/", "", page, flags=re.S)
    assert "/api/v2/" not in code
    assert code.count("/v1/") == 1
    assert 'navigator.serviceWorker.register("/v1/push/sw.js"' in code
