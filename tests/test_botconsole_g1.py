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
    # ci-i:定版右区六键短标签，旧长标签不得回潮 (workbench_gate).
    for label in ('"暂停"', '"停止"', '"接管"', '"成果"', '"日志"', '"刷新"'):
        assert label in INDEX, label
    for gone in ("停止当前任务", "打开成果", "执行日志", "刷新任务与成果"):
        assert gone not in INDEX, gone


def test_honest_unconnected_no_fake_screen():
    # 电脑区迁 computer island：断言锚定 island 源码段内，
    # 防同名文案在别处冒充电脑区在位；宿主桥仍走 adapter 真接口。
    comp = (ROOT / "frontend/src/workbench/computer-island.tsx").read_text(
        encoding="utf-8")
    # 非 live 明示未连接、只承诺连接后真画面，不渲染假画面
    assert "电脑未连接" in comp  # ci-i honest unconnected label
    assert "不显示假画面" in comp
    # 终端状态真值渲染：会话/已启用/未接通三态如实
    assert "终端：{snap.terminal?.sessionActive" in comp
    assert ': snap.terminal?.enabled ? "已启用，未建会话" : "未接通"}' in comp
    # 浏览器真接线：打开网页/看浏览器画面经桥 onAction 回宿主
    assert 'onClick={() => bridge.onAction("nav", url)}>打开网页</button>' in comp
    assert 'onClick={() => bridge.onAction("bscreen")}>浏览器</button>' in comp  # ci22 short label
    assert "A.browserScreen(id)" in INDEX
    # 画面图只在真帧到达后渲染；无真桌面如实标注
    assert 'snap.frameUrl ? (' in comp
    assert '<img className="frame" alt="电脑真实画面" src={snap.frameUrl} />' in comp
    assert "（当前系统无真画面）" in comp


def test_profile_moved_to_drawer():
    # 员工资料移 profile island 只读页，右侧电脑区不再渲染资料行。
    # 资料页行齐全、性格未接通模型时诚实不编造。
    profile = (ROOT / "frontend/src/workbench/profile-island.tsx").read_text(
        encoding="utf-8")
    assert 'window.openEdit=function(id){openProfile(id,"view")};' in INDEX
    for row in ('<Row k="生日"', '<Row k="性格" v={pers} />',
                '<Row k="状态" v={data.statusLabel} />',
                # CEO 归属全部空间、非 CEO 显示所属空间（批准形态）
                '<Row k="空间" v={isChief ? "全部空间" : data.spaceLabel} />',
                '<Row k="部门"', '<Row k="汇报对象" v={data.bossLabel} />',
                '<Row k="模型"', '<Row k="用量" v="见设置 · 用量" />'):
        assert row in profile, row
    assert "接通模型后由它自己讲述" in profile
    # 编辑走 island edit 模式、归档/删除折叠危险操作经桥回宿主
    # archiveEmp/deleteEmp（不另造保存/处置路径）
    # 危险操作为 danger-zone 区块（查看/编辑两处），不再 details 折叠
    assert profile.count('<div className="danger-zone">') == 2
    assert profile.count('<div className="dz-title">危险操作</div>') == 2
    assert profile.count(
        "onClick={() => bridge.onArchive()}>归档</button>") == 2  # b72 rename, exact
    assert profile.count(
        "onClick={() => bridge.onDelete()}>删除</button>") == 2  # b72 rename, exact
    assert "onArchive:()=>{unmountProfile();archiveEmp(e.id)}," in INDEX
    assert "onDelete:()=>{unmountProfile();deleteEmp(e.id)}," in INDEX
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
